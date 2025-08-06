# 🏥 EchoCare: AI Voice Assistant for Elderly Care

An innovative AI-powered voice assistant designed specifically for elderly care, providing companionship, health monitoring, medication reminders, and emergency support through natural voice interactions.

## 🎯 Project Overview

**One-line Pitch:** An AI-powered voice assistant for elderly care that monitors wellbeing and provides companionship.

**Problem Solved:** Many elderly people live alone and lack real-time support for health, reminders, and emotional connection.

## ✨ Key Features

### 🎤 Voice Interaction
- **Natural Speech Recognition:** Advanced speech processing optimized for elderly users
- **Text-to-Speech Response:** Clear, slow-paced voice responses for better comprehension
- **Conversation Memory:** Maintains context across interactions for meaningful conversations

### 🧠 AI-Powered Analysis
- **Sentiment Analysis:** Real-time mood detection from speech patterns
- **Emotion Recognition:** Identifies joy, sadness, anxiety, and other emotions
- **Health Monitoring:** Tracks mentions of pain, medications, and health concerns

### 🚨 Emergency System
- **Automatic Detection:** AI identifies emergency keywords and distress patterns
- **Smart Alerts:** Sends immediate notifications to emergency contacts via SMS/calls
- **Escalation Patterns:** Detects worsening conditions over time

### ⏰ Smart Reminders
- **Medication Schedules:** Automated medication reminders with snooze options
- **Appointment Alerts:** Advance notifications for medical appointments
- **Daily Check-ins:** Wellness monitoring with mood tracking
- **Custom Reminders:** Meals, exercise, and personalized activities

### 📱 Web Dashboard
- **Real-time Monitoring:** Live view of user interactions and mood trends
- **Health Insights:** Analytics on conversation patterns and health mentions
- **Emergency Logs:** Complete history of alerts and responses
- **Caregiver Interface:** Dashboard for family members and healthcare providers

## 🛠 Tech Stack

- **Backend:** Python 3.8+, Flask, MongoDB
- **AI/ML:** TensorFlow, Transformers (Hugging Face), NLTK
- **Voice Processing:** SpeechRecognition, pyttsx3, librosa
- **Communication:** Twilio Voice & SMS API
- **Frontend:** HTML5, CSS3, JavaScript (Web Speech API)
- **Deployment:** Docker, NGINX (production ready)

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- MongoDB (local or cloud)
- Twilio account (for SMS/voice features)
- Modern web browser with microphone support

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd echocare
```

2. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Start MongoDB:**
```bash
# Local MongoDB
mongod

# Or use Docker
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

5. **Run the application:**
```bash
python run.py
```

6. **Open your browser:**
```
http://localhost:5000
```

## ⚙️ Configuration

### Environment Variables (.env)

```bash
# Twilio Configuration (required for SMS/calls)
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=your_twilio_number

# MongoDB Configuration
MONGO_URI=mongodb://localhost:27017/echocare

# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your_secret_key

# Emergency Settings
DEFAULT_EMERGENCY_CONTACT=+1234567890
```

