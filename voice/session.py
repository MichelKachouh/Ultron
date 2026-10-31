
import threading

from memory import load_memory, save_memory
from voice.audio import AudioCapture
from voice.controller import VoiceController
from voice.speech import (
    SpeechRecognitionEngine,
    SpeechSynthesisEngine,
)
from voice.states import VoiceState
from voice.approval import DenyVoiceApproval
from config import GEMINI_TIMEOUT_SECONDS


class VoiceCancellationToken:
    def __init__(self):
        self._event = threading.Event()

    @property
    def cancelled(self):
        return self._event.is_set()

    def cancel(self):
        self._event.set()


class VoiceSession:
    def __init__(
        self,
        intelligence,
        model_path,
        event_callback=None,
        approval_adapter=None,
        microphone=None, recognizer=None, speaker=None,
    ):
        self.intelligence = intelligence

        # Load memory first. If it is corrupted, initialization
        # fails without changing or overwriting the memory file.
        self.history = load_memory()

        self.controller = VoiceController(
            event_callback=event_callback
        )

        self.approval_adapter = approval_adapter or DenyVoiceApproval()
        self.microphone = microphone or AudioCapture(self.controller)
        self.recognizer = recognizer or SpeechRecognitionEngine(model_path)
        self.speaker = speaker or SpeechSynthesisEngine()

        self._lock = threading.RLock()
        self._worker = None
        self._stop_event = threading.Event()
        self._token = None
        self._closed = False

    def is_busy(self):
        with self._lock:
            return (
                self._worker is not None
                and self._worker.is_alive()
            )

    def start_listening(self):
        with self._lock:
            if self._closed:
                raise RuntimeError("Voice session is closed")

            if self._worker and self._worker.is_alive():
                return False

            if self.controller.is_muted():
                return False

            self._stop_event = threading.Event()
            self._token = VoiceCancellationToken()

            self._worker = threading.Thread(
                target=self._run_turn,
                daemon=False,
                name="UltronVoiceTurn",
            )

            self._worker.start()
            return True

    def _run_turn(self):
        token = self._token
        stop_event = self._stop_event

        try:
            self.controller.new_turn()
            self.controller.set_state(VoiceState.LISTENING)
            self.controller.emit("voice.listening_started")

            transcript = self.recognizer.listen(
                self.microphone, stop_event,
                lambda text: self.controller.emit("voice.transcript_partial", text=text)
                if not token.cancelled else None,
            )
            self.controller.emit("voice.listening_stopped")

            if token.cancelled or not transcript:
                return

            self.controller.emit(
                "voice.transcript_final",
                text=transcript
            )

            self.controller.set_state(VoiceState.THINKING)
            self.controller.emit("voice.thinking_started")

            def on_stream(chunk):
                if token.cancelled:
                    return

                self.controller.emit(
                    "voice.response_chunk",
                    text=chunk
                )

            # Use the existing Gemini intelligence pipeline.
            # The dispatcher remains responsible for tool
            # validation, authorization and execution.
            #
            # No automatic approval is provided by voice.
            response = self.intelligence.respond(
                user_input=transcript,
                history=self.history,
                approval_adapter=self.approval_adapter,
                cancellation_token=token,
                stream_callback=on_stream,
            )

            if token.cancelled or not response:
                return

            # Build memory entries using the existing format.
            updated_history = self.history + [
                {
                    "role": "user",
                    "parts": [{"text": transcript}],
                },
                {
                    "role": "model",
                    "parts": [{"text": response}],
                },
            ]

            # Save first, then update in-memory history.
            # If saving fails, do not report a successful turn.
            # Cancellation and persistence have one commit boundary. Cancellation
            # after this boundary stops playback but retains the completed answer.
            with self._lock:
                if token.cancelled:
                    return
                if load_memory() != self.history:
                    raise RuntimeError("Memory changed during voice turn; refusing to overwrite")
                save_memory(updated_history)
                self.history = updated_history

            if token.cancelled:
                return

            self.controller.emit(
                "voice.response_final",
                text=response
            )

            self.controller.set_state(VoiceState.SPEAKING)
            self.controller.emit("voice.speaking_started")

            self.speaker.speak(
                response,
                cancel_event=stop_event
            )

            if not token.cancelled:
                self.controller.emit(
                    "voice.speaking_stopped"
                )

        except Exception as error:
            if not token.cancelled:
                try:
                    self.controller.set_state(
                        VoiceState.ERROR
                    )
                except ValueError:
                    pass

                self.controller.emit(
                    "voice.engine_error",
                    error_type=type(error).__name__
                )

                # Do not print transcript, credentials, or provider exception bodies.

        finally:
            try:
                self.speaker.stop()
            finally:
                self.controller.reset()

    def interrupt(self):
        with self._lock:
            worker = self._worker

            if not worker or not worker.is_alive():
                return False

            self._stop_event.set()

            if self._token:
                self._token.cancel()

            self.speaker.stop()

        self.controller.emit("voice.turn_interrupted")
        return True

    def mute(self):
        self.controller.mute()
        self.interrupt()

    def unmute(self):
        self.controller.unmute()

    def close(self):
        with self._lock:
            self._closed = True
            worker = self._worker

        self.interrupt()

        if worker is threading.current_thread():
            return
        if worker and worker.is_alive():
            # A synchronous SDK read observes cancellation at its next chunk or
            # configured timeout. Do not abandon a non-daemon worker after 10s.
            worker.join(timeout=GEMINI_TIMEOUT_SECONDS + 5)

            if worker.is_alive():
                raise RuntimeError(
                    "Voice worker has not stopped"
                )

        self.speaker.close()
        self.recognizer = None

    def get_status(self):
        return {
            "state": self.controller.get_state().value,
            "muted": self.controller.is_muted(),
            "busy": self.is_busy(),
            "session_id": self.controller.session_id,
            "history_messages": len(self.history),
        }
