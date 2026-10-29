
import json
import subprocess
import threading
from pathlib import Path

from vosk import KaldiRecognizer, Model

from voice.audio import SAMPLE_RATE


class SpeechRecognitionEngine:
    def __init__(self, model_path):
        path = Path(model_path)

        if not path.is_dir():
            raise FileNotFoundError(
                f"Vosk model not found: {path}"
            )

        self.model = Model(str(path))

    def transcribe(self, audio_bytes):
        if not audio_bytes:
            return ""

        recognizer = KaldiRecognizer(
            self.model,
            SAMPLE_RATE
        )

        recognizer.AcceptWaveform(audio_bytes)

        result = json.loads(recognizer.FinalResult())

        return result.get("text", "").strip()


TTS_SCRIPT = r"""
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $synth.Speak([Console]::In.ReadToEnd())
}
finally {
    $synth.Dispose()
}
"""


class SpeechSynthesisEngine:
    def __init__(self):
        self._process = None
        self._lock = threading.RLock()

    def speak(self, text, cancel_event=None):
        if not text or not text.strip():
            return

        with self._lock:
            if cancel_event and cancel_event.is_set():
                return

            process = subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    TTS_SCRIPT,
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )

            self._process = process

        try:
            process.communicate(input=text)

            if process.returncode != 0:
                if cancel_event and cancel_event.is_set():
                    return

                raise RuntimeError(
                    "Windows speech synthesis failed"
                )

        finally:
            with self._lock:
                if self._process is process:
                    self._process = None

    def stop(self):
        with self._lock:
            process = self._process

        if process and process.poll() is None:
            process.terminate()

            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    def close(self):
        self.stop()
