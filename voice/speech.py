"""Local streaming Vosk recognition and cancellable Windows speech output."""
import json
import os
import subprocess
import threading
import time
from pathlib import Path

from voice.audio import SAMPLE_RATE


class RecognitionStream:
    def __init__(self, recognizer, stop_event=None, on_partial=None):
        self.recognizer = recognizer
        self.stop_event = stop_event or threading.Event()
        self.on_partial = on_partial
        self.segments = []
        self.last_partial = ""
        self.last_emit = 0

    def feed(self, pcm):
        if self.stop_event.is_set():
            return
        if self.recognizer.AcceptWaveform(pcm):
            text = json.loads(self.recognizer.Result()).get("text", "").strip()
            if text:
                self.segments.append(text)
            partial = " ".join(self.segments)
        else:
            partial = " ".join(self.segments + [json.loads(self.recognizer.PartialResult()).get("partial", "")]).strip()
        now = time.monotonic()
        if self.on_partial and partial != self.last_partial and now-self.last_emit >= .1:
            self.last_partial, self.last_emit = partial, now
            self.on_partial(partial)

    def finish(self):
        if self.stop_event.is_set():
            return ""
        tail = json.loads(self.recognizer.FinalResult()).get("text", "").strip()
        return " ".join(self.segments + ([tail] if tail else [])).strip()


class SpeechRecognitionEngine:
    def __init__(self, model_path):
        from vosk import Model
        path = Path(model_path)
        if not path.is_dir():
            raise FileNotFoundError(f"Vosk model not found: {path}")
        self.model = Model(str(path))

    def stream(self, stop_event=None, on_partial=None):
        from vosk import KaldiRecognizer
        return RecognitionStream(KaldiRecognizer(self.model, SAMPLE_RATE), stop_event, on_partial)

    def transcribe(self, audio_bytes, stop_event=None):
        stream = self.stream(stop_event)
        for offset in range(0, len(audio_bytes or b""), 3200):
            if stream.stop_event.is_set():
                return ""
            stream.feed(audio_bytes[offset:offset+3200])
        return stream.finish()

    def listen(self, microphone, stop_event, on_partial=None):
        stream = self.stream(stop_event, on_partial)
        audio = microphone.record_utterance(stop_event, on_chunk=stream.feed)
        return stream.finish() if audio and not stop_event.is_set() else ""


TTS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = New-Object System.Text.UTF8Encoding
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try { $synth.Speak([Console]::In.ReadToEnd()) }
finally { $synth.Dispose() }
"""


class SpeechSynthesisEngine:
    def __init__(self):
        self._process = None
        self._lock = threading.RLock()
        self._speaking = threading.Lock()
        self._closed = False

    def speak(self, text, cancel_event=None):
        if not text or not text.strip():
            return
        if not self._speaking.acquire(blocking=False):
            raise RuntimeError("Speech synthesis already active")
        process = None
        try:
            with self._lock:
                if self._closed or (cancel_event and cancel_event.is_set()):
                    return
                executable = Path(os.environ.get("SystemRoot", r"C:\Windows"))/"System32/WindowsPowerShell/v1.0/powershell.exe"
                process = subprocess.Popen([str(executable), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", TTS_SCRIPT],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                    text=True, encoding="utf-8", creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                self._process = process
            payload = text[:20000]
            deadline = time.monotonic()+300
            while True:
                if cancel_event and cancel_event.is_set():
                    self.stop()
                if time.monotonic() > deadline:
                    self.stop()
                    raise TimeoutError("Speech synthesis timed out")
                try:
                    process.communicate(input=payload, timeout=.1)
                    break
                except subprocess.TimeoutExpired:
                    payload = None
            if process.returncode and not (cancel_event and cancel_event.is_set()):
                raise RuntimeError("Windows speech synthesis failed")
        finally:
            try:
                if process:
                    self.stop()
                    process.communicate(timeout=2)
            finally:
                with self._lock:
                    if self._process is process:
                        self._process = None
                self._speaking.release()

    def stop(self):
        with self._lock:
            process = self._process
            if process and process.poll() is None:
                try:
                    process.terminate()
                except OSError:
                    if process.poll() is None:
                        raise
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=2)

    def close(self):
        with self._lock:
            self._closed = True
        self.stop()
