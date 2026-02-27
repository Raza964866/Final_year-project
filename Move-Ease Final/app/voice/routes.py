import os
import requests
from flask import request, jsonify, render_template, current_app
from app.voice import bp

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
CARTESIA_API_KEY = os.environ.get("CARTESIA_API_KEY")

@bp.route('/transcribe', methods=['POST'])
def transcribe():
    """
    VOICE-TO-TEXT CONVERSION ENDPOINT
    Converts uploaded audio files to text using Groq's Whisper API
    Used in voice chat feature for speech recognition
    """
    
    # STEP 1: Validate audio file upload
    if 'audio' not in request.files:
        return jsonify({"error": "No audio file provided"}), 400
        
    # Get the uploaded audio file from the request
    audio_file = request.files['audio']
    
    # STEP 2: Save audio file temporarily for API processing
    # Groq API requires a file path, not just raw bytes
    temp_path = "temp_audio.webm"  # WebM format from browser recording
    audio_file.save(temp_path)
    
    try:
        # STEP 3: Send audio to Groq Whisper API for transcription
        with open(temp_path, "rb") as file:
            # Prepare multipart form data for API request
            files = {"file": (temp_path, file, "audio/webm")}
            data = {"model": "whisper-large-v3"}  # Use Groq's best Whisper model
            headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
            
            # Make API request to Groq's transcription endpoint
            response = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers=headers,
                files=files,
                data=data
            )
            
        # STEP 4: Process API response
        if response.status_code == 200:
            # Extract transcribed text from API response
            text = response.json().get('text', '')
            return jsonify({"text": text})  # Return transcribed text to frontend
        else:
            # Handle API errors (rate limits, invalid audio, etc.)
            return jsonify({"error": f"Groq Error: {response.text}"}), 500
            
    except Exception as e:
        # Handle network errors, file issues, etc.
        return jsonify({"error": str(e)}), 500
    finally:
        # STEP 5: Clean up temporary file (always executed)
        if os.path.exists(temp_path):
            os.remove(temp_path)  # Delete temp file to save disk space



@bp.route('/agent-handler', methods=['POST'])
def agent_handler():
    """
    AI AGENT PROCESSING ENDPOINT
    Takes transcribed text and processes it through the AI agent system
    Returns AI-generated response about MoveEase services
    """
    
    # STEP 1: Extract text from request (from transcribe endpoint or direct text input)
    data = request.json
    user_text = data.get('text')
    
    # Import LangChain message format for AI processing
    from langchain_core.messages import HumanMessage
    
    # Validate that text was provided
    if not user_text:
        return jsonify({"error": "No text provided"}), 400
        
    try:
        # STEP 2: Process text through AI agent system
        # Lazy import to avoid circular dependency issues
        from app.agents.graph import app_graph
        
        # Prepare input for AI agent in LangChain format
        inputs = {"messages": [HumanMessage(content=user_text)]}
        
        # Invoke the AI agent graph (Translation → Router → Info Agent)
        # This processes the user's question through:
        # 1. Translation agent (if needed)
        # 2. Router agent (determines response type)
        # 3. Info agent (RAG search + AI response generation)
        result = app_graph.invoke(inputs)
        
        # STEP 3: Extract AI response from agent result
        # The result contains a list of messages, we want the last AI response
        response_text = result['messages'][-1].content
        
        # Return AI response to frontend for display or TTS conversion
        return jsonify({"response": response_text})
        
    except Exception as e:
        # STEP 4: Handle AI processing errors gracefully
        print(f"Agent Error: {e}")  # Log error for debugging
        import traceback
        traceback.print_exc()  # Print full error trace for debugging
        
        # Return safe fallback response instead of crashing
        # Status 200 to avoid frontend error handling
        return jsonify({"response": "Sorry, something went wrong."}), 200




@bp.route('/tts', methods=['POST'])
def tts():
    """
    TEXT-TO-SPEECH CONVERSION ENDPOINT
    Converts AI response text to audio using Cartesia API
    Returns WAV audio file for voice chat playback
    """
    
    # STEP 1: Extract text from request (AI response from agent-handler)
    data = request.json
    text = data.get('text')
    
    # Validate that text was provided
    if not text:
        return jsonify({"error": "No text provided"}), 400
        
    # STEP 2: Prepare Cartesia TTS API request
    url = "https://api.cartesia.ai/tts/bytes"
    headers = {
        "Cartesia-Version": "2024-06-10",           # API version
        "X-API-Key": CARTESIA_API_KEY,              # Authentication
        "Content-Type": "application/json"
    }
    
    # Configure TTS parameters for high-quality English speech
    payload = {
        "model_id": "sonic-english",                 # Cartesia's English TTS model
        "transcript": text,                          # Text to convert to speech
        "voice": {
            "mode": "id",                            # Use predefined voice
            "id": "79a125e8-cd45-4c13-8a67-188112f4dd22"  # Professional English voice ID
        },
        "output_format": {
            "container": "wav",                      # WAV audio format
            "encoding": "pcm_s16le",                 # 16-bit PCM encoding
            "sample_rate": 22050                     # 22kHz sample rate (good quality)
        }
    }
    
    # STEP 3: Make API request to Cartesia TTS service
    response = requests.post(url, headers=headers, json=payload, timeout=15)
    
    try:
        # STEP 4: Process TTS API response
        if response.status_code == 200:
            # Return raw audio bytes with proper content type
            # Frontend can play this directly as audio
            return response.content, 200, {'Content-Type': 'audio/wav'}
        else:
            # Handle TTS API errors (rate limits, invalid text, etc.)
            print(f"Cartesia TTS Error: {response.status_code} - {response.text}")
            return jsonify({"error": f"Cartesia Error: {response.text}"}), 500
            
    except requests.exceptions.Timeout:
        # Handle timeout errors (TTS can be slow for long text)
        print("TTS timeout - skipping audio")
        return jsonify({"error": "TTS timeout"}), 500