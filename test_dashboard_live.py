"""Dashboard rendering contracts and optional TTS activity lifecycle."""
import io
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PySide6.QtCore import QCoreApplication
from ui.controller import DashboardController
from ui.storage import ConversationStore
from voice.speech import SpeechSynthesisEngine, TTS_ACTIVITY_SCRIPT


class DashboardCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        settings = Mock(); settings.value.return_value = "Live 3D"
        with patch("ui.controller.QSettings",return_value=settings), patch("ui.controller.ConversationStore",side_effect=lambda:ConversationStore(Path(self.directory.name)/"chats.json")), patch("ui.controller.load_memory",return_value=[]), patch.object(DashboardController,"_poll_telemetry"):
            self.controller = DashboardController()
        self.addCleanup(self.controller.close)
        self.controller._voice.interrupt = Mock()

    def test_renderer_selection_validated_and_persisted(self):
        c=self.controller
        self.assertEqual(c.graphicsRenderer,"Live 3D")
        c.setGraphicsRenderer("V3.1")
        self.assertEqual(c.graphicsRenderer,"V3.1")
        c._settings.setValue.assert_called_once_with("graphics/renderer","V3.1")
        c.setGraphicsRenderer("../../untrusted.qml")
        self.assertEqual(c.graphicsRenderer,"V3.1")

    def test_speech_activity_gated_and_cleared_on_interrupt(self):
        c=self.controller
        c._voice_event(dict(kind="speech_activity",level=1))
        self.assertEqual(c.speechActivity,0)
        c.toggleMute(); c._set_busy(True,"speaking","test")
        c._voice_event(dict(kind="speech_activity",level=.75))
        self.assertEqual(c.speechActivity,.75)
        self.assertTrue(c.speechActivityAvailable)
        c._voice_event(dict(kind="speech_activity",level=float("nan")))
        self.assertEqual(c.speechActivity,.75)
        c.interrupt()
        c._voice_event(dict(kind="speech_activity",level=1))
        self.assertEqual(c.speechActivity,0)
        self.assertFalse(c.speechActivityAvailable)

    def test_mute_and_completion_clear_meter(self):
        c=self.controller
        c.toggleMute(); c._set_busy(True,"speaking","test")
        c._voice_event(dict(kind="speech_activity",level=2))
        self.assertEqual(c.speechActivity,1)
        c.toggleMute()
        self.assertEqual(c.speechActivity,0)
        c._voice_event(dict(kind="speech_done",cancelled=False,error=""))
        self.assertFalse(c.speechActivityAvailable)
        self.assertFalse(c.busy)

    def test_only_execution_audit_enters_tool_state(self):
        c=self.controller; c._set_busy(True,"approval","test")
        c._approval_cleared()
        self.assertEqual(c.state,"thinking")
        c._audit_event(dict(event="tool.requested"))
        self.assertEqual(c.state,"thinking")
        c._audit_event(dict(event="tool.execution_started"))
        self.assertEqual(c.state,"tool")
        self.assertTrue(c.activities["tools"])
        c._audit_event(dict(event="tool.execution_completed"))
        self.assertEqual(c.state,"thinking")


class SpeechActivityTests(unittest.TestCase):
    def test_activity_stream_ignores_malformed_and_clears(self):
        process=Mock(returncode=0)
        process.stdout=io.StringIO("0\n8\ninvalid\n999\n-4\n3\n0\n")
        process.stdin=Mock(closed=False)
        process.poll.return_value=0
        events=[]; engine=SpeechSynthesisEngine()
        text="'; $(whoami) is literal speech"
        with patch("voice.speech.subprocess.Popen",return_value=process) as launch:
            engine.speak(text,on_activity=events.append)
        self.assertEqual(events,[0,1,1,0,0])
        self.assertEqual(launch.call_args.args[0][-1],TTS_ACTIVITY_SCRIPT)
        self.assertNotIn(text," ".join(launch.call_args.args[0]))
        process.stdin.write.assert_called_once_with(text)
        self.assertTrue(process.stdout.closed)
        self.assertFalse(engine._speaking.locked())
        self.assertIsNone(engine._process)

    def test_broken_observer_cannot_break_speech(self):
        process=Mock(returncode=0)
        process.stdout=io.StringIO("4\n0\n");process.stdin=Mock(closed=False);process.poll.return_value=0
        with patch("voice.speech.subprocess.Popen",return_value=process):
            SpeechSynthesisEngine().speak("hi",on_activity=Mock(side_effect=ValueError))

    def test_precancel_does_not_spawn_activity_process(self):
        stop=threading.Event();stop.set()
        with patch("voice.speech.subprocess.Popen") as launch:
            SpeechSynthesisEngine().speak("hi",stop,on_activity=Mock())
            launch.assert_not_called()


if __name__=="__main__":unittest.main()