### Twilio Setup
1. Create a Twilio account at [twilio.com](https://twilio.com)
2. Get your Account SID and Auth Token from the console
3. Purchase a phone number for SMS/voice capabilities
4. Configure webhooks:
   - Voice URL: `https://your-domain.com/api/twilio/voice`
   - SMS URL: `https://your-domain.com/api/twilio/sms`

## 📖 Usage Guide

### 1. Initial Setup
- Open the web interface at `http://localhost:5000`
- Create a user profile with name, phone, and emergency contact
- The system will automatically create default reminders

### 2. Voice Interactions
- Click the microphone button to start speaking
- Try these example phrases:
  - "Hello, how are you?"
  - "I'm feeling sad today"
  - "I need help with my medication"
  - "I fell and can't get up" (emergency)
  - "Call my doctor"

### 3. Reminder Management
- Reminders are created automatically based on user profile
- Users can acknowledge reminders via voice or web interface
- Snooze options available for flexible scheduling

### 4. Emergency Features
- Say emergency keywords to trigger alerts
- System detects escalating health concerns
- Automatic notifications sent to emergency contacts

## 🏗 Architecture

```
EchoCare System Architecture

┌─────────────────────────────────────────────────┐
│                 Web Interface                   │
│  (HTML5, CSS3, JavaScript, Web Speech API)     │
└─────────────────┬───────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────┐
│                Flask Backend                    │
│  ┌─────────────┬─────────────┬─────────────┐    │
│  │   Voice     │  Sentiment  │  Emergency  │    │
│  │ Processing  │  Analysis   │  Detection  │    │
│  └─────────────┼─────────────┼─────────────┘    │
│  ┌─────────────▼─────────────▼─────────────┐    │
│  │          AI/ML Pipeline                 │    │
│  │  (Transformers, TensorFlow, NLTK)      │    │
│  └─────────────┬─────────────┬─────────────┘    │
└─────────────────┼─────────────┼───────────────────┘
                  │             │
        ┌─────────▼─────────┐   │
        │     MongoDB       │   │
        │  (User Data,      │   │
        │   Conversations,  │   │
        │   Reminders)      │   │
        └───────────────────┘   │
                                │
                      ┌─────────▼─────────┐
                      │   Twilio API      │
                      │ (SMS, Voice Calls)│
                      └───────────────────┘
```

## 🔌 API Endpoints

### Voice Processing
- `POST /api/voice/process` - Process text input and return AI response
- `POST /api/twilio/voice` - Handle incoming Twilio voice calls
- `POST /api/twilio/process-speech` - Process speech from Twilio calls

### User Management
- `POST /api/users` - Create new user profile
- `GET /api/dashboard/<user_id>` - Get user dashboard data

### Reminders
- `POST /api/reminders` - Create new reminder
- `GET /api/reminders/<user_id>` - Get user reminders
- `PUT /api/reminders/<reminder_id>` - Update reminder
- `DELETE /api/reminders/<reminder_id>` - Delete reminder

### Health Check
- `GET /api/health` - System health status

## 🧪 Testing

### Manual Testing
1. **Voice Recognition:**
   ```bash
   # Test with various phrases
   "Hello EchoCare"
   "I'm feeling worried about my health"
   "Help me remember my medication"
   ```

2. **Emergency Detection:**
   ```bash
   # These should trigger emergency alerts
   "I need help"
   "I fell down"
   "Can't breathe"
   "Call 911"
   ```

3. **Sentiment Analysis:**
   ```bash
   # Test different moods
   "I'm very happy today"
   "I feel sad and lonely"
   "Everything is fine"
   ```

### Unit Testing
```bash
# Run test suite
python -m pytest tests/

# Test specific components
python -m pytest tests/test_voice_processor.py
python -m pytest tests/test_sentiment_analysis.py
```

## 🔒 Security & Privacy

### Data Protection
- All conversations encrypted in transit and at rest
- Personal health information (PHI) handled according to HIPAA guidelines
- User consent required for data collection and processing

### Access Control
- User authentication for web interface
- API rate limiting to prevent abuse
- Secure webhook validation for Twilio integration

### Privacy Features
- Option to disable conversation logging
- Data retention policies (automatic deletion after specified period)
- User can request complete data deletion

## 📊 Monitoring & Analytics

### Health Metrics
- Response time monitoring
- Voice recognition accuracy
- Emergency response effectiveness
- User engagement patterns

### Dashboard Features
- Real-time mood tracking
- Medication adherence rates
- Emergency alert history
- Conversation sentiment trends

## 🚀 Deployment

### Production Deployment

1. **Docker Deployment:**
```bash
# Build Docker image
docker build -t echocare .

# Run with Docker Compose
docker-compose up -d
```

2. **Environment Setup:**
```bash
# Production environment variables
FLASK_ENV=production
MONGO_URI=mongodb://production-host:27017/echocare
# Add SSL certificates for HTTPS
```

3. **Web Server Configuration:**
```bash
# NGINX configuration for reverse proxy
# SSL termination and static file serving
```

### Scaling Considerations
- **Horizontal Scaling:** Multiple Flask instances behind load balancer
- **Database Scaling:** MongoDB replica sets for high availability
- **Voice Processing:** Distributed processing for multiple concurrent users
- **CDN Integration:** Static assets served via CloudFront or similar

## 🛣 Roadmap

### Phase 1 (MVP - Current)
- ✅ Basic voice recognition and response
- ✅ Sentiment analysis and mood tracking
- ✅ Emergency detection and alerts
- ✅ Medication reminders
- ✅ Web dashboard interface

### Phase 2 (Post-Hackathon)
- 🔄 Advanced NLP for complex conversations
- 🔄 Integration with smart home devices (Alexa, Google Home)
- 🔄 Mobile app for caregivers
- 🔄 Video calling capabilities
- 🔄 Integration with electronic health records (EHR)

### Phase 3 (Future)
- 📋 Multilingual support (Spanish, Chinese, etc.)
- 📋 Advanced health monitoring (fall detection, vital signs)
- 📋 AI-powered health predictions and insights
- 📋 Telehealth integration with healthcare providers
- 📋 Social features (connect with other users)

## 🤝 Contributing

We welcome contributions from developers, healthcare professionals, and anyone passionate about elderly care technology.

### How to Contribute
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Areas for Contribution
- **Voice Processing:** Improve recognition accuracy for elderly speech patterns
- **AI/ML:** Enhanced sentiment analysis and health monitoring
- **Healthcare Integration:** EHR systems, telehealth platforms
- **Accessibility:** Better support for users with disabilities
- **Internationalization:** Multi-language support

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Elderly Care Professionals:** For insights into real-world needs
- **AI/ML Community:** For open-source models and tools
- **Healthcare Technology Innovators:** For inspiration and best practices
- **Open Source Contributors:** For the libraries and tools that make this possible

## 📞 Support

For support, questions, or collaboration inquiries:

- **Email:** support@echocare.ai
- **Documentation:** [docs.echocare.ai](https://docs.echocare.ai)
- **Community:** [community.echocare.ai](https://community.echocare.ai)
- **Issues:** [GitHub Issues](https://github.com/echocare/issues)

---

**EchoCare** - Bringing AI-powered companionship and care to elderly users, one conversation at a time. 💙

Built with ❤️ for the elderly care community.