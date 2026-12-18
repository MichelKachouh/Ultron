import tempfile
import threading
import time
import unittest
from pathlib import Path

from approval import ApprovalManager
from ui.controller import ApprovalBridge
from ui.models import DictListModel
from ui.storage import ConversationStore


class ConversationStoreTests(unittest.TestCase):
    def test_conversations_keep_independent_context(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "conversations.json"
            store = ConversationStore(path)
            first = store.create("First")
            second = store.create("Second")
            first["messages"].append({"role": "user", "text": "alpha"})
            second["messages"].append({"role": "user", "text": "beta"})
            store.save()
            loaded = ConversationStore(path)
            self.assertEqual(loaded.get(first["id"])["messages"][0]["text"], "alpha")
            self.assertEqual(loaded.get(second["id"])["messages"][0]["text"], "beta")

    def test_invalid_store_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "conversations.json"
            original = b"not json"
            path.write_bytes(original)
            with self.assertRaises(Exception):
                ConversationStore(path)
            self.assertEqual(path.read_bytes(), original)


class UiModelTests(unittest.TestCase):
    def test_dict_model_updates_streaming_tail(self):
        model = DictListModel(["text", "role"])
        model.append({"text": "", "role": "model"})
        model.update_last(text="streamed")
        self.assertEqual(model.items[-1]["text"], "streamed")

    def test_ui_approval_bridge_submits_bound_decision(self):
        bridge = ApprovalBridge()
        manager = ApprovalManager(id_factory=lambda: "ui-request")
        request = manager.create_request("get_system_info", {}, "read_only", 5)
        result = []
        thread = threading.Thread(target=lambda: result.append(bridge.resolve(request, manager)))
        thread.start()
        for _ in range(100):
            with bridge._condition:
                if bridge._pending_id:
                    break
            time.sleep(0.005)
        bridge.decide("ui-request", "approve")
        thread.join(timeout=2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(result[0].decision.outcome, "approved")
        self.assertEqual(manager.submit_decision("ui-request", "approve").code, "replayed_decision")


if __name__ == "__main__":
    unittest.main()
