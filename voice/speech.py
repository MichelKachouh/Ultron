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

# The existing Windows output path supplies real viseme/silence events, not
# a PCM amplitude meter. Keep text exclusively on stdin, never in shell code.
TTS_ACTIVITY_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = New-Object System.Text.UTF8Encoding
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    Register-ObjectEvent -InputObject $synth -EventName VisemeReached -SourceIdentifier UltronViseme | Out-Null
    $prompt = $synth.SpeakAsync([Console]::In.ReadToEnd())
    do {
        foreach ($eventItem in @(Get-Event -SourceIdentifier UltronViseme -ErrorAction SilentlyContinue)) {
            [Console]::Out.WriteLine([int]$eventItem.SourceEventArgs.Viseme)
            [Console]::Out.Flush()
            Remove-Event -EventIdentifier $eventItem.EventIdentifier
        }
        Start-Sleep -Milliseconds 20
    } while (-not $prompt.IsCompleted)
    if ($prompt.Exception) { throw $prompt.Exception }
} finally {
    [Console]::Out.WriteLine(0)
    [Console]::Out.Flush()
    Unregister-Event -SourceIdentifier UltronViseme -ErrorAction SilentlyContinue
    $synth.Dispose()
}
"""


class SpeechSynthesisEngine:
    def __init__(self):
        self._process = None
        self._lock = threading.RLock()
        self._speaking = threading.Lock()
        self._closed = False

    def speak(self, text, cancel_event=None, on_activity=None):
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
                process = subprocess.Popen([str(executable), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", TTS_ACTIVITY_SCRIPT if on_activity else TTS_SCRIPT],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE if on_activity else subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL if on_activity else subprocess.PIPE,
                    text=True, encoding="utf-8", creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                self._process = process
            payload = text[:20000]
            if on_activity:
                self._stream_activity(process, payload, cancel_event, on_activity)
                if process.returncode and not (cancel_event and cancel_event.is_set()):
                    raise RuntimeError("Windows speech synthesis failed")
                return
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
                    if not on_activity:
                        process.communicate(timeout=2)
            finally:
                with self._lock:
                    if self._process is process:
                        self._process = None
                self._speaking.release()

    def _stream_activity(self, process, payload, cancel_event, callback):
        def notify(level):
            try:
                callback(level)
            except Exception:
                pass  # A visual observer must not break speech output.

        def read_activity():
            try:
                for line in iter(lambda: process.stdout.readline(64), ""):
                    try:
                        viseme = int(line.strip())
                    except ValueError:
                        continue
                    if 0 <= viseme <= 21 and not (cancel_event and cancel_event.is_set()):
                        notify(0.0 if viseme == 0 else 1.0)
            finally:
                process.stdout.close()

        reader = threading.Thread(target=read_activity, name="UltronSpeechActivity", daemon=False)
        reader.start()
        deadline = time.monotonic() + 300
        try:
            process.stdin.write(payload)
            process.stdin.close()
            while process.poll() is None:
                if cancel_event and cancel_event.is_set():
                    self.stop()
                    break
                if time.monotonic() > deadline:
                    self.stop()
                    raise TimeoutError("Speech synthesis timed out")
                time.sleep(.02)
        except (BrokenPipeError, OSError):
            if not (cancel_event and cancel_event.is_set()):
                raise
        finally:
            self.stop()
            try:
                if not process.stdin.closed:
                    process.stdin.close()
            except OSError:
                pass  # Cancellation can close the child while stdin flushes.
            reader.join(timeout=3)
            notify(0.0)
            if reader.is_alive():
                raise RuntimeError("Speech activity reader did not stop")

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
