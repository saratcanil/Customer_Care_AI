import os
from google.cloud import texttospeech, translate_v2 as translate
from langdetect import detect
os.environ['GOOGLE_APPLICATION_CREDENTIALS']='demo_service_account.json'
# Initialize Google Cloud Clients
tts_client = texttospeech.TextToSpeechClient()
translate_client = translate.Client()

# Mapping of detected language codes to Google Cloud TTS language codes
LANGUAGE_MAPPING = {
    "en": "en-US",
    "ml": "ml-IN",
    "hi": "hi-IN"
    # Add more as needed
}

def detect_language(text):
    """Detects the language of the given text."""
    try:
        lang = detect(text)
        return lang
    except Exception as e:
        print("Error detecting language:", e)
        return "en"  # Default to English if detection fails

def text_to_speech(text, output_file="output.mp3"):
    """Converts text to speech in the detected language."""
    try:
        detected_lang = detect_language(text)
        language_code = LANGUAGE_MAPPING.get(detected_lang, "en-US")

        synthesis_input = texttospeech.SynthesisInput(text=text)
        voice = texttospeech.VoiceSelectionParams(
            language_code=language_code,
            ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL
        )
        audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)

        response = tts_client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )

        with open(output_file, "wb") as out:
            out.write(response.audio_content)
            
        return True
    except Exception as e:
        print("Error in text_to_speech:", e)
        return False

# Example Usage
if text_to_speech("hi what can i do for you"):  # Should generate English speech
    print("Text to speech conversion successful")
else:
    print("Text to speech conversion failed")
