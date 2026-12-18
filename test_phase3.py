import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

import memory
from approval import ApprovalManager
from audit import AuditLogger, InMemoryAuditSink
from control import CancellationToken
from network import NetworkRetryPolicy
from tools.dispatcher import execute_tool
from tools.registry import TOOL_REGISTRY, ToolDefinition


class FakeClock:
    def __init__(self, value=100.0):
        self.value = value

    def __call__(self):
        return self.value


class DecisionAdapter:
    def __init__(self, outcome, before=None):
        self.outcome = outcome
        self.before = before

    def resolve(self, request, manager, cancellation_token=None):
        if self.before:
            self.before(request, cancellation_token)
        return manager.submit_decision(request.request_id, self.outcome)


class ApprovalStateTests(unittest.TestCase):
    def test_approval_is_bound_to_exact_request_and_single_use(self):
        manager = ApprovalManager(id_factory=iter(["one", "two"]).__next__)
        first = manager.create_request("get_system_info", {}, "read_only", 30)
        second = manager.create_request("get_system_metrics", {"metrics": ["cpu"]}, "read_only", 30)
        granted = manager.submit_decision(first.request_id, "approve")
        replay = manager.submit_decision(first.request_id, "approve")
        self.assertEqual(granted.decision.request_id, "one")
        self.assertNotEqual(first.arguments_digest, second.arguments_digest)
        self.assertEqual(replay.code, "replayed_decision")
        self.assertTrue(manager.submit_decision(second.request_id, "deny").accepted)

    def test_unknown_decision_fails(self):
        result = ApprovalManager().submit_decision("not-pending", "approve")
        self.assertFalse(result.accepted)
        self.assertEqual(result.code, "unknown_request")

    def test_expired_approval_fails_closed(self):
        clock = FakeClock()
        manager = ApprovalManager(clock=clock)
        request = manager.create_request("get_system_info", {}, "read_only", 1)
        clock.value += 2
        result = manager.submit_decision(request.request_id, "approve")
        self.assertFalse(result.accepted)
        self.assertEqual(result.code, "expired_request")
        self.assertEqual(manager.submit_decision(request.request_id, "approve").code, "replayed_decision")

    def test_cancelled_approval_never_executes(self):
        implementation = Mock()
        definition = ToolDefinition("cancelled", "test", {"properties": {}, "required": []}, "read_only", implementation)
        with patch.dict(TOOL_REGISTRY, {"cancelled": definition}):
            result = execute_tool("cancelled", {}, approval_adapter=DecisionAdapter("cancel"))
        self.assertEqual(result["error"]["code"], "operation_cancelled")
        implementation.assert_not_called()

    def test_approval_timeout_never_executes(self):
        clock = FakeClock()
        manager = ApprovalManager(clock=clock)
        implementation = Mock()
        definition = ToolDefinition("expired", "test", {"properties": {}, "required": []}, "read_only", implementation)
        adapter = DecisionAdapter("approve", before=lambda _request, _token: setattr(clock, "value", clock.value + 2))
        with patch.dict(TOOL_REGISTRY, {"expired": definition}):
            result = execute_tool("expired", {}, approval_adapter=adapter, approval_manager=manager, approval_timeout=1)
        self.assertEqual(result["error"]["code"], "approval_timeout")
        implementation.assert_not_called()


