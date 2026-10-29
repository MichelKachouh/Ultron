
import unittest

from voice.controller import VoiceController
from voice.states import VoiceState
from voice.session import VoiceCancellationToken


class TestVoiceController(unittest.TestCase):

    def setUp(self):
        self.events = []
        self.controller = VoiceController(
            event_callback=self.events.append
        )

    def test_initial_state(self):
        self.assertEqual(
            self.controller.get_state(),
            VoiceState.IDLE
        )

    def test_microphone_muted_by_default(self):
        self.assertTrue(
            self.controller.is_muted()
        )

    def test_unmute(self):
        self.controller.unmute()
        self.assertFalse(
            self.controller.is_muted()
        )

    def test_mute(self):
        self.controller.unmute()
        self.controller.mute()
        self.assertTrue(
            self.controller.is_muted()
        )

    def test_valid_transition(self):
        self.controller.set_state(
            VoiceState.LISTENING
        )
        self.controller.set_state(
            VoiceState.THINKING
        )
        self.controller.set_state(
            VoiceState.SPEAKING
        )

        self.assertEqual(
            self.controller.get_state(),
            VoiceState.SPEAKING
        )

    def test_invalid_transition(self):
        with self.assertRaises(ValueError):
            self.controller.set_state(
                VoiceState.SPEAKING
            )

    def test_invalid_state_type(self):
        with self.assertRaises(TypeError):
            self.controller.set_state("speaking")

    def test_same_state(self):
        self.controller.set_state(VoiceState.IDLE)

        self.assertEqual(
            self.controller.get_state(),
            VoiceState.IDLE
        )

    def test_event_emitted(self):
        self.controller.set_state(
            VoiceState.LISTENING
        )

        self.assertEqual(
            self.events[-1]["type"],
            "voice.state_changed"
        )

    def test_event_structure(self):
        self.controller.new_turn()
        event = self.controller.emit(
            "voice.test_event"
        )

        self.assertIn("timestamp", event)
        self.assertIn("session_id", event)
        self.assertIn("turn_id", event)
        self.assertIn("data", event)

    def test_reset(self):
        self.controller.set_state(
            VoiceState.LISTENING
        )
        self.controller.reset()

        self.assertEqual(
            self.controller.get_state(),
            VoiceState.IDLE
        )

    def test_error_recovery(self):
        self.controller.set_state(
            VoiceState.ERROR
        )
        self.controller.set_state(
            VoiceState.IDLE
        )

        self.assertEqual(
            self.controller.get_state(),
            VoiceState.IDLE
        )


class TestCancellation(unittest.TestCase):

    def test_token_initial_state(self):
        token = VoiceCancellationToken()
        self.assertFalse(token.cancelled)

    def test_token_cancel(self):
        token = VoiceCancellationToken()
        token.cancel()
        self.assertTrue(token.cancelled)

    def test_repeated_cancel(self):
        token = VoiceCancellationToken()
        token.cancel()
        token.cancel()
        self.assertTrue(token.cancelled)


if __name__ == "__main__":
    unittest.main()
