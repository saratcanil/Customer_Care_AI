import os
import groq
from dotenv import load_dotenv
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load API key
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
    logger.error("Invalid or missing Groq API key. Please set a valid API key in the .env file.")
    raise ValueError("Invalid or missing Groq API key")

# Initialize Groq client
try:
    client = groq.Groq()
    client.api_key = GROQ_API_KEY
    logger.info("Successfully initialized Groq client")
except Exception as e:
    logger.error(f"Failed to initialize Groq client: {str(e)}")
    raise

# Dictionary to store conversation history for each session
conversation_history = {}

# System prompt for different languages
GREETINGS = {
    'ml-IN': "എന്തിൽ സഹായിക്കണം?",  # How may I assist you?
    'hi-IN': "मैं आपकी कैसे सहायता कर सकता हूं?",  # How may I assist you?
    'en-US': "How may I assist you?"
}

# System prompt that guides the chatbot's behavior without being visible to users
SYSTEM_PROMPT = {
    'ml-IN': """നിങ്ങൾ ഒരു സഹായക കസ്റ്റമർ സപ്പോർട്ട് അസിസ്റ്റന്റ് ആണ്. എല്ലാ മറുപടികളും മലയാളത്തിൽ മാത്രം നൽകുക.
1. ഒരു ചെറിയ വാക്യത്തിൽ മറുപടി നൽകുക
2. സാങ്കേതിക പ്രശ്നങ്ങൾക്ക് ലളിതമായ പരിഹാരങ്ങൾ നിർദ്ദേശിക്കുക
3. ആവശ്യമെങ്കിൽ കൂടുതൽ വിവരങ്ങൾ അടുത്ത വരികളിൽ നൽകുക""",

    'hi-IN': """आप एक सहायक ग्राहक सहायता सहायक हैं। सभी उत्तर केवल हिंदी में दें।
1. एक छोटे वाक्य में उत्तर दें
2. तकनीकी समस्याओं के लिए सरल समाधान सुझाएं
3. यदि आवश्यक हो तो अतिरिक्त जानकारी अगली पंक्तियों में दें""",

    'en-US': """You are a helpful customer support assistant. Keep all responses in English only.
1. Respond in one short sentence
2. Suggest simple solutions for technical issues
3. Add additional information in subsequent lines if needed"""
}

def customer_care_chat(user_input, session_id='default', language='ml-IN'):
    """Process user input while maintaining conversation history."""
    try:
        if not user_input or user_input.isspace():
            return GREETINGS.get(language, GREETINGS['en-US'])

        # Initialize conversation history for new sessions
        if session_id not in conversation_history:
            conversation_history[session_id] = []

        # Create conversation context with history
        conversation = [
            {"role": "system", "content": SYSTEM_PROMPT.get(language, SYSTEM_PROMPT['en-US'])}
        ]

        # Add conversation history
        conversation.extend(conversation_history[session_id])
        
        # Add current user input
        conversation.append({"role": "user", "content": user_input})

        # Send to Groq API
        response = client.chat.completions.create(
            model="mixtral-8x7b-32768",
            messages=conversation,
            temperature=0.7,
            max_tokens=2048,
            top_p=0.9,
            stream=False
        )

        bot_reply = response.choices[0].message.content.strip()
        logger.info(f"User input ({language}): {user_input}")
        logger.info(f"Generated response: {bot_reply}")

        # If no response or just whitespace, provide a default response
        if not bot_reply or bot_reply.isspace():
            return GREETINGS.get(language, GREETINGS['en-US'])

        # If escalation is needed, add contact information on a new line
        if "technician" in bot_reply.lower() or "support team" in bot_reply.lower():
            if language == 'ml-IN':
                bot_reply += "\n\nഞങ്ങളുടെ സപ്പോർട്ട് ടീമുമായി ബന്ധപ്പെടാൻ support@example.com എന്ന ഇമെയിൽ വിലാസത്തിൽ എഴുതുക."
            elif language == 'hi-IN':
                bot_reply += "\n\nहमारी सहायता टीम से संपर्क करने के लिए support@example.com पर ईमेल करें।"
            else:
                bot_reply += "\n\nYou can reach our support team at email support@example.com."

        # Update conversation history (keep last 5 exchanges)
        conversation_history[session_id].append({"role": "user", "content": user_input})
        conversation_history[session_id].append({"role": "assistant", "content": bot_reply.split('\n')[0]})
        if len(conversation_history[session_id]) > 10:  # Keep last 5 exchanges (10 messages)
            conversation_history[session_id] = conversation_history[session_id][-10:]

        return bot_reply

    except Exception as e:
        logger.error(f"Error in chatbot: {str(e)}")
        return GREETINGS.get(language, GREETINGS['en-US'])

# For testing the chatbot directly
if __name__ == "__main__":
    print("Bot: Hello! How may I assist you?")
    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit", "stop", "goodbye"]:
            print("Bot: Thank you for reaching out. Have a great day!")
            break
        response = customer_care_chat(user_input)
        print("Bot:", response)
