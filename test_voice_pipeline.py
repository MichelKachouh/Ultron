"""Phase 5 deterministic tests; no microphone, network, or speaker required."""
import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import httpx
import memory
from audit import NULL_AUDIT_LOGGER
from control import CancellationToken
from intelligence import UltronIntelligence
from network import NetworkRetryPolicy
from test_tools import FakeClient, text_chunk, function_chunk
from tools.registry import TOOL_REGISTRY, ToolDefinition
from ui.storage import ConversationStore
from voice.audio import AudioCapture, UtteranceDetector
from voice.controller import VoiceController
from voice.session import VoiceSession
from voice.speech import RecognitionStream, SpeechSynthesisEngine, SpeechRecognitionEngine

SILENCE = bytes(640)
SPEECH = b"\x01\x00"*320


class AudioTests(unittest.TestCase):
    def detector(self):
        return UtteranceDetector(Mock(is_speech=lambda pcm, rate: pcm == SPEECH))

    def test_preroll_onset_and_endpoint(self):
        detector = self.detector()
        chunks = []
        for frame in [SILENCE]*8+[SPEECH]*12+[SILENCE]*30:
            chunks.extend(detector.feed(frame))
        self.assertTrue(detector.valid)
        self.assertTrue(detector.done)
        self.assertEqual(chunks[:7], [SILENCE]*7)
        self.assertEqual(len(chunks), 49)

    def test_noise_clicks_do_not_count_as_utterance(self):
        detector = self.detector()
        for frame in [SPEECH,SILENCE]*15+[SPEECH]*3+[SILENCE]*30:
            detector.feed(frame)
        self.assertFalse(detector.valid)

    def test_bad_frame_rejected(self):
        with self.assertRaises(ValueError): self.detector().feed(b"bad")

    def test_real_vad_silence(self):
        try: detector = UtteranceDetector()
        except ImportError: self.skipTest("Optional WebRTC VAD not installed")
        for _ in range(40): detector.feed(SILENCE)
        self.assertFalse(detector.valid)

    def capture(self, frames, status=False, on_chunk=None):
        controller = VoiceController(); controller.unmute()
        closed = Mock()
        class Stream:
            def __init__(self, **kwargs): self.callback = kwargs["callback"]
            def __enter__(self):
                for pcm in frames: self.callback(pcm,320,None,status)
                return self
            def __exit__(self,*args): closed()
        audio = AudioCapture(controller,stream_factory=Stream,detector_factory=self.detector)
        return audio, closed

    def test_capture_streams_and_releases_device(self):
        audio, closed = self.capture([SILENCE]*8+[SPEECH]*12+[SILENCE]*30)
        chunks=[]
        result=audio.record_utterance(threading.Event(),chunks.append)
        self.assertEqual(result,b"".join(chunks)); closed.assert_called_once()

    def test_overflow_discards_and_closes(self):
        for frames,status in (([SPEECH],True),([SPEECH]*101,False)):
            audio,closed=self.capture(frames,status)
            with self.assertRaises(RuntimeError): audio.record_utterance(threading.Event())
            closed.assert_called_once()

    def test_muted_and_precancelled_never_open(self):
        controller=VoiceController(); factory=Mock()
        audio=AudioCapture(controller,stream_factory=factory)
        with self.assertRaises(PermissionError): audio.record_utterance(threading.Event())
        controller.unmute(); stop=threading.Event();stop.set()
        self.assertIsNone(audio.record_utterance(stop));factory.assert_not_called()

    def test_partial_callback_failure_closes(self):
        audio,closed=self.capture([SPEECH]*12+[SILENCE]*30)
        with self.assertRaises(ValueError):
            audio.record_utterance(threading.Event(),Mock(side_effect=ValueError))
        closed.assert_called_once()

    def test_cancel_mid_capture_discards_audio(self):
        audio,closed=self.capture([SPEECH]*12+[SILENCE]*30)
        stop=threading.Event()
        self.assertIsNone(audio.record_utterance(stop,lambda _:stop.set()))
        closed.assert_called_once()

    def test_time_limit_does_not_submit_truncated_command(self):
        audio,closed=self.capture([SPEECH]*40)
        with patch("voice.audio.time.monotonic",side_effect=[0]+[0]*15+[16]):
            with self.assertRaises(TimeoutError):audio.record_utterance(threading.Event())
        closed.assert_called_once()


