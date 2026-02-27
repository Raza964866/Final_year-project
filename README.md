# MoveEase - Smart Moving Service Platform

A comprehensive moving service management system with AI-powered chatbot, voice assistant, and real-time tracking capabilities.

## Features

- **Multi-Role System**: Customer, Truck Owner, Staff, and Admin portals
- **AI Chatbot**: RAG-based intelligent assistant for service queries
- **Voice Agent**: Speech-to-text and text-to-speech capabilities
- **Smart Move Planner**: AI-powered moving planning assistance
- **Real-time Tracking**: GPS-based booking tracking
- **Payment Integration**: Stripe payment gateway
- **Email Notifications**: Automated email system for bookings and updates

## Tech Stack

- **Backend**: Flask (Python)
- **Database**: MySQL
- **AI/ML**: LangChain, LangGraph, Groq API, ChromaDB
- **Voice**: Groq Whisper, Cartesia TTS
- **Payment**: Stripe
- **Frontend**: HTML, CSS, JavaScript

## Installation

1. **Clone the repository**
```bash
git clone https://github.com/Raza964866/Final_year-project.git
cd "Move-Ease Final"
```

2. **Create virtual environment**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
```bash
cp .env.example .env
```

Edit `.env` and add your credentials:
- MySQL database credentials
- Gmail SMTP credentials
- Stripe API keys
- Groq API key
- Cartesia API key

5. **Setup database**
```bash
# Create MySQL database named 'fyp'
# Run the application to auto-create tables
```

6. **Run the application**
```bash
python run.py
```

Access at: `http://localhost:5000`

## Project Structure

```
Move-Ease Final/
├── app/
│   ├── admin/          # Admin routes
│   ├── agents/         # AI agent logic
│   ├── auth/           # Authentication
│   ├── customer/       # Customer routes
│   ├── rag/            # RAG system
│   ├── static/         # CSS, JS, images
│   ├── templates/      # HTML templates
│   └── voice/          # Voice agent routes
├── chroma_db/          # Vector database
├── .env.example        # Environment template
├── config.py           # Configuration
├── requirements.txt    # Dependencies
└── run.py             # Application entry point
```

## API Keys Required

- **Groq API**: For LLM and Whisper transcription
- **Cartesia API**: For text-to-speech
- **Stripe**: For payment processing
- **Gmail**: For email notifications

## License

This is a final year project.

## Author

Syed Raza Hussain
