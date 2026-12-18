
from collections.abc import Callable
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4

from voice.states import VoiceState


ALLOWED_TRANSITIONS = {
    VoiceState.IDLE: {
        VoiceState.LISTENING,
        VoiceState.THINKING,
        VoiceState.ERROR,
    },
    VoiceState.LISTENING: {
        VoiceState.IDLE,
        VoiceState.THINKING,
        VoiceState.ERROR,
    },
    VoiceState.THINKING: {
        VoiceState.IDLE,
        VoiceState.SPEAKING,
        VoiceState.ERROR,
    },
    VoiceState.SPEAKING: {
        VoiceState.IDLE,
        VoiceState.LISTENING,
        VoiceState.ERROR,
    },
    VoiceState.ERROR: {VoiceState.IDLE},
}


class VoiceController:
    def __init__(self, event_callback=None):
        self._lock = RLock()
        self.state = VoiceState.IDLE
        self.microphone_muted = True
        self.session_id = str(uuid4())
        self.turn_id = None
        self.event_callback = event_callback

    def emit(self, event_type, **data):
        event = {
            "type": event_type,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "session_id": self.session_id,
            "turn_id": self.turn_id,
            "data": data,
        }

        if self.event_callback:
            try:
                self.event_callback(event)
            except Exception:
                # UI callbacks must not crash the backend.
                pass

        return event

    def get_state(self):
        with self._lock:
            return self.state

    def set_state(self, new_state):
        if not isinstance(new_state, VoiceState):
            raise TypeError("Invalid voice state")

        with self._lock:
            if new_state == self.state:
                return

            if new_state not in ALLOWED_TRANSITIONS[self.state]:
                raise ValueError(
                    f"Invalid transition: "
                    f"{self.state.value} -> {new_state.value}"
                )

            self.state = new_state

        self.emit("voice.state_changed", state=new_state.value)

    def mute(self):
        with self._lock:
            self.microphone_muted = True

        self.emit("voice.microphone_muted")

    def unmute(self):
        with self._lock:
            self.microphone_muted = False

        self.emit("voice.microphone_unmuted")

    def is_muted(self):
        with self._lock:
            return self.microphone_muted

    def new_turn(self):
        with self._lock:
            self.turn_id = str(uuid4())
            return self.turn_id

    def reset(self):
        with self._lock:
            self.state = VoiceState.IDLE
            self.turn_id = None

        self.emit("voice.state_changed", state="idle")
