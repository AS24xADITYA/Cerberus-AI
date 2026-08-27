import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

_client = None
_client_initialized = False

def get_client() -> Groq | None:
    global _client, _client_initialized
    if _client_initialized:
        return _client
        
    api_key = os.getenv("GROQ_API_KEY")
    if api_key:
        try:
            _client = Groq(api_key=api_key, max_retries=1, timeout=8.0)
        except Exception:
            _client = None
    else:
        _client = None
        
    _client_initialized = True
    return _client
