import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "").strip()
TARGET_LANG = os.getenv("TARGET_LANG", "ta").strip()
DB_PATH = os.getenv("DB_PATH", "voxbridge.db").strip()
