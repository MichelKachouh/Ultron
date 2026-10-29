
import queue
import time

import numpy as np
import sounddevice as sd


SAMPLE_RATE = 16000
BLOCK_SIZE = 1600
MAX_RECORD_SECONDS = 15
SILENCE_SECONDS = 1.2
MIN_SPEECH_SECONDS = 0.25
SPEECH_THRESHOLD = 0.015


class AudioCapture:
    def __init__(self, controller):
        self.controller = controller

    def list_devices(self):
        return sd.query_devices()

    def record_utterance(self, stop_event):
        if self.controller.is_muted():
            raise PermissionError("Microphone is muted")

        frames = queue.Queue(maxsize=32)
        recorded = []
        started = time.monotonic()
        last_speech = None
        speech_started = False
        speech_frames = 0
        sample_count = 0

        def callback(indata, frame_count, time_info, status):
            if stop_event.is_set() or self.controller.is_muted():
                return

            try:
                frames.put_nowait(indata.copy())
            except queue.Full:
                stop_event.set()

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=BLOCK_SIZE,
            callback=callback,
        ):
            while not stop_event.is_set():
                if self.controller.is_muted():
                    break

                now = time.monotonic()

                if now - started >= MAX_RECORD_SECONDS:
                    break

                try:
                    frame = frames.get(timeout=0.1)
                except queue.Empty:
                    continue

                recorded.append(frame)
                sample_count += len(frame)

                rms = float(
                    np.sqrt(np.mean(np.square(frame)))
                )

                if rms >= SPEECH_THRESHOLD:
                    if not speech_started:
                        self.controller.emit(
                            "voice.speech_detected"
                        )

                    speech_started = True
                    speech_frames += len(frame)
                    last_speech = now

                if (
                    speech_started
                    and last_speech is not None
                    and now - last_speech >= SILENCE_SECONDS
                ):
                    break

        if stop_event.is_set() or self.controller.is_muted():
            return None

        if not speech_started:
            return None

        if speech_frames / SAMPLE_RATE < MIN_SPEECH_SECONDS:
            return None

        if not recorded:
            return None

        audio = np.concatenate(recorded, axis=0).flatten()
        audio = np.clip(audio, -1.0, 1.0)

        return (audio * 32767).astype(np.int16).tobytes()
