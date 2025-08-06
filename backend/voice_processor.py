import speech_recognition as sr
import pyttsx3
import threading
import queue
import time
import logging
from datetime import datetime, timedelta
import numpy as np
from scipy import signal
import librosa
import re
from textblob import TextBlob
import nltk
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

logger = logging.getLogger(__name__)

class AdvancedVoiceProcessor:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.tts_engine = self._initialize_tts()
        self.audio_queue = queue.Queue()
        self.processing_queue = queue.Queue()
        
        # Advanced sentiment analysis
        self.sentiment_model = pipeline(
            "sentiment-analysis",
            model="cardiffnlp/twitter-roberta-base-sentiment-latest",
            tokenizer="cardiffnlp/twitter-roberta-base-sentiment-latest"
        )
        
        # Emotion detection
        self.emotion_model = pipeline(
            "text-classification",
            model="j-hartmann/emotion-english-distilroberta-base"
        )
        
        # Speech patterns for elderly care
        self.health_keywords = {
            'pain': ['hurt', 'pain', 'ache', 'sore', 'throbbing', 'sharp pain'],
            'breathing': ['breathe', 'breath', 'breathing', 'shortness', 'wheeze'],
            'medication': ['pills', 'medicine', 'medication', 'dose', 'prescription'],
            'mobility': ['walk', 'move', 'stand', 'sit', 'fall', 'balance'],
            'memory': ['forget', 'remember', 'confused', 'memory', 'lost'],
            'mood': ['sad', 'happy', 'worried', 'anxious', 'depressed', 'lonely']
        }
        
        # Emergency detection patterns
        self.emergency_patterns = [
            r'\b(help|emergency|urgent|911|ambulance)\b',
            r'\b(can\'t breathe|chest pain|heart attack)\b',
            r'\b(fell|fallen|can\'t get up)\b',
            r'\b(dizzy|faint|unconscious)\b',
            r'\b(bleeding|cut|injured)\b'
        ]
        
        self.conversation_context = []
        self.user_preferences = {}
        
    def _initialize_tts(self):
        """Initialize text-to-speech with elderly-friendly settings"""
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')
            
            # Prefer female voice for comfort
            for voice in voices:
                if 'female' in voice.name.lower() or 'woman' in voice.name.lower():
                    engine.setProperty('voice', voice.id)
                    break
            
            # Elderly-friendly settings
            engine.setProperty('rate', 140)  # Slower speech
            engine.setProperty('volume', 0.9)  # Higher volume
            
            return engine
        except Exception as e:
            logger.error(f"TTS initialization error: {e}")
            return None
    
    def enhance_audio_quality(self, audio_data, sample_rate=16000):
        """Enhance audio quality for better speech recognition"""
        try:
            # Convert to numpy array if needed
            if hasattr(audio_data, 'get_wav_data'):
                audio_np = np.frombuffer(audio_data.get_wav_data(), dtype=np.int16)
            else:
                audio_np = audio_data
            
            # Normalize audio
            audio_np = audio_np.astype(np.float32) / 32768.0
            
            # Noise reduction using spectral gating
            audio_enhanced = self._spectral_noise_reduction(audio_np, sample_rate)
            
            # Apply high-pass filter to remove low-frequency noise
            sos = signal.butter(10, 300, btype='high', fs=sample_rate, output='sos')
            audio_filtered = signal.sosfilt(sos, audio_enhanced)
            
            return audio_filtered
        except Exception as e:
            logger.error(f"Audio enhancement error: {e}")
            return audio_data
    
    def _spectral_noise_reduction(self, audio, sr, noise_factor=0.005):
        """Apply spectral noise reduction"""
        try:
            # Compute STFT
            D = librosa.stft(audio)
            magnitude = np.abs(D)
            phase = np.angle(D)
            
            # Estimate noise floor
            noise_floor = np.percentile(magnitude, 10, axis=1, keepdims=True)
            
            # Apply spectral gating
            mask = magnitude > (noise_floor * (1 + noise_factor))
            magnitude_clean = magnitude * mask
            
            # Reconstruct audio
            D_clean = magnitude_clean * np.exp(1j * phase)
            audio_clean = librosa.istft(D_clean)
            
            return audio_clean
        except Exception as e:
            logger.error(f"Spectral noise reduction error: {e}")
            return audio
    
    def advanced_speech_recognition(self, audio_data):
        """Advanced speech recognition with error handling and adaptation"""
        try:
            # Try multiple recognition engines for robustness
            engines = [
                ('google', lambda: self.recognizer.recognize_google(audio_data)),
                ('sphinx', lambda: self.recognizer.recognize_sphinx(audio_data)),
            ]
            
            for engine_name, recognize_func in engines:
                try:
                    text = recognize_func()
                    if text and len(text.strip()) > 0:
                        logger.info(f"Speech recognized using {engine_name}: {text}")
                        return self._post_process_speech(text)
                except Exception as e:
                    logger.warning(f"{engine_name} recognition failed: {e}")
                    continue
            
            return None
        except Exception as e:
            logger.error(f"Speech recognition error: {e}")
            return None
    
    def _post_process_speech(self, text):
        """Post-process recognized speech for elderly users"""
        # Common misrecognitions for elderly speech
        corrections = {
            'doc tour': 'doctor',
            'med sin': 'medicine',
            'pane': 'pain',
            'cant': "can't",
            'wont': "won't",
            'im': "I'm"
        }
        
        text_lower = text.lower()
        for mistake, correction in corrections.items():
            text_lower = text_lower.replace(mistake, correction)
        
        # Capitalize first letter and fix basic punctuation
        if text_lower:
            text = text_lower[0].upper() + text_lower[1:]
            if not text.endswith(('.', '!', '?')):
                text += '.'
        
        return text
    
    def comprehensive_sentiment_analysis(self, text):
        """Comprehensive sentiment and emotion analysis"""
        try:
            # Basic sentiment
            sentiment_result = self.sentiment_model(text)[0]
            
            # Emotion analysis
            emotion_result = self.emotion_model(text)[0]
            
            # Health-related sentiment
            health_sentiment = self._analyze_health_sentiment(text)
            
            # Urgency detection
            urgency_level = self._detect_urgency(text)
            
            return {
                'primary_sentiment': sentiment_result['label'],
                'sentiment_confidence': sentiment_result['score'],
                'emotion': emotion_result['label'],
                'emotion_confidence': emotion_result['score'],
                'health_indicators': health_sentiment,
                'urgency_level': urgency_level
            }
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")
            return {
                'primary_sentiment': 'NEUTRAL',
                'sentiment_confidence': 0.5,
                'emotion': 'neutral',
                'emotion_confidence': 0.5,
                'health_indicators': {},
                'urgency_level': 'low'
            }
    
    def _analyze_health_sentiment(self, text):
        """Analyze health-related sentiment"""
        text_lower = text.lower()
        health_indicators = {}
        
        for category, keywords in self.health_keywords.items():
            mentions = []
            for keyword in keywords:
                if keyword in text_lower:
                    mentions.append(keyword)
            
            if mentions:
                # Analyze sentiment around health keywords
                health_sentiment = self._get_contextual_sentiment(text, mentions)
                health_indicators[category] = {
                    'mentioned': True,
                    'keywords': mentions,
                    'sentiment': health_sentiment
                }
        
        return health_indicators
    
    def _get_contextual_sentiment(self, text, keywords):
        """Get sentiment in context of specific keywords"""
        try:
            blob = TextBlob(text)
            sentences = blob.sentences
            
            relevant_sentences = []
            for sentence in sentences:
                sentence_str = str(sentence).lower()
                if any(keyword in sentence_str for keyword in keywords):
                    relevant_sentences.append(sentence)
            
            if relevant_sentences:
                avg_polarity = sum(s.sentiment.polarity for s in relevant_sentences) / len(relevant_sentences)
                if avg_polarity > 0.1:
                    return 'positive'
                elif avg_polarity < -0.1:
                    return 'negative'
                else:
                    return 'neutral'
            
            return 'neutral'
        except Exception as e:
            logger.error(f"Contextual sentiment error: {e}")
            return 'neutral'
    
    def _detect_urgency(self, text):
        """Detect urgency level in speech"""
        text_lower = text.lower()
        
        # High urgency patterns
        high_urgency = [
            'emergency', 'urgent', 'help', 'now', 'immediately',
            'can\'t breathe', 'chest pain', 'heart attack', 'ambulance'
        ]
        
        # Medium urgency patterns
        medium_urgency = [
            'worried', 'concerned', 'pain', 'dizzy', 'sick',
            'doctor', 'hospital', 'medication'
        ]
        
        if any(pattern in text_lower for pattern in high_urgency):
            return 'high'
        elif any(pattern in text_lower for pattern in medium_urgency):
            return 'medium'
        else:
            return 'low'
    
    def detect_complex_emergencies(self, text, conversation_history=None):
        """Detect emergencies using pattern matching and context"""
        text_lower = text.lower()
        
        # Direct emergency patterns
        for pattern in self.emergency_patterns:
            if re.search(pattern, text_lower):
                return True, f"Emergency pattern detected: {pattern}"
        
        # Contextual emergency detection
        if conversation_history:
            recent_context = ' '.join(conversation_history[-3:])  # Last 3 interactions
            combined_text = recent_context + ' ' + text
            
            # Look for escalating patterns
            escalation_indicators = [
                'getting worse', 'more pain', 'can\'t take it',
                'really bad', 'very worried', 'scared'
            ]
            
            if any(indicator in combined_text.lower() for indicator in escalation_indicators):
                return True, "Escalating concern pattern detected"
        
        # Health deterioration patterns
        deterioration_patterns = [
            r'\b(worse|worsening|getting bad|very (sick|tired|weak))\b',
            r'\b(can\'t (eat|sleep|walk|move))\b',
            r'\b(feeling terrible|awful|really bad)\b'
        ]
        
        for pattern in deterioration_patterns:
            if re.search(pattern, text_lower):
                return True, f"Health deterioration detected: {pattern}"
        
        return False, None
    
    def generate_contextual_response(self, analysis_result, user_profile=None):
        """Generate contextual response based on analysis"""
        sentiment = analysis_result['primary_sentiment']
        emotion = analysis_result['emotion']
        health_indicators = analysis_result['health_indicators']
        urgency = analysis_result['urgency_level']
        
        # Personalize response based on user profile
        name = user_profile.get('name', 'dear') if user_profile else 'dear'
        
        responses = []
        
        # Address health concerns first
        if health_indicators:
            for category, info in health_indicators.items():
                if info['mentioned'] and info['sentiment'] == 'negative':
                    if category == 'pain':
                        responses.append(f"I'm sorry to hear you're experiencing pain, {name}. Can you tell me more about where it hurts?")
                    elif category == 'breathing':
                        responses.append(f"Breathing difficulties can be concerning, {name}. Are you able to breathe comfortably right now?")
                    elif category == 'medication':
                        responses.append(f"It's important to take medications as prescribed, {name}. Do you need help remembering your medication schedule?")
        
        # Address emotional state
        if emotion in ['sadness', 'fear', 'anger'] or sentiment in ['NEGATIVE']:
            responses.append(f"I can sense you might be feeling troubled, {name}. Would you like to talk about what's bothering you?")
        elif emotion in ['joy', 'happiness'] or sentiment in ['POSITIVE']:
            responses.append(f"I'm glad to hear you're feeling well today, {name}! That brightens my day too.")
        
        # Default supportive response
        if not responses:
            supportive_responses = [
                f"Thank you for checking in with me, {name}. How can I help you today?",
                f"I'm here to listen and support you, {name}. What would you like to talk about?",
                f"It's good to hear from you, {name}. Is there anything on your mind?"
            ]
            import random
            responses.append(random.choice(supportive_responses))
        
        return ' '.join(responses)
    
    def speak_response(self, text, interruption_event=None):
        """Speak response with interruption capability"""
        if not self.tts_engine:
            logger.warning("TTS engine not available")
            return
        
        try:
            # Split long responses into shorter segments
            sentences = re.split(r'[.!?]+', text)
            
            for sentence in sentences:
                if sentence.strip():
                    # Check for interruption
                    if interruption_event and interruption_event.is_set():
                        break
                    
                    self.tts_engine.say(sentence.strip())
                    self.tts_engine.runAndWait()
            
        except Exception as e:
            logger.error(f"TTS error: {e}")
    
    def update_conversation_context(self, user_input, assistant_response):
        """Update conversation context for better responses"""
        timestamp = datetime.now()
        
        self.conversation_context.append({
            'timestamp': timestamp,
            'user_input': user_input,
            'assistant_response': assistant_response
        })
        
        # Keep only recent context (last 10 interactions)
        if len(self.conversation_context) > 10:
            self.conversation_context = self.conversation_context[-10:]
    
    def get_conversation_insights(self):
        """Analyze conversation patterns for insights"""
        if not self.conversation_context:
            return {}
        
        # Analyze mood trends
        recent_moods = []
        health_mentions = []
        
        for interaction in self.conversation_context[-5:]:  # Last 5 interactions
            analysis = self.comprehensive_sentiment_analysis(interaction['user_input'])
            recent_moods.append(analysis['primary_sentiment'])
            
            if analysis['health_indicators']:
                health_mentions.extend(analysis['health_indicators'].keys())
        
        return {
            'mood_trend': recent_moods,
            'frequent_health_topics': list(set(health_mentions)),
            'interaction_frequency': len(self.conversation_context),
            'last_interaction': self.conversation_context[-1]['timestamp'] if self.conversation_context else None
        }