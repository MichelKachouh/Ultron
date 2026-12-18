"""Prototype-only meter for actual, uncompressed TTS samples; no backend hooks."""
from array import array
import math
import sys
import wave


def pcm_level(pcm: bytes) -> float:
    """RMS of little-endian signed 16-bit mono samples, with display gain."""
    if len(pcm) % 2:
        raise ValueError("Incomplete PCM sample")
    samples = array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples:
        return 0.0
    rms = math.sqrt(sum(value * value for value in samples) / len(samples)) / 32768
    return min(1.0, rms * 6)


class WaveEnvelope:
    """20 ms sample windows. Silence, missing audio and finished audio stay zero."""
    def __init__(self, path):
        with wave.open(str(path), "rb") as audio:
            if audio.getnchannels() != 1 or audio.getsampwidth() != 2 or audio.getcomptype() != "NONE":
                raise ValueError("Expected uncompressed mono PCM16 WAV")
            rate = audio.getframerate()
            self.duration = audio.getnframes() / rate
            size = max(1, round(rate * .02))
            self.window_seconds = size / rate
            self.levels = []
            while block := audio.readframes(size):
                self.levels.append(pcm_level(block))

    def at(self, seconds):
        if not math.isfinite(seconds) or seconds < 0 or seconds >= self.duration:
            return 0.0
        return self.levels[min(len(self.levels)-1, int(seconds / self.window_seconds))]
