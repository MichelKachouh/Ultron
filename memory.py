
import json
import os
import tempfile

from config import MEMORY_FILE


class MemoryLoadError(Exception):
    pass


def load_memory():
    if not MEMORY_FILE.exists():
        return []

    try:
        with MEMORY_FILE.open("r", encoding="utf-8") as file:
            history = json.load(file)

        if not isinstance(history, list):
            raise ValueError("Memory must be a list.")

        for message in history:
            if not isinstance(message, dict):
                raise ValueError("Invalid memory entry.")

            if message.get("role") not in ("user", "model"):
                raise ValueError("Invalid message role.")

            parts = message.get("parts")
            if not isinstance(parts, list) or not parts:
                raise ValueError("Invalid message parts.")

            if not all(
                isinstance(part, dict)
                and isinstance(part.get("text"), str)
                for part in parts
            ):
                raise ValueError("Invalid message text.")

        return history

    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        raise MemoryLoadError(
            "Cannot safely load conversation memory."
        ) from error


def save_memory(history):
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=MEMORY_FILE.parent,
            prefix=".ultron-memory-",
            suffix=".tmp",
            delete=False
        ) as file:
            temp_path = file.name
            json.dump(history, file, indent=4, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_path, MEMORY_FILE)

    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)