class RecognitionTests(unittest.TestCase):
    def test_segment_results_are_not_lost(self):
        recognizer=Mock()
        recognizer.AcceptWaveform.side_effect=[True,False,True]
        recognizer.Result.side_effect=['{"text":"hello"}','{"text":"world"}']
        recognizer.PartialResult.return_value='{"partial":"wor"}'
        recognizer.FinalResult.return_value='{"text":"again"}'
        partial=[];stream=RecognitionStream(recognizer,on_partial=partial.append)
        for _ in range(3):stream.feed(SPEECH)
        self.assertEqual(stream.finish(),"hello world again")
        self.assertEqual(partial[0],"hello")

    def test_cancel_discards_final_and_skips_recognizer(self):
        recognizer=Mock();stop=threading.Event();stop.set()
        stream=RecognitionStream(recognizer,stop);stream.feed(SPEECH)
        self.assertEqual(stream.finish(),"");recognizer.AcceptWaveform.assert_not_called()

    def test_missing_model(self):
        with self.assertRaises(FileNotFoundError): SpeechRecognitionEngine("/nonexistent-ultron-model")


class SynthesisTests(unittest.TestCase):
    def process(self):
        process=Mock(returncode=0)
        process.poll.return_value=0
        process.communicate.return_value=(None,"")
        return process

    def test_untrusted_text_only_passed_via_stdin(self):
        text="'; Remove-Item anything; $(whoami) caf\u00e9"
        process=self.process()
        with patch("voice.speech.subprocess.Popen",return_value=process) as launch:
            SpeechSynthesisEngine().speak(text)
        args=launch.call_args.args[0]
        self.assertNotIn(text," ".join(args))
        self.assertEqual(process.communicate.call_args_list[0].kwargs["input"],text)
        self.assertIn("Hidden",args)
        self.assertNotIn("shell",launch.call_args.kwargs)

    def test_precancel_and_closed_do_not_launch(self):
        stop=threading.Event();stop.set();engine=SpeechSynthesisEngine()
        with patch("voice.speech.subprocess.Popen") as launch:
            engine.speak("hi",stop);engine.close();engine.speak("hi")
            launch.assert_not_called()

    def test_cancel_event_terminates_blocked_speech(self):
        process=self.process();process.poll.return_value=None
        stop=threading.Event()
        def communicate(**kwargs):
            if not stop.is_set():
                stop.set()
                raise subprocess.TimeoutExpired("speech",.1)
            process.poll.return_value=0
            return None,""
        process.communicate.side_effect=communicate
        with patch("voice.speech.subprocess.Popen",return_value=process):
            engine=SpeechSynthesisEngine();engine.speak("hello",stop)
        process.terminate.assert_called_once(); self.assertIsNone(engine._process)

    def test_failed_process_releases_lock(self):
        process=self.process();process.returncode=1
        with patch("voice.speech.subprocess.Popen",return_value=process):
            engine=SpeechSynthesisEngine()
            with self.assertRaises(RuntimeError):engine.speak("hello")
        self.assertFalse(engine._speaking.locked())

    def test_spawn_failure_releases_lock(self):
        engine=SpeechSynthesisEngine()
        with patch("voice.speech.subprocess.Popen",side_effect=OSError):
            with self.assertRaises(OSError):engine.speak("hello")
        self.assertFalse(engine._speaking.locked())

    def test_stop_kills_unresponsive_process(self):
        engine=SpeechSynthesisEngine();process=self.process();process.poll.return_value=None
        process.wait.side_effect=[subprocess.TimeoutExpired("speech",1),0]
        engine._process=process;engine.stop()
        process.terminate.assert_called_once();process.kill.assert_called_once()


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.path=Path(self.directory.name)/"memory.json"
        patcher=patch.object(memory,"MEMORY_FILE",self.path);patcher.start();self.addCleanup(patcher.stop)
        self.events=[]
        self.intelligence=Mock();self.intelligence.respond.return_value="hello back"
        self.recognizer=Mock();self.recognizer.listen.return_value="hello"
        self.speaker=Mock()

    def session(self):
        session=VoiceSession(self.intelligence,"unused",self.events.append,
            recognizer=self.recognizer,speaker=self.speaker,microphone=Mock())
        self.addCleanup(session.close);session.unmute();return session

    def run_turn(self, session):
        self.assertTrue(session.start_listening());session._worker.join(3)
        self.assertFalse(session.is_busy())

    def test_completed_turn_persists_and_speaks(self):
        session=self.session();self.run_turn(session)
        self.assertEqual(memory.load_memory(),session.history)
        self.assertEqual(len(session.history),2)
        self.speaker.speak.assert_called_once()
        self.assertIn("approval_adapter",self.intelligence.respond.call_args.kwargs)
        self.assertEqual(session.controller.get_state().value,"idle")

    def test_existing_memory_is_not_truncated(self):
        previous=[{"role":"user","parts":[{"text":str(i)}]} for i in range(20)]
        memory.save_memory(previous)
        session=self.session();self.run_turn(session)
        self.assertEqual(memory.load_memory()[:20],previous)
        self.assertEqual(len(memory.load_memory()),22)

    def test_cancel_during_response_never_saves_or_speaks(self):
        session=self.session()
        def respond(**kwargs): session.interrupt(); return "partial"
        self.intelligence.respond.side_effect=respond;self.run_turn(session)
        self.assertFalse(self.path.exists());self.speaker.speak.assert_not_called()

    def test_empty_recognition_never_calls_gemini(self):
        self.recognizer.listen.return_value="";self.run_turn(self.session())
        self.intelligence.respond.assert_not_called()

    def test_capture_error_recovers_to_idle(self):
        self.recognizer.listen.side_effect=RuntimeError("private transcript")
        session=self.session();self.run_turn(session)
        self.assertTrue(any(e["type"]=="voice.engine_error" for e in self.events))
        self.assertNotIn("private transcript",str(self.events))
        self.assertEqual(session.controller.get_state().value,"idle")

    def test_initial_corruption_is_preserved(self):
        self.path.write_bytes(b"broken")
        with self.assertRaises(memory.MemoryLoadError):self.session()
        self.assertEqual(self.path.read_bytes(),b"broken")

    def test_external_memory_change_is_not_overwritten(self):
        session=self.session()
        def respond(**kwargs): self.path.write_bytes(b"broken");return "answer"
        self.intelligence.respond.side_effect=respond;self.run_turn(session)
        self.assertEqual(self.path.read_bytes(),b"broken");self.speaker.speak.assert_not_called()

    def test_save_failure_keeps_history_and_no_success_event(self):
        session=self.session()
        with patch("voice.session.save_memory",side_effect=OSError):self.run_turn(session)
        self.assertEqual(session.history,[]);self.speaker.speak.assert_not_called()
        self.assertFalse(any(e["type"]=="voice.response_final" for e in self.events))

    def test_busy_mute_and_close(self):
        entered=threading.Event()
        def listen(microphone,stop,partial):entered.set();stop.wait(2);return "ignored"
        self.recognizer.listen.side_effect=listen;session=self.session()
        session.start_listening();self.assertTrue(entered.wait(1))
        self.assertFalse(session.start_listening());session.mute();session.close()
        self.assertFalse(session.is_busy());self.intelligence.respond.assert_not_called()
        with self.assertRaises(RuntimeError):session.start_listening()

    def test_cancel_during_playback_keeps_completed_memory(self):
        session=self.session();self.speaker.speak.side_effect=lambda *a,**k: session.interrupt()
        self.run_turn(session);self.assertEqual(len(memory.load_memory()),2)

    def test_tool_call_cannot_bypass_default_denial(self):
        implementation=Mock()
        definition=ToolDefinition("voice_tool","test",{"properties":{},"required":[]},"read_only",implementation)
        self.intelligence=UltronIntelligence(client=FakeClient([[function_chunk("voice_tool",{})],[text_chunk("denied")]]))
        with patch.dict(TOOL_REGISTRY,{"voice_tool":definition}):self.run_turn(self.session())
        implementation.assert_not_called()

    def test_explicit_adapter_approval_still_goes_through_dispatcher(self):
        implementation=Mock(return_value={"value":"approved result"})
        definition=ToolDefinition("voice_tool","test",{"properties":{},"required":[]},"read_only",implementation)
        self.intelligence=UltronIntelligence(client=FakeClient([[function_chunk("voice_tool",{})],[text_chunk("done")]]))
        session=self.session();session.approval_adapter=Mock()
        session.approval_adapter.resolve.side_effect=lambda request,manager,cancellation_token:manager.submit_decision(request.request_id,"approve")
        with patch.dict(TOOL_REGISTRY,{"voice_tool":definition}):self.run_turn(session)
        implementation.assert_called_once()
        self.assertIn("execution_context",implementation.call_args.kwargs)


