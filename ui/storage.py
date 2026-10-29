"""Versioned, atomic multi-conversation storage kept separate from legacy memory."""

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from config import BASE_DIR

CONVERSATIONS_FILE = BASE_DIR / "conversations.json"


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class ConversationStore:
    def __init__(self, path=None):
        self.path = Path(path or CONVERSATIONS_FILE)
        self.conversations = []
        self.load()

    def load(self):
        if not self.path.exists():
            self.conversations = []
            return
        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict) or payload.get("version") != 1 or not isinstance(payload.get("conversations"), list):
            raise ValueError("Unsupported conversation store")
        self.conversations = payload["conversations"]

    def create(self, title="New conversation"):
        now = utc_now()
        conversation = {"id": str(uuid.uuid4()), "title": title, "created_at": now, "updated_at": now, "messages": []}
        self.conversations.insert(0, conversation)
        self.save()
        return conversation

    def get(self, conversation_id):
        return next((item for item in self.conversations if item["id"] == conversation_id), None)

    def save(self):
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, prefix=".ultron-conversations-", suffix=".tmp", delete=False) as handle:
                temp_path = handle.name
                json.dump({"version": 1, "conversations": self.conversations}, handle, indent=2, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, self.path)
        finally:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)

    def delete(self, conversation_id):
        before = len(self.conversations)
        self.conversations = [item for item in self.conversations if item["id"] != conversation_id]
        if len(self.conversations) != before:
            self.save()
            return True
        return False

    def clear(self):
        self.conversations = []
        self.save()