class ControlAndAuditTests(unittest.TestCase):
    def test_in_progress_cooperative_cancellation(self):
        token = CancellationToken()

        def operation(execution_context=None):
            token.cancel()
            execution_context.check()

        definition = ToolDefinition("cooperative", "test", {"properties": {}, "required": []}, "read_only", operation)
        with patch.dict(TOOL_REGISTRY, {"cooperative": definition}):
            result = execute_tool("cooperative", {}, approval_callback=lambda *_: True, cancellation_token=token)
        self.assertEqual(result["error"]["code"], "operation_cancelled")

    def test_execution_timeout_is_distinct(self):
        def slow(execution_context=None):
            time.sleep(0.01)
            return "done"

        definition = ToolDefinition("slow", "test", {"properties": {}, "required": []}, "read_only", slow)
        with patch.dict(TOOL_REGISTRY, {"slow": definition}):
            result = execute_tool("slow", {}, approval_callback=lambda *_: True, execution_timeout=0.001)
        self.assertEqual(result["error"]["code"], "execution_timeout")

    def test_audit_events_are_structured_and_redacted(self):
        sink = InMemoryAuditSink()
        audit = AuditLogger(sink=sink, enabled=True)
        schema = {"properties": {"token": {"type": "string"}}, "required": ["token"], "additionalProperties": False}
        definition = ToolDefinition("redacted", "test", schema, "read_only", lambda token, execution_context=None: "ok")
        secret = "never-log-this-secret"
        with patch.dict(TOOL_REGISTRY, {"redacted": definition}):
            result = execute_tool("redacted", {"token": secret}, approval_callback=lambda *_: True, audit_logger=audit)
        serialized = json.dumps(sink.events)
        self.assertTrue(result["success"])
        self.assertNotIn(secret, serialized)
        self.assertTrue(all("event" in event and "timestamp" in event for event in sink.events))
        self.assertTrue(all("arguments" not in event for event in sink.events))

    def test_audit_sink_failure_cannot_bypass_or_break_authorization(self):
        audit = AuditLogger(sink=Mock(side_effect=RuntimeError), enabled=True)
        result = execute_tool("get_system_info", {}, approval_callback=lambda *_: False, audit_logger=audit)
        self.assertEqual(result["error"]["code"], "permission_denied")


class NetworkRetryTests(unittest.TestCase):
    def test_transient_retries_are_bounded(self):
        operation = Mock(side_effect=httpx.ConnectError("offline"))
        sleep = Mock()
        sink = InMemoryAuditSink()
        audit = AuditLogger(sink=sink, enabled=True)
        policy = NetworkRetryPolicy(attempts=3, initial_delay=0.01, max_delay=0.02, jitter=0, sleep=sleep)
        with self.assertRaises(httpx.ConnectError):
            policy.run(operation, audit, "network-test")
        self.assertEqual(operation.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(len([event for event in sink.events if event["event"] == "network.request_retried"]), 2)

    def test_non_transient_error_is_not_retried(self):
        operation = Mock(side_effect=ValueError("bad request"))
        policy = NetworkRetryPolicy(attempts=5, sleep=Mock())
        with self.assertRaises(ValueError):
            policy.run(operation, AuditLogger(), "network-test")
        self.assertEqual(operation.call_count, 1)

    def test_stream_retries_only_before_output(self):
        attempts = {"count": 0}

        def operation():
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise httpx.ConnectError("offline")
            yield "ready"

        policy = NetworkRetryPolicy(attempts=3, jitter=0, sleep=Mock())
        self.assertEqual(list(policy.stream(operation, AuditLogger(), "stream-test")), ["ready"])
        self.assertEqual(attempts["count"], 2)

    def test_stream_is_not_replayed_after_output(self):
        operation = Mock()

        def interrupted():
            yield "partial"
            raise httpx.ConnectError("offline")

        operation.side_effect = interrupted
        policy = NetworkRetryPolicy(attempts=3, sleep=Mock())
        iterator = policy.stream(operation, AuditLogger(), "stream-test")
        self.assertEqual(next(iterator), "partial")
        with self.assertRaises(httpx.ConnectError):
            next(iterator)
        self.assertEqual(operation.call_count, 1)


class MemorySecurityTests(unittest.TestCase):
    def test_existing_memory_format_round_trips(self):
        history = [
            {"role": "user", "parts": [{"text": "hello"}]},
            {"role": "model", "parts": [{"text": "hi"}]},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            with patch.object(memory, "MEMORY_FILE", path):
                memory.save_memory(history)
                self.assertEqual(memory.load_memory(), history)

    def test_corrupted_memory_is_not_silently_overwritten(self):
        corrupt = b"{not valid json"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            path.write_bytes(corrupt)
            with patch.object(memory, "MEMORY_FILE", path):
                with self.assertRaises(memory.MemoryLoadError):
                    memory.load_memory()
            self.assertEqual(path.read_bytes(), corrupt)


if __name__ == "__main__":
    unittest.main()