class StreamCancellationTests(unittest.TestCase):
    def test_cancel_before_network(self):
        client=FakeClient([]);token=CancellationToken();token.cancel()
        self.assertIsNone(UltronIntelligence(client=client).respond("hi",[],cancellation_token=token))
        self.assertEqual(client.models.calls,[])

    def test_stream_is_closed_after_cancellation(self):
        closed=[];token=CancellationToken()
        def source():
            try:
                yield text_chunk("first")
                yield text_chunk("second")
            finally:closed.append(True)
        client=Mock();client.models.generate_content_stream.return_value=source()
        answer=UltronIntelligence(client=client).respond("hi",[],cancellation_token=token,stream_callback=lambda _:token.cancel())
        self.assertIsNone(answer);self.assertEqual(closed,[True])

    def test_retry_backoff_stops_on_cancel(self):
        token=CancellationToken();operation=Mock(side_effect=httpx.ConnectError("offline"))
        policy=NetworkRetryPolicy(sleep=lambda _:token.cancel())
        self.assertEqual(list(policy.stream(operation,NULL_AUDIT_LOGGER,"test",token)),[])
        operation.assert_called_once()

    def test_midstream_error_closes_source_without_retry(self):
        closed=[]
        def source():
            try:
                yield "first"
                raise httpx.ReadError("offline")
            finally:closed.append(True)
        operation=Mock(side_effect=source)
        with self.assertRaises(httpx.ReadError):list(NetworkRetryPolicy().stream(operation,NULL_AUDIT_LOGGER,"test"))
        operation.assert_called_once();self.assertEqual(closed,[True])


class VoiceStoreTests(unittest.TestCase):
    def test_nested_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"conversations.json"
            raw=json.dumps({"version":1,"conversations":[{"id":"a","title":"test","created_at":"now","updated_at":"now","messages":[{"role":"system","text":"bad"}]}]})
            path.write_text(raw)
            with self.assertRaises(ValueError):ConversationStore(path)
            self.assertEqual(path.read_text(),raw)

    def test_external_corruption_after_load_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"conversations.json";store=ConversationStore(path);store.create()
            path.write_bytes(b"corrupt")
            with self.assertRaises(ValueError):store.save()
            self.assertEqual(path.read_bytes(),b"corrupt")


if __name__ == "__main__":unittest.main()
