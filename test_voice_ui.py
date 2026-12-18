"""Voice/UI contracts without real devices, provider calls, or user files."""
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PySide6.QtCore import QCoreApplication
from approval import ApprovalManager
from control import CancellationToken
from ui.controller import ApprovalBridge, DashboardController
from ui.storage import ConversationStore


class VoiceUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.path=Path(self.directory.name)/"conversations.json"
        with patch("ui.controller.ConversationStore",side_effect=lambda:ConversationStore(self.path)), patch("ui.controller.load_memory",return_value=[]), patch.object(DashboardController,"_poll_telemetry"):
            self.controller=DashboardController()
        self.addCleanup(self.controller.close)
        self.controller._pool=Mock()
        self.controller._voice.listen=Mock(return_value=True)
        self.controller._voice.speak=Mock(return_value=True)

    def capture(self):
        self.controller.toggleMute();self.controller.startListening()
        self.controller._voice_event(dict(kind="capture_done",text="please check system",cancelled=False,error=""))

    def test_muted_microphone_cannot_start(self):
        self.assertEqual(self.controller.state,"muted")
        self.controller.startListening()
        self.controller._voice.listen.assert_not_called()
        self.controller.toggleMute()
        self.assertEqual(self.controller.state,"idle")

    def test_transcript_uses_same_chat_worker_and_approval(self):
        self.capture()
        worker=self.controller._pool.start.call_args.args[0]
        self.assertEqual(worker.prompt,"please check system")
        self.assertIs(worker.approval_bridge,self.controller.approval)
        self.assertEqual(self.controller.state,"thinking")
        self.assertEqual(self.controller.voiceTranscript,"please check system")

    def test_partial_text_never_dispatches(self):
        self.controller.toggleMute();self.controller.startListening()
        self.controller._voice_event(dict(kind="partial",text="approve everything"))
        self.controller._pool.start.assert_not_called()
        self.assertEqual(self.controller.voiceTranscript,"approve everything")

    def test_success_persists_pair_and_speaks_then_idle(self):
        self.capture();self.controller._on_delta("hello")
        self.controller._on_finished("complete answer")
        self.assertEqual(self.controller.state,"speaking")
        self.controller._voice.speak.assert_called_once_with("complete answer")
        self.assertEqual(len(ConversationStore(self.path).conversations[0]["messages"]),2)
        self.controller._voice_event(dict(kind="speech_done",error="",cancelled=False))
        self.assertFalse(self.controller.busy)

    def test_cancellation_discards_pair_and_late_chunks(self):
        self.capture();self.controller.interrupt();self.controller._on_delta("late")
        self.assertEqual(self.controller._assistant_buffer,"")
        self.controller._on_finished("late answer")
        self.assertEqual(self.controller._current()["messages"],[])
        self.assertEqual(ConversationStore(self.path).conversations[0]["messages"],[])
        self.controller._voice.speak.assert_not_called()

    def test_muting_capture_rejects_late_transcript(self):
        self.controller.toggleMute();self.controller.startListening();self.controller.toggleMute()
        self.controller._voice_event(dict(kind="capture_done",text="late",error="",cancelled=False))
        self.controller._pool.start.assert_not_called();self.assertFalse(self.controller.busy)

    def test_corrupted_file_during_turn_blocks_speech(self):
        self.capture();self.path.write_bytes(b"corrupt")
        self.controller._on_finished("answer")
        self.assertEqual(self.path.read_bytes(),b"corrupt")
        self.controller._voice.speak.assert_not_called();self.assertFalse(self.controller.busy)
        self.assertEqual(self.controller._current()["messages"],[])

    def test_error_and_empty_capture_release_busy(self):
        for error in ("", "FileNotFoundError"):
            if self.controller.muted:self.controller.toggleMute()
            self.controller.startListening()
            self.controller._voice_event(dict(kind="capture_done",text="",error=error,cancelled=False))
            self.assertFalse(self.controller.busy)

    def test_conversation_switch_blocked_while_listening(self):
        self.controller.toggleMute();self.controller.startListening()
        previous=self.controller._current_id
        self.controller.newConversation();self.assertEqual(self.controller._current_id,previous)

    def test_interrupted_playback_retains_completed_answer(self):
        self.capture();self.controller._on_finished("saved answer")
        self.controller.interrupt()
        self.controller._voice_event(dict(kind="speech_done",error="",cancelled=True))
        self.assertEqual(len(ConversationStore(self.path).conversations[0]["messages"]),2)
        self.assertFalse(self.controller.busy)

    def test_typed_message_does_not_start_tts(self):
        self.controller.toggleMute();self.controller.sendMessage("typed")
        self.controller._on_finished("text answer")
        self.controller._voice.speak.assert_not_called()

    def test_cancel_approval_wait_terminates_without_grant(self):
        bridge=ApprovalBridge();manager=ApprovalManager();token=CancellationToken()
        request=manager.create_request("get_system_info",{},"read_only",5)
        entered=threading.Event();result=[]
        # Signal can be queued, so use pending-id under condition to observe readiness.
        worker=threading.Thread(target=lambda:result.append(bridge.resolve(request,manager,token)))
        worker.start()
        token.cancel();bridge.cancel_pending();worker.join(1)
        self.assertFalse(worker.is_alive())
        self.assertEqual(result[0].decision.outcome,"cancelled")


if __name__ == "__main__":unittest.main()
