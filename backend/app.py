import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from flask_pymongo import PyMongo
from twilio.twiml import VoiceResponse
from twilio.rest import Client
import speech_recognition as sr
import pyttsx3
from transformers import pipeline
import threading
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__, template_folder='../templates', static_folder='../static')
CORS(app)

# MongoDB configuration
app.config["MONGO_URI"] = os.getenv("MONGO_URI", "mongodb://localhost:27017/echocare")
mongo = PyMongo(app)

# Twilio configuration
twilio_client = Client(
    os.getenv("TWILIO_ACCOUNT_SID"),
    os.getenv("TWILIO_AUTH_TOKEN")
)

# Initialize sentiment analysis pipeline
sentiment_analyzer = pipeline("sentiment-analysis", 
                            model="cardiffnlp/twitter-roberta-base-sentiment-latest")

# Initialize text-to-speech engine
tts_engine = pyttsx3.init()
tts_engine.setProperty('rate', 150)  # Slower speech for elderly users
tts_engine.setProperty('volume', 0.9)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EchoCareAssistant:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.emergency_keywords = [
            "help", "emergency", "call doctor", "can't breathe", 
            "chest pain", "fallen", "hurt", "911", "ambulance"
        ]
        self.mood_responses = {
            "POSITIVE": [
                "I'm so glad to hear you're feeling well today!",
                "That's wonderful! Keep up the positive spirit.",
                "Your good mood brightens my day too!"
            ],
            "NEGATIVE": [
                "I'm sorry you're not feeling your best. Would you like to talk about it?",
                "Sometimes talking helps. I'm here to listen.",
                "Remember, difficult times don't last, but resilient people do."
            ],
            "NEUTRAL": [
                "Thank you for checking in with me.",
                "How can I help make your day better?",
                "Is there anything specific you'd like to talk about?"
            ]
        }

    def analyze_sentiment(self, text):
        """Analyze sentiment of user's speech"""
        try:
            result = sentiment_analyzer(text)[0]
            sentiment = result['label']
            confidence = result['score']
            
            # Map model labels to our system
            if sentiment in ['LABEL_2', 'positive']:
                mood = "POSITIVE"
            elif sentiment in ['LABEL_0', 'negative']:
                mood = "NEGATIVE"
            else:
                mood = "NEUTRAL"
                
            return mood, confidence
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")
            return "NEUTRAL", 0.5

    def detect_emergency(self, text):
        """Detect emergency keywords in speech"""
        text_lower = text.lower()
        for keyword in self.emergency_keywords:
            if keyword in text_lower:
                return True, keyword
        return False, None

    def log_interaction(self, user_id, text, mood, emergency_detected):
        """Log interaction to MongoDB"""
        try:
            interaction = {
                "user_id": user_id,
                "timestamp": datetime.utcnow(),
                "text": text,
                "mood": mood,
                "emergency_detected": emergency_detected,
                "processed": True
            }
            mongo.db.interactions.insert_one(interaction)
            return True
        except Exception as e:
            logger.error(f"Database logging error: {e}")
            return False

    def send_emergency_alert(self, user_id, emergency_keyword):
        """Send emergency alert via Twilio"""
        try:
            # Get user emergency contact from database
            user = mongo.db.users.find_one({"user_id": user_id})
            if not user or "emergency_contact" not in user:
                logger.warning(f"No emergency contact found for user {user_id}")
                return False

            emergency_contact = user["emergency_contact"]
            message = f"EMERGENCY ALERT: {user['name']} may need assistance. Keyword detected: '{emergency_keyword}'. Please check on them immediately."
            
            # Send SMS alert
            message = twilio_client.messages.create(
                body=message,
                from_=os.getenv("TWILIO_PHONE_NUMBER"),
                to=emergency_contact
            )
            
            logger.info(f"Emergency alert sent to {emergency_contact}")
            return True
        except Exception as e:
            logger.error(f"Emergency alert error: {e}")
            return False

# Initialize assistant
assistant = EchoCareAssistant()

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')

