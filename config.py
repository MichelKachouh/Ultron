
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
MEMORY_FILE = BASE_DIR / "memory.json"

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.5-flash-lite"
MAX_HISTORY_MESSAGES = 10

SYSTEM_INSTRUCTION = (
    "You are ULTRON, a personal AI assistant. "
    "Your name is ULTRON. "
    "Be helpful, clear, concise, and professional. "
    "You are powered by Google's Gemini API. "
    "Be transparent about your capabilities and limitations."
)
