import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PySide6.QtCore import QCoreApplication

import ui.web_bridge as web_bridge
from ui.controller import DashboardController
from ui.storage import ConversationStore


class WebBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def make(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        with patch("ui.controller.ConversationStore", side_effect=lambda: ConversationStore(Path(directory.name) / "chats.json")), \
             patch("ui.controller.load_memory", return_value=[]):
            controller = DashboardController()
        controller._pool = Mock()
        self.addCleanup(controller.close)
        out = io.StringIO()
        return controller, web_bridge.Bridge(controller, out), out

    def test_snapshot_is_json_and_has_ui_state(self):
        controller, bridge, out = self.make()
        bridge.send_snapshot()
        data = json.loads(out.getvalue().splitlines()[-1])
        self.assertEqual(data["type"], "snapshot")
        self.assertEqual(set(data["activities"]), {"files", "folders", "domains", "applications", "tools", "databases", "memory", "gemini"})
        self.assertTrue(data["telemetry"])
        self.assertIn(data["state"], {"idle", "muted"})

    def test_allowlisted_command_runs_and_unknown_is_rejected(self):
        controller, bridge, out = self.make()
        before = controller.reducedMotion
        bridge.dispatch(json.dumps({"cmd": "toggleReducedMotion", "args": []}))
        self.assertNotEqual(before, controller.reducedMotion)
        bridge.dispatch(json.dumps({"cmd": "close", "args": []}))
        bridge.dispatch(json.dumps({"cmd": "__class__", "args": []}))
        bridge.dispatch("not json")
        bridge.dispatch(json.dumps({"cmd": "sendMessage", "args": []}))
        errors = [json.loads(line) for line in out.getvalue().splitlines() if '"error"' in line]
        self.assertEqual(len(errors), 4)

    def test_new_conversation_updates_snapshot(self):
        controller, bridge, out = self.make()
        bridge.dispatch(json.dumps({"cmd": "newConversation", "args": []}))
        bridge.send_snapshot()
        data = json.loads(out.getvalue().splitlines()[-1])
        self.assertGreaterEqual(len(data["conversations"]), 1)

    def test_coerce_rejects_wrong_argument_types(self):
        with self.assertRaises(ValueError):
            web_bridge.coerce("sendMessage", [5])
        with self.assertRaises(ValueError):
            web_bridge.coerce("sendMessage", [["hi"]])
        with self.assertRaises(ValueError):
            web_bridge.coerce("deleteMemory", [True])
        with self.assertRaises(ValueError):
            web_bridge.coerce("editMemory", ["3", "text"])
        self.assertEqual(web_bridge.coerce("deleteMemory", [3]), [3])

    def test_orb_command_is_not_exposed_to_the_front_end(self):
        self.assertNotIn("summonFloatingOrb", web_bridge.COMMANDS)

    def test_allowlist_matches_preload(self):
        preload = (Path(__file__).parent / "desktop" / "preload.js").read_text(encoding="utf-8")
        block = re.search(r"new Set\(\[(.*?)\]\)", preload, re.S).group(1)
        preload_commands = set(re.findall(r"'([A-Za-z]+)'", block))
        self.assertEqual(preload_commands, set(web_bridge.COMMANDS))

    def test_controller_failure_is_reported_not_raised(self):
        controller, bridge, out = self.make()
        with patch.object(controller, "clearMemory", side_effect=RuntimeError("boom")):
            bridge.dispatch(json.dumps({"cmd": "clearMemory", "args": []}))
        self.assertEqual(json.loads(out.getvalue().splitlines()[-1]), {"type": "error", "message": "Rejected command"})


if __name__ == "__main__":
    unittest.main()
