import os
from google.cloud import speech
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Set Google Cloud credentials
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'speech_to_text_demo.json'

def test_transcribe():
    try:
        logger.info("Creating Speech-to-Text client...")
        client = speech.SpeechClient()
        logger.info("Client created successfully")
        
        # Create a simple audio content (1 second of silence)
        audio_content = b'RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x00\x00\x00'
        
        audio = speech.RecognitionAudio(content=audio_content)
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=16000,
            language_code="en-US",
        )
        
        logger.info("Sending test request to Google Speech-to-Text API...")
        response = client.recognize(config=config, audio=audio)
        logger.info("Test request successful!")
        logger.info(f"Response: {response}")
        return True
        
    except Exception as e:
        logger.error(f"Error testing Speech-to-Text: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    test_transcribe()
