from flask import Flask, request, jsonify, session
from google.cloud import speech
import os
import uuid
import base64
import tempfile
import time
import logging
from chatbot import customer_care_chat
from tts import text_to_speech
from stt import transcribe_audio
from language_utils import detect_language

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_url_path='', static_folder='static')
app.secret_key = os.urandom(24)

@app.route('/')
def home():
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
    return app.send_static_file('index.html')

@app.route('/process_audio', methods=['POST'])
def process_audio():
    temp_audio_path = None
    try:
        app.logger.info("Received audio processing request")
        
        if 'audio' not in request.files:
            app.logger.error("No audio file in request.files")
            return jsonify({'error': 'No audio file provided'}), 400

        audio_file = request.files['audio']
        if not audio_file or audio_file.filename == '':
            app.logger.error("No selected file")
            return jsonify({'error': 'No selected file'}), 400

        # Create a unique temporary file
        import uuid
        temp_dir = tempfile.gettempdir()
        temp_filename = f'audio_{uuid.uuid4().hex}.wav'
        temp_audio_path = os.path.join(temp_dir, temp_filename)
        
        app.logger.info(f"Saving audio to temporary file: {temp_audio_path}")
        audio_file.save(temp_audio_path)
        
        # Verify the saved audio file
        file_size = os.path.getsize(temp_audio_path)
        app.logger.info(f"Audio file saved. Size: {file_size} bytes")
        
        # Read and check WAV header
        with open(temp_audio_path, 'rb') as f:
            header = f.read(44)  # WAV header is 44 bytes
            if len(header) < 44:
                app.logger.error("Invalid WAV file - too short")
                return jsonify({'error': 'Invalid audio file format'}), 400
                
            if header[:4] != b'RIFF' or header[8:12] != b'WAVE':
                app.logger.error("Invalid WAV file - not a WAVE file")
                return jsonify({'error': 'Invalid audio file format'}), 400
                
            channels = int.from_bytes(header[22:24], 'little')
            sample_rate = int.from_bytes(header[24:28], 'little')
            bits_per_sample = int.from_bytes(header[34:36], 'little')
            
            app.logger.info(f"WAV format: {channels} channels, {sample_rate} Hz, {bits_per_sample} bits")
            
            if channels != 1 or sample_rate != 16000 or bits_per_sample != 16:
                app.logger.warning(f"Non-standard WAV format. Expected: 1 channel, 16000 Hz, 16 bits")

        if file_size == 0:
            app.logger.error("Empty audio file received")
            return jsonify({'error': 'Empty audio file'}), 400

        # Transcribe the audio
        app.logger.info("Starting transcription...")
        transcript = transcribe_audio(temp_audio_path)
        
        if not transcript:
            app.logger.error("Transcription failed")
            return jsonify({'error': 'Could not transcribe audio. Please speak clearly and try again.'}), 400

        app.logger.info(f"Transcription successful: {transcript}")

        # Get chatbot response
        detected_language = detect_language(transcript)
        app.logger.info(f"Detected language: {detected_language}")
        
        response_text = customer_care_chat(transcript, session.get('session_id', str(uuid.uuid4())), detected_language)
        app.logger.info(f"Chatbot response: {response_text}")

        # Convert to speech
        timestamp = int(time.time() * 1000)
        temp_file = os.path.join(tempfile.gettempdir(), f'tts_output_{timestamp}.mp3')
        success = text_to_speech(response_text.split('\n')[0].strip(), temp_file, detected_language)
        
        if not success:
            app.logger.error("Text-to-speech conversion failed")
            return jsonify({'error': 'Could not generate audio response'}), 500

        # Read the audio file and encode it to base64
        with open(temp_file, 'rb') as audio_file:
            audio_response = base64.b64encode(audio_file.read()).decode('utf-8')
        
        app.logger.info("Speech conversion complete")
        
        # Clean up temporary file
        os.remove(temp_file)
        app.logger.info(f"Cleaned up temporary speech file: {temp_file}")

        return jsonify({
            'transcript': transcript,
            'response': response_text,
            'detected_language': detected_language,
            'audio': audio_response
        })

    except Exception as e:
        app.logger.error(f"Error processing audio: {str(e)}")
        app.logger.exception("Full traceback:")
        return jsonify({'error': str(e)}), 500
        
    finally:
        # Clean up temporary file
        if temp_audio_path and os.path.exists(temp_audio_path):
            try:
                os.remove(temp_audio_path)
                app.logger.info(f"Cleaned up temporary file: {temp_audio_path}")
            except Exception as e:
                app.logger.warning(f"Failed to clean up temporary file: {str(e)}")

if __name__ == '__main__':
    # Check for required files
    if not os.path.exists('speech_to_text_demo.json'):
        logger.error("speech_to_text_demo.json not found")
        print("Error: speech_to_text_demo.json not found")
        print("Please make sure you have the Google Cloud credentials file")
        exit(1)
    
    if not os.path.exists('demo_service_account.json'):
        logger.error("demo_service_account.json not found")
        print("Error: demo_service_account.json not found")
        print("Please make sure you have the Google Cloud credentials file for text-to-speech")
        exit(1)
    
    os.makedirs('static', exist_ok=True)
    app.run(debug=True, port=5000)
