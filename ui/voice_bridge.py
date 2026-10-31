"""Audio-only Qt bridge. Recognized text must go through Dashboard.sendMessage."""
import os
import threading
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from voice.audio import AudioCapture
from voice.controller import VoiceController
from voice.speech import SpeechRecognitionEngine, SpeechSynthesisEngine


class VoiceBridge(QObject):
    event = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.controller = VoiceController()
        device = os.getenv("ULTRON_INPUT_DEVICE")
        if device and device.isdigit():
            device = int(device)
        self.microphone = AudioCapture(self.controller, device=device)
        self.recognizer = None
        self.speaker = SpeechSynthesisEngine()
        self.model_path = Path(os.getenv("ULTRON_VOSK_MODEL", str(Path(__file__).resolve().parents[1]/"models/vosk-en")))
        self._lock = threading.RLock()
        self._worker = None
        self._stop = threading.Event()
        self._closed = False

    def _start(self, kind, work):
        with self._lock:
            if self._closed or self._worker is not None:
                return False
            stop = self._stop = threading.Event()

            def run():
                text, error = "", ""
                try:
                    text = work(stop) or ""
                except Exception as exc:
                    error = type(exc).__name__
                finally:
                    with self._lock:
                        if not self._closed:
                            self.event.emit(dict(kind=kind, text=text, error=error, cancelled=stop.is_set()))
                        self._worker = None
            self._worker = threading.Thread(target=run, name="UltronAudio", daemon=False)
            self._worker.start()
            return True

    def listen(self):
        if self.controller.is_muted():
            return False
        def capture(stop):
            if self.recognizer is None:
                self.recognizer = SpeechRecognitionEngine(self.model_path)
            if stop.is_set():
                return ""
            self.event.emit(dict(kind="listening"))
            return self.recognizer.listen(self.microphone, stop,
                lambda text: self.event.emit(dict(kind="partial",text=text)) if not stop.is_set() else None)
        return self._start("capture_done", capture)

    def speak(self, text):
        def speech(stop):
            def activity(level):
                if not stop.is_set() and not self._closed:
                    self.event.emit(dict(kind="speech_activity", level=level))
            return self.speaker.speak(text, stop, on_activity=activity)
        return self._start("speech_done", speech)

    def mute(self, muted):
        if muted:
            self.controller.mute()
            self.interrupt()
        else:
            self.controller.unmute()

    def interrupt(self):
        with self._lock:
            self._stop.set()
        self.speaker.stop()

    def close(self):
        with self._lock:
            self._closed = True
            worker = self._worker
        self.interrupt()
        if worker and worker is not threading.current_thread():
            worker.join(timeout=10)
            if worker.is_alive():
                raise RuntimeError("Audio worker is still shutting down")
        self.speaker.close()
        self.recognizer = None
