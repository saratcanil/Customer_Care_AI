import os
import pyaudio
import io
from google.cloud import speech
import logging
import queue

# Set Google Cloud credentials
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'speech_to_text_demo.json'

# Initialize Google Cloud Clients
speech_client = speech.SpeechClient()

# Initialize logger
logger = logging.getLogger(__name__)

# Audio stream parameters
RATE = 16000
CHUNK = int(RATE / 10)  # 100ms chunks
FORMAT = pyaudio.paInt16
CHANNELS = 1

__all__ = ['speech_client', 'RATE', 'transcribe_audio']

def audio_callback(in_data, frame_count, time_info, status):
    """Callback function to capture microphone input."""
    audio_queue.put(in_data)
    return (in_data, pyaudio.paContinue)

def recognize_stream():
    """Captures real-time speech and transcribes it."""
    p = pyaudio.PyAudio()
    
    # Open microphone stream
    stream = p.open(format=pyaudio.paInt16,
                    channels=1,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK,
                    stream_callback=audio_callback)

    print("Listening...")

    streaming_config = speech.StreamingRecognitionConfig(
        config=speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=RATE,
            language_code="en-US"
        ),
        interim_results=True
    )

    def generate_audio():
        """Yields audio data from the microphone to Google Cloud API."""
        while True:
            data = audio_queue.get()
            if data is None:
                continue  # Keep the stream alive if no data
            yield speech.StreamingRecognizeRequest(audio_content=data)

    try:
        responses = speech_client.streaming_recognize(streaming_config, generate_audio())

        for response in responses:
            for result in response.results:
                transcript = result.alternatives[0].transcript
                print("Transcript:", transcript)

    except Exception as e:
        print("Error:", e)
    finally:
        stream.stop_stream()
        stream.close()
        p.terminate()

def transcribe_audio(audio_file_path, language='ml-IN'):
    """
    Transcribe audio file using Google Cloud Speech-to-Text
    """
    try:
        # Verify file exists and has content
        if not os.path.exists(audio_file_path):
            logger.error(f"Audio file does not exist: {audio_file_path}")
            return ""
            
        file_size = os.path.getsize(audio_file_path)
        logger.info(f"Processing audio file: {audio_file_path} (size: {file_size} bytes)")
        
        # Read and analyze the audio file content
        with open(audio_file_path, 'rb') as audio_file:
            content = audio_file.read()
            
        logger.info(f"Read {len(content)} bytes from audio file")
        
        # Analyze first few bytes to verify WAV header
        if len(content) > 44:  # WAV header is 44 bytes
            header = content[:44]
            logger.info(f"WAV header: {header[:4]}")  # Should be b'RIFF'
            if header[:4] != b'RIFF':
                logger.error("Invalid WAV file - missing RIFF header")
                return ""
            
            # Get audio format details from WAV header
            channels = int.from_bytes(header[22:24], 'little')
            sample_rate = int.from_bytes(header[24:28], 'little')
            bits_per_sample = int.from_bytes(header[34:36], 'little')
            
            logger.info(f"WAV format: {channels} channels, {sample_rate} Hz, {bits_per_sample} bits per sample")
            
            if channels != 1 or sample_rate != 16000 or bits_per_sample != 16:
                logger.warning(f"Non-standard WAV format detected. Expected: 1 channel, 16000 Hz, 16 bits. Got: {channels} channels, {sample_rate} Hz, {bits_per_sample} bits")
        
        # Create the audio input object
        audio = speech.RecognitionAudio(content=content)
        
        # Configure recognition settings
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=16000,
            language_code='en-US',
            alternative_language_codes=['ml-IN', 'hi-IN'],
            enable_automatic_punctuation=True,
            audio_channel_count=1,
            enable_word_confidence=True,
            model='default'
        )

        logger.info("Sending request to Google Speech-to-Text API...")
        client = speech.SpeechClient()
        response = client.recognize(config=config, audio=audio)
        
        if not response.results:
            logger.warning("No transcription results received from API")
            return ""

        # Log all alternatives for debugging
        for i, result in enumerate(response.results):
            logger.info(f"Result {i+1}:")
            for j, alternative in enumerate(result.alternatives):
                logger.info(f"  Alternative {j+1}: '{alternative.transcript}' (confidence: {alternative.confidence})")

        transcript = response.results[0].alternatives[0].transcript
        confidence = response.results[0].alternatives[0].confidence

        logger.info(f"Selected transcription: '{transcript}' (confidence: {confidence})")
        return transcript

    except Exception as e:
        logger.error("Error in transcribe_audio:")
        logger.error(str(e))
        import traceback
        logger.error(traceback.format_exc())
        return ""

if __name__ == "__main__":
    audio_queue = queue.Queue()
    recognize_stream()
