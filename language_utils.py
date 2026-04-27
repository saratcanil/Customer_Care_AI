from googletrans import Translator
import logging

# Initialize logger
logger = logging.getLogger(__name__)

# Initialize translator
translator = Translator()

def detect_language(text):
    """
    Detect the language of the input text using Google Translator
    Returns language code (e.g., 'ml' for Malayalam, 'hi' for Hindi, 'en' for English)
    """
    try:
        if not text or text.isspace():
            return 'en'
            
        detection = translator.detect(text)
        logger.info(f"Detected language: {detection.lang} (confidence: {detection.confidence})")
        
        # Map language codes to our supported formats
        language_map = {
            'ml': 'ml-IN',
            'hi': 'hi-IN',
            'en': 'en-US'
        }
        
        detected_lang = detection.lang.lower()
        return language_map.get(detected_lang, 'en-US')
        
    except Exception as e:
        logger.error(f"Error detecting language: {str(e)}")
        return 'en-US'  # Default to English on error
