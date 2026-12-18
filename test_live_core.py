"""Regression tests for spatial batches and real-audio envelopes."""
from collections import Counter
from pathlib import Path
import struct
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET

from ui.generate_holographic_core_v4 import build
from ui.generate_live_core import partition, DEST
from ui.live_audio import WaveEnvelope, pcm_level


class LiveGeometryTests(unittest.TestCase):
    def test_partition_preserves_every_seeded_component(self):
        original = build(.1)
        layers = partition(.1)
        signature = lambda item: tuple(sorted((key,value) for key,value in item.items() if key != "custom"))
        self.assertEqual(Counter(signature(item) for entries in original.values() for item in entries),
                         Counter(signature(item) for entries in layers.values() for item in entries))
        for name,entries in layers.items():
            self.assertTrue(entries, name)
            for item in entries:
                values = list(map(float,item["custom"].split()))
                self.assertEqual(len(values),4)
                self.assertIn(int(values[0]),range(5))
                self.assertGreaterEqual(values[1],0)
        self.assertEqual(layers,partition(.1))

    def test_committed_tables_use_supported_qt_attributes(self):
        files = list(DEST.glob("*.xml"))
        self.assertEqual(len(files),18)
        for path in files:
            root = ET.parse(path).getroot()
            self.assertEqual(root.tag,"InstanceTable")
            for entry in root:
                self.assertEqual(set(entry.attrib),{"position","eulerRotation","scale","color","custom"})


class AudioEnvelopeTests(unittest.TestCase):
    def test_silence_and_known_rms(self):
        self.assertEqual(pcm_level(b""),0)
        self.assertEqual(pcm_level(bytes(640)),0)
        self.assertAlmostEqual(pcm_level(struct.pack("<hh",1638,-1638)),1638/32768*6)
        self.assertEqual(pcm_level(struct.pack("<hh",32767,-32768)),1)
        with self.assertRaises(ValueError):
            pcm_level(b"\x00")

    def test_real_sample_timing_and_end_of_audio(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.wav"
            with wave.open(str(path),"wb") as audio:
                audio.setparams((1,2,16000,0,"NONE","not compressed"))
                audio.writeframes(bytes(640)+struct.pack("<320h",*([4000]*320))+bytes(640))
            envelope = WaveEnvelope(path)
            self.assertAlmostEqual(envelope.duration,.06)
            self.assertEqual(envelope.at(.01),0)
            self.assertGreater(envelope.at(.03),.7)
            self.assertEqual(envelope.at(.05),0)
            for t in (-1,.06,100,float("nan"),float("inf")):
                self.assertEqual(envelope.at(t),0)

    def test_unsupported_audio_is_not_misread_as_amplitude(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"stereo.wav"
            with wave.open(str(path),"wb") as audio:
                audio.setparams((2,2,16000,0,"NONE","not compressed"))
                audio.writeframes(bytes(640))
            with self.assertRaises(ValueError):
                WaveEnvelope(path)


if __name__ == "__main__":
    unittest.main()
