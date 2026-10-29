
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
MEMORY_FILE = BASE_DIR / "memory.json"

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.5-flash-lite"
MAX_HISTORY_MESSAGES = 10


def _bounded_float(name, default, minimum, maximum):
    try:
        value = float(os.getenv(name, default))
    except (TypeError, ValueError):
        value = default
    return min(maximum, max(minimum, value))


def _bounded_int(name, default, minimum, maximum):
    try:
        value = int(os.getenv(name, default))
    except (TypeError, ValueError):
        value = default
    return min(maximum, max(minimum, value))


APPROVAL_TIMEOUT_SECONDS = _bounded_float("ULTRON_APPROVAL_TIMEOUT", 60.0, 1.0, 600.0)
TOOL_TIMEOUT_SECONDS = _bounded_float("ULTRON_TOOL_TIMEOUT", 5.0, 0.1, 60.0)
GEMINI_TIMEOUT_SECONDS = _bounded_float("ULTRON_GEMINI_TIMEOUT", 30.0, 1.0, 120.0)
GEMINI_RETRY_ATTEMPTS = _bounded_int("ULTRON_GEMINI_RETRY_ATTEMPTS", 3, 1, 5)
GEMINI_RETRY_INITIAL_DELAY = _bounded_float("ULTRON_GEMINI_RETRY_INITIAL_DELAY", 0.25, 0.0, 5.0)
GEMINI_RETRY_MAX_DELAY = _bounded_float("ULTRON_GEMINI_RETRY_MAX_DELAY", 2.0, 0.0, 10.0)
GEMINI_RETRY_JITTER = _bounded_float("ULTRON_GEMINI_RETRY_JITTER", 0.1, 0.0, 1.0)

SYSTEM_INSTRUCTION = (
    "You are ULTRON, a personal AI assistant. "
    "Your name is ULTRON. "
    "Be helpful, clear, concise, and professional. "
    "You are powered by Google's Gemini API. "
    "Be transparent about your capabilities and limitations. "
    "When using local tools, report only values actually returned. "
    "System identification is not a health diagnosis. Never invent unavailable "
    "CPU, GPU, memory, temperature, storage, or health information. Clearly say "
    "when a requested measurement is unavailable, denied, or failed, and never "
    "claim a tool ran unless its result says success."
)
