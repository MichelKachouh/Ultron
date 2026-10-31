"""Explicit local audio checks. No Gemini requests or transcript persistence.

Run: python -m voice.diagnostics [--microphone] [--speaker]
The default synthesizes a known sentence to a temporary WAV and recognizes it.
"""
import argparse
from array import array
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import wave

from voice.audio import SAMPLE_RATE, UtteranceDetector, AudioCapture
from voice.controller import VoiceController
from voice.speech import SpeechRecognitionEngine, SpeechSynthesisEngine

WAVE_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
    $synth.SetOutputToWaveFile($env:ULTRON_TEST_WAVE, $format)
    $synth.Speak('Hello computer please tell me the current system status.')
} finally { $synth.Dispose() }
"""


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--microphone",action="store_true")
    parser.add_argument("--speaker",action="store_true")
    args=parser.parse_args()
    result={}
    with tempfile.TemporaryDirectory(prefix="ultron-voice-") as directory:
        path=Path(directory)/"known.wav"
        env=os.environ.copy();env["ULTRON_TEST_WAVE"]=str(path)
        executable=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32/WindowsPowerShell/v1.0/powershell.exe"
        run=subprocess.run([str(executable),"-NoProfile","-NonInteractive","-WindowStyle","Hidden","-Command",WAVE_SCRIPT],env=env,capture_output=True,timeout=20,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if run.returncode:raise RuntimeError("System.Speech WAV synthesis failed")
        with wave.open(str(path),"rb") as audio:
            assert audio.getframerate()==SAMPLE_RATE and audio.getnchannels()==1 and audio.getsampwidth()==2
            pcm=audio.readframes(audio.getnframes())
        model=Path(os.getenv("ULTRON_VOSK_MODEL",str(Path(__file__).resolve().parents[1]/"models/vosk-en")))
        started=time.perf_counter();recognizer=SpeechRecognitionEngine(model)
        result["model_load_seconds"]=round(time.perf_counter()-started,3)
        started=time.perf_counter();text=recognizer.transcribe(pcm)
        result.update(synthesized_seconds=len(pcm)/32000,recognition_seconds=round(time.perf_counter()-started,3),known_sentence_transcript=text)
        if "computer" not in text or "system" not in text:raise RuntimeError("Known speech recognition did not match")
        detector=UtteranceDetector();stream=recognizer.stream()
        padded=pcm+bytes(640*40)
        for offset in range(0,len(padded)-639,640):
            for chunk in detector.feed(padded[offset:offset+640]):stream.feed(chunk)
            if detector.done:break
        detected_text=stream.finish()
        result["vad_pipeline"]={"valid":detector.valid,"endpoint":detector.done,"transcript":detected_text}
        if not detector.valid or not detector.done or "computer" not in detected_text or "system" not in detected_text:
            raise RuntimeError("Synthetic speech VAD/recognition pipeline failed")
    if args.microphone:
        import sounddevice as sd
        frames=[];statuses=[]
        def receive(data,count,timing,status):
            frames.append(bytes(data))
            if status:statuses.append(str(status))
        with sd.RawInputStream(samplerate=16000,channels=1,dtype="int16",blocksize=320,callback=receive):
            time.sleep(1)
        samples=array("h",b"".join(frames))
        result["microphone"]={"frames":len(frames),"rms":round(math.sqrt(sum(x*x for x in samples)/max(1,len(samples)))/32768,6),"statuses":statuses}
        if not frames or statuses:raise RuntimeError("Microphone capture failed or overflowed")
        del frames,samples
        controller=VoiceController();controller.unmute();stop=threading.Event()
        timer=threading.Timer(.3,stop.set);timer.start();started=time.perf_counter()
        try:
            captured=AudioCapture(controller).record_utterance(stop)
        finally:timer.cancel();timer.join()
        result["microphone"]["cancelled_seconds"]=round(time.perf_counter()-started,3)
        if captured is not None or not stop.is_set():raise RuntimeError("Cancelled capture was not discarded")
    if args.speaker:
        speaker=SpeechSynthesisEngine()
        try:
            speaker.speak("Ultron voice output verification.")
            stop=threading.Event();timer=threading.Timer(1,stop.set);timer.start()
            started=time.perf_counter()
            try:speaker.speak("This is a cancellable speech test. "*30,stop)
            finally:timer.cancel();timer.join()
            result["speaker"]={"process_completed":True,"cancelled_seconds":round(time.perf_counter()-started,3),"audibility_verified":False}
        finally:speaker.close()
    print(json.dumps(result,indent=2))


if __name__=="__main__":main()
