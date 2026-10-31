"""Bounded local PCM capture with WebRTC VAD and pre-roll. No audio files."""
from collections import deque
import queue
import threading
import time

SAMPLE_RATE = 16000
BLOCK_SIZE = 320


class UtteranceDetector:
    def __init__(self, vad=None):
        if vad is None:
            import webrtcvad
            vad = webrtcvad.Vad(2)
        self.vad = vad
        self.pre_roll = deque(maxlen=10)
        self.started = False
        self.voiced = self.onset = self.silence = 0
        self.done = False

    def feed(self, pcm):
        if len(pcm) != BLOCK_SIZE * 2:
            raise ValueError("Expected 20 ms mono int16 PCM at 16 kHz")
        speech = self.vad.is_speech(pcm, SAMPLE_RATE)
        if not self.started:
            self.pre_roll.append(pcm)
            self.onset = self.onset + 1 if speech else 0
            self.voiced = self.onset
            if self.onset < 3:
                return []
            self.started = True
            return list(self.pre_roll)
        self.voiced += int(speech)
        self.silence = 0 if speech else self.silence + 1
        self.done = self.silence >= 30
        return [pcm]

    @property
    def valid(self):
        return self.started and self.voiced >= 10


class AudioCapture:
    def __init__(self, controller, device=None, stream_factory=None, detector_factory=UtteranceDetector):
        self.controller = controller
        self.device = device
        self.stream_factory = stream_factory
        self.detector_factory = detector_factory

    def list_devices(self):
        import sounddevice as sd
        return sd.query_devices()

    def record_utterance(self, stop_event, on_chunk=None):
        if self.controller.is_muted():
            raise PermissionError("Microphone is muted")
        if stop_event.is_set():
            return None
        import sounddevice as sd
        factory = self.stream_factory or sd.RawInputStream
        if self.stream_factory is None:
            sd.check_input_settings(device=self.device, channels=1, dtype="int16", samplerate=SAMPLE_RATE)
        frames = queue.Queue(maxsize=100)
        overflow = threading.Event()
        detector = self.detector_factory()
        recorded = []
        started = time.monotonic()

        def callback(indata, frame_count, time_info, status):
            if stop_event.is_set() or self.controller.is_muted():
                return
            if status:
                overflow.set()
                return
            try:
                frames.put_nowait(bytes(indata))
            except queue.Full:
                overflow.set()

        with factory(samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=BLOCK_SIZE,
                     device=self.device, callback=callback):
            count = 0
            while not stop_event.is_set() and not self.controller.is_muted():
                if overflow.is_set():
                    raise RuntimeError("Microphone audio overflow; utterance discarded")
                elapsed = time.monotonic()-started
                if elapsed >= 15 or count >= 750:
                    if detector.started:
                        raise TimeoutError("Utterance too long; incomplete command discarded")
                    break
                if not detector.started and elapsed >= 8:
                    break
                try:
                    pcm = frames.get(timeout=.05)
                except queue.Empty:
                    continue
                count += 1
                was_started = detector.started
                accepted = detector.feed(pcm)
                if detector.started and not was_started:
                    self.controller.emit("voice.speech_detected")
                for chunk in accepted:
                    recorded.append(chunk)
                    if on_chunk:
                        on_chunk(chunk)
                if detector.done:
                    break
        if overflow.is_set():
            raise RuntimeError("Microphone audio overflow; utterance discarded")
        if stop_event.is_set() or self.controller.is_muted() or not detector.valid:
            return None
        return b"".join(recorded)
