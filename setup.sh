#!/bin/bash

# EchoCare Setup Script
# Automated installation and configuration for EchoCare AI Voice Assistant

set -e  # Exit on any error

echo "🏥 EchoCare AI Voice Assistant - Setup Script"
echo "============================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python 3.8+ is installed
check_python() {
    print_status "Checking Python installation..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d " " -f 2)
        PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d "." -f 1)
        PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d "." -f 2)
        
        if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
            print_success "Python $PYTHON_VERSION found"
            PYTHON_CMD="python3"
        else
            print_error "Python 3.8+ required. Found: $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 not found. Please install Python 3.8 or higher."
        exit 1
    fi
}

# Check if pip is installed
check_pip() {
    print_status "Checking pip installation..."
    
    if command -v pip3 &> /dev/null; then
        print_success "pip3 found"
        PIP_CMD="pip3"
    elif command -v pip &> /dev/null; then
        print_success "pip found"
        PIP_CMD="pip"
    else
        print_error "pip not found. Please install pip."
        exit 1
    fi
}

# Install system dependencies
install_system_deps() {
    print_status "Installing system dependencies..."
    
    # Detect OS
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        if command -v apt-get &> /dev/null; then
            # Ubuntu/Debian
            sudo apt-get update
            sudo apt-get install -y portaudio19-dev python3-pyaudio ffmpeg
        elif command -v yum &> /dev/null; then
            # CentOS/RHEL
            sudo yum install -y portaudio-devel python3-pyaudio ffmpeg
        elif command -v pacman &> /dev/null; then
            # Arch Linux
            sudo pacman -S portaudio python-pyaudio ffmpeg
        else
            print_warning "Unknown Linux distribution. Please install portaudio and ffmpeg manually."
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew install portaudio ffmpeg
        else
            print_warning "Homebrew not found. Please install portaudio and ffmpeg manually."
        fi
    else
        print_warning "Unknown OS. Please install portaudio and ffmpeg manually."
    fi
    
    print_success "System dependencies installed"
}

# Create virtual environment
create_virtualenv() {
    print_status "Creating virtual environment..."
    
    if [ ! -d "venv" ]; then
        $PYTHON_CMD -m venv venv
        print_success "Virtual environment created"
    else
        print_warning "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    print_success "Virtual environment activated"
}

# Install Python dependencies
install_python_deps() {
    print_status "Installing Python dependencies..."
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install requirements
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
        print_success "Python dependencies installed"
    else
        print_error "requirements.txt not found"
        exit 1
    fi
}

# Download AI models
download_models() {
    print_status "Downloading AI models..."
    
    $PYTHON_CMD -c "
import nltk
from transformers import pipeline

# Download NLTK data
try:
    nltk.download('punkt', quiet=True)
    print('✓ NLTK punkt tokenizer downloaded')
except Exception as e:
    print(f'⚠ NLTK download failed: {e}')

# Pre-load transformers models to download them
try:
    sentiment_model = pipeline('sentiment-analysis', 
                              model='cardiffnlp/twitter-roberta-base-sentiment-latest')
    print('✓ Sentiment analysis model downloaded')
except Exception as e:
    print(f'⚠ Sentiment model download failed: {e}')

try:
    emotion_model = pipeline('text-classification',
                            model='j-hartmann/emotion-english-distilroberta-base')
    print('✓ Emotion detection model downloaded')
except Exception as e:
    print(f'⚠ Emotion model download failed: {e}')

print('AI models setup complete')
"
    
    print_success "AI models downloaded"
}

# Check MongoDB
check_mongodb() {
    print_status "Checking MongoDB..."
    
    if command -v mongod &> /dev/null; then
        print_success "MongoDB found locally"
        
        # Check if MongoDB is running
        if pgrep mongod > /dev/null; then
            print_success "MongoDB is running"
        else
            print_warning "MongoDB is not running. Starting..."
            # Try to start MongoDB
            if command -v systemctl &> /dev/null; then
                sudo systemctl start mongod || print_warning "Could not start MongoDB with systemctl"
            else
                mongod --fork --logpath /var/log/mongodb.log || print_warning "Could not start MongoDB"
            fi
        fi
    else
        print_warning "MongoDB not found locally. You can:"
        echo "  1. Install MongoDB locally"
        echo "  2. Use Docker: docker run -d -p 27017:27017 --name mongodb mongo:latest"
        echo "  3. Use MongoDB Atlas (cloud)"
        echo "  4. Update MONGO_URI in .env to point to your MongoDB instance"
    fi
}

# Setup environment file
setup_env() {
    print_status "Setting up environment configuration..."
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_success "Created .env from .env.example"
            print_warning "Please edit .env file with your Twilio credentials and other settings"
        else
            # Create basic .env file
            cat > .env << EOF
# EchoCare Configuration

# Twilio Configuration (optional for SMS/voice features)
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_PHONE_NUMBER=your_twilio_phone_number

# MongoDB Configuration
MONGO_URI=mongodb://localhost:27017/echocare

# Flask Configuration
FLASK_ENV=development
SECRET_KEY=$(openssl rand -hex 32)

# Emergency Settings
DEFAULT_EMERGENCY_CONTACT=+1234567890
EOF
            print_success "Created basic .env file"
        fi
    else
        print_warning ".env file already exists"
    fi
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p logs
    mkdir -p backend
    mkdir -p templates
    mkdir -p static
    
    print_success "Directories created"
}

# Test installation
test_installation() {
    print_status "Testing installation..."
    
    # Test Python imports
    $PYTHON_CMD -c "
import sys
try:
    import flask
    import pymongo
    import speech_recognition
    import pyttsx3
    import transformers
    import twilio
    print('✓ All Python dependencies imported successfully')
except ImportError as e:
    print(f'✗ Import error: {e}')
    sys.exit(1)
"
    
    # Test MongoDB connection
    $PYTHON_CMD -c "
import sys
try:
    from pymongo import MongoClient
    import os
    
    # Try to connect to MongoDB
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/echocare')
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    client.server_info()  # Will raise exception if cannot connect
    print('✓ MongoDB connection successful')
except Exception as e:
    print(f'⚠ MongoDB connection failed: {e}')
    print('  This is OK if you plan to use a different MongoDB setup')
"
    
    print_success "Installation test completed"
}

# Main setup function
main() {
    echo
    print_status "Starting EchoCare setup..."
    echo
    
    # Check prerequisites
    check_python
    check_pip
    
    # Install dependencies
    install_system_deps
    create_virtualenv
    install_python_deps
    
    # Setup configuration
    create_directories
    setup_env
    
    # Download AI models
    download_models
    
    # Check external services
    check_mongodb
    
    # Test installation
    test_installation
    
    echo
    print_success "🎉 EchoCare setup completed successfully!"
    echo
    echo "Next steps:"
    echo "1. Edit .env file with your configuration (especially Twilio credentials)"
    echo "2. Ensure MongoDB is running"
    echo "3. Run the application:"
    echo "   source venv/bin/activate  # if not already activated"
    echo "   python run.py"
    echo
    echo "4. Open http://localhost:5000 in your browser"
    echo
    print_status "For more information, see README_EchoCare.md"
    echo
}

# Run main function
main "$@"