@app.route('/api/voice/process', methods=['POST'])
def process_voice():
    """Process voice input and return response"""
    try:
        data = request.get_json()
        user_id = data.get('user_id', 'default_user')
        audio_text = data.get('text', '')
        
        if not audio_text:
            return jsonify({"error": "No text provided"}), 400

        # Analyze sentiment
        mood, confidence = assistant.analyze_sentiment(audio_text)
        
        # Check for emergency
        emergency_detected, emergency_keyword = assistant.detect_emergency(audio_text)
        
        # Log interaction
        assistant.log_interaction(user_id, audio_text, mood, emergency_detected)
        
        # Handle emergency
        if emergency_detected:
            assistant.send_emergency_alert(user_id, emergency_keyword)
            response_text = "I've detected you might need help. I'm alerting your emergency contact right away. Stay calm, help is coming."
        else:
            # Generate appropriate response based on mood
            import random
            response_text = random.choice(assistant.mood_responses[mood])
        
        return jsonify({
            "response": response_text,
            "mood": mood,
            "confidence": confidence,
            "emergency_detected": emergency_detected,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Voice processing error: {e}")
        return jsonify({"error": "Processing failed"}), 500

@app.route('/api/twilio/voice', methods=['POST'])
def twilio_voice():
    """Handle incoming Twilio voice calls"""
    response = VoiceResponse()
    
    # Gather speech input
    gather = response.gather(
        input='speech',
        action='/api/twilio/process-speech',
        method='POST',
        speechTimeout='5',
        language='en-US'
    )
    
    gather.say("Hello! This is EchoCare, your voice assistant. How are you feeling today?",
               voice='alice', language='en-US')
    
    # Fallback if no speech detected
    response.say("I didn't hear anything. Please call back when you're ready to chat.",
                voice='alice', language='en-US')
    
    return str(response)

@app.route('/api/twilio/process-speech', methods=['POST'])
def process_twilio_speech():
    """Process speech from Twilio call"""
    try:
        speech_result = request.form.get('SpeechResult', '')
        caller_number = request.form.get('From', '')
        
        if not speech_result:
            response = VoiceResponse()
            response.say("I didn't catch that. Could you please repeat?",
                        voice='alice', language='en-US')
            return str(response)
        
        # Find user by phone number
        user = mongo.db.users.find_one({"phone": caller_number})
        user_id = user['user_id'] if user else caller_number
        
        # Process the speech
        mood, confidence = assistant.analyze_sentiment(speech_result)
        emergency_detected, emergency_keyword = assistant.detect_emergency(speech_result)
        
        # Log interaction
        assistant.log_interaction(user_id, speech_result, mood, emergency_detected)
        
        # Create response
        response = VoiceResponse()
        
        if emergency_detected:
            assistant.send_emergency_alert(user_id, emergency_keyword)
            response.say("I've detected you might need help. I'm alerting your emergency contact right away. Stay on the line.",
                        voice='alice', language='en-US')
        else:
            import random
            response_text = random.choice(assistant.mood_responses[mood])
            response.say(response_text, voice='alice', language='en-US')
        
        # Ask for more input
        response.say("Is there anything else you'd like to talk about?",
                    voice='alice', language='en-US')
        response.redirect('/api/twilio/voice')
        
        return str(response)
        
    except Exception as e:
        logger.error(f"Twilio speech processing error: {e}")
        response = VoiceResponse()
        response.say("I'm having trouble understanding. Please try calling back.",
                    voice='alice', language='en-US')
        return str(response)

@app.route('/api/users', methods=['POST'])
def create_user():
    """Create a new user profile"""
    try:
        data = request.get_json()
        user = {
            "user_id": data.get('user_id'),
            "name": data.get('name'),
            "phone": data.get('phone'),
            "emergency_contact": data.get('emergency_contact'),
            "medical_conditions": data.get('medical_conditions', []),
            "medications": data.get('medications', []),
            "created_at": datetime.utcnow()
        }
        
        result = mongo.db.users.insert_one(user)
        return jsonify({"message": "User created successfully", "id": str(result.inserted_id)})
        
    except Exception as e:
        logger.error(f"User creation error: {e}")
        return jsonify({"error": "Failed to create user"}), 500

@app.route('/api/dashboard/<user_id>')
def user_dashboard(user_id):
    """Get user dashboard data"""
    try:
        # Get recent interactions
        interactions = list(mongo.db.interactions.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("timestamp", -1).limit(10))
        
        # Get mood summary
        mood_counts = mongo.db.interactions.aggregate([
            {"$match": {"user_id": user_id}},
            {"$group": {"_id": "$mood", "count": {"$sum": 1}}}
        ])
        
        return jsonify({
            "recent_interactions": interactions,
            "mood_summary": list(mood_counts)
        })
        
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        return jsonify({"error": "Failed to load dashboard"}), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "timestamp": datetime.utcnow().isoformat()})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)