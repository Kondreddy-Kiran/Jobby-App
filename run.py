#!/usr/bin/env python3
"""
EchoCare AI Voice Assistant for Elderly Care
Main application entry point
"""

import os
import sys
import logging
from pathlib import Path

# Add backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent / 'backend'))

from backend.app import app, assistant, mongo
from backend.reminder_system import ReminderSystem
from backend.voice_processor import AdvancedVoiceProcessor
from twilio.rest import Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/workspace/logs/echocare.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def setup_environment():
    """Set up the application environment"""
    try:
        # Create logs directory if it doesn't exist
        os.makedirs('/workspace/logs', exist_ok=True)
        
        # Initialize Twilio client
        twilio_client = None
        if os.getenv('TWILIO_ACCOUNT_SID') and os.getenv('TWILIO_AUTH_TOKEN'):
            twilio_client = Client(
                os.getenv('TWILIO_ACCOUNT_SID'),
                os.getenv('TWILIO_AUTH_TOKEN')
            )
            logger.info("Twilio client initialized")
        else:
            logger.warning("Twilio credentials not found - SMS/call features disabled")
        
        # Initialize advanced voice processor
        voice_processor = AdvancedVoiceProcessor()
        logger.info("Advanced voice processor initialized")
        
        # Initialize reminder system
        reminder_system = ReminderSystem(mongo.db, voice_processor, twilio_client)
        reminder_system.start_scheduler()
        logger.info("Reminder system initialized and started")
        
        # Store components in app context for access by routes
        app.config['reminder_system'] = reminder_system
        app.config['voice_processor'] = voice_processor
        app.config['twilio_client'] = twilio_client
        
        return True
        
    except Exception as e:
        logger.error(f"Error setting up environment: {e}")
        return False

def create_sample_data():
    """Create sample data for demonstration"""
    try:
        # Check if we already have sample data
        if mongo.db.users.count_documents({}) > 0:
            return
        
        # Create sample user
        sample_user = {
            "user_id": "demo_user_001",
            "name": "Margaret Johnson",
            "phone": "+1234567890",
            "emergency_contact": "+1987654321",
            "medical_conditions": ["Hypertension", "Diabetes Type 2"],
            "medications": [
                {
                    "name": "Metformin",
                    "dosage": "500mg",
                    "frequency": "twice daily",
                    "times": ["08:00", "20:00"]
                },
                {
                    "name": "Lisinopril",
                    "dosage": "10mg",
                    "frequency": "once daily",
                    "times": ["08:00"]
                }
            ],
            "preferences": {
                "voice_speed": "slow",
                "reminder_methods": ["voice", "sms"],
                "check_in_times": ["09:00", "18:00"]
            }
        }
        
        # Insert sample user
        result = mongo.db.users.insert_one(sample_user)
        logger.info(f"Created sample user: {result.inserted_id}")
        
        # Create default reminders for sample user
        reminder_system = app.config.get('reminder_system')
        if reminder_system:
            reminder_system.create_default_reminders("demo_user_001", sample_user)
        
        logger.info("Sample data created successfully")
        
    except Exception as e:
        logger.error(f"Error creating sample data: {e}")

def print_startup_info():
    """Print startup information and instructions"""
    print("\n" + "="*60)
    print("🎉 EchoCare AI Voice Assistant for Elderly Care")
    print("="*60)
    print(f"📱 Web Interface: http://localhost:5000")
    print(f"🔧 API Endpoints:")
    print(f"   • Health Check: http://localhost:5000/api/health")
    print(f"   • Voice Processing: http://localhost:5000/api/voice/process")
    print(f"   • Twilio Webhook: http://localhost:5000/api/twilio/voice")
    print(f"📊 Features Available:")
    print(f"   • Voice Recognition & Response")
    print(f"   • Sentiment Analysis & Mood Tracking")
    print(f"   • Emergency Detection & Alerts")
    print(f"   • Medication & Appointment Reminders")
    print(f"   • Smart Home Integration Ready")
    print(f"💡 Demo User: Margaret Johnson (demo_user_001)")
    print("="*60)
    
    # Configuration status
    print("🔧 Configuration Status:")
    mongo_status = "✅" if mongo else "❌"
    print(f"   • MongoDB: {mongo_status}")
    
    twilio_status = "✅" if app.config.get('twilio_client') else "❌"
    print(f"   • Twilio (SMS/Voice): {twilio_status}")
    
    reminder_status = "✅" if app.config.get('reminder_system') else "❌"
    print(f"   • Reminder System: {reminder_status}")
    
    voice_status = "✅" if app.config.get('voice_processor') else "❌"
    print(f"   • Voice Processor: {voice_status}")
    
    print("\n📋 To get started:")
    print("1. Open http://localhost:5000 in your browser")
    print("2. Set up a user profile or use the demo user")
    print("3. Click the microphone button to start voice interaction")
    print("4. Try saying: 'Hello, how are you?' or 'I need help'")
    print("\n🚀 Ready to assist with elderly care!\n")

def main():
    """Main application entry point"""
    try:
        logger.info("Starting EchoCare AI Voice Assistant...")
        
        # Set up environment
        if not setup_environment():
            logger.error("Failed to set up environment")
            sys.exit(1)
        
        # Create sample data
        create_sample_data()
        
        # Print startup information
        print_startup_info()
        
        # Start the Flask application
        port = int(os.getenv('PORT', 5000))
        debug = os.getenv('FLASK_ENV') == 'development'
        
        app.run(
            host='0.0.0.0',
            port=port,
            debug=debug,
            threaded=True
        )
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        
        # Clean shutdown
        reminder_system = app.config.get('reminder_system')
        if reminder_system:
            reminder_system.stop_scheduler()
        
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()