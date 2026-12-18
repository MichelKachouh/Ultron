import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from google.genai import types

from intelligence import UltronIntelligence
from tools.dispatcher import execute_tool
from tools.gemini_tools import GEMINI_TOOL_CONFIG, make_function_response
from tools.registry import TOOL_REGISTRY, ToolDefinition


def approval(value):
    return lambda _name, _arguments, _permission: value


def text_chunk(text):
    part = types.Part(text=text)
    content = types.Content(role="model", parts=[part])
    return SimpleNamespace(candidates=[SimpleNamespace(content=content)], text=text)


def function_chunk(name, arguments):
    call = types.FunctionCall(name=name, args=arguments)
    part = types.Part(function_call=call)
    content = types.Content(role="model", parts=[part])
    return SimpleNamespace(candidates=[SimpleNamespace(content=content)], text=None)


class FakeModels:
    def __init__(self, streams):
        self.streams = list(streams)
        self.calls = []

    def generate_content_stream(self, **kwargs):
        self.calls.append(kwargs)
        return iter(self.streams.pop(0))


class FakeClient:
    def __init__(self, streams):
        self.models = FakeModels(streams)
        self.closed = False

    def close(self):
        self.closed = True


class DispatcherTests(unittest.TestCase):
    def test_valid_registered_tool_execution(self):
        result = execute_tool("get_system_info", {}, approval(True))
        self.assertTrue(result["success"])
        self.assertEqual(result["permission"], "read_only")
        self.assertIn("operating_system", result["data"])

    def test_unknown_tool_is_rejected_without_approval(self):
        callback = Mock(return_value=True)
        result = execute_tool("shutdown_computer", {}, callback)
        self.assertEqual(result["error"]["code"], "unknown_tool")
        callback.assert_not_called()

    def test_invalid_tool_name(self):
        result = execute_tool(123, {}, approval(True))
        self.assertEqual(result["error"]["code"], "invalid_tool_name")

    def test_invalid_argument_type(self):
        result = execute_tool("get_system_metrics", {"metrics": "cpu"}, approval(True))
        self.assertEqual(result["error"]["code"], "invalid_arguments")

    def test_unexpected_argument(self):
        result = execute_tool("get_system_info", {"command": "shutdown"}, approval(True))
        self.assertEqual(result["error"]["code"], "invalid_arguments")

    def test_missing_required_argument(self):
        result = execute_tool("get_system_metrics", {}, approval(True))
        self.assertEqual(result["error"]["code"], "invalid_arguments")
        self.assertIn("metrics", result["error"]["message"])

    def test_approval_callback_is_used(self):
        callback = Mock(return_value=True)
        result = execute_tool("get_system_metrics", {"metrics": ["uptime"]}, callback)
        self.assertTrue(result["success"])
        callback.assert_called_once_with("get_system_metrics", {"metrics": ["uptime"]}, "read_only")

    def test_denial_never_executes(self):
        implementation = Mock()
        definition = ToolDefinition("blocked", "test", {"properties": {}, "required": []}, "read_only", implementation)
        with patch.dict(TOOL_REGISTRY, {"blocked": definition}):
            result = execute_tool("blocked", {}, approval(False))
        self.assertEqual(result["error"]["code"], "permission_denied")
        implementation.assert_not_called()

    def test_tool_exception_is_structured(self):
        definition = ToolDefinition("broken", "test", {"properties": {}, "required": []}, "read_only", Mock(side_effect=RuntimeError))
        with patch.dict(TOOL_REGISTRY, {"broken": definition}):
            result = execute_tool("broken", {}, approval(True))
        self.assertEqual(result["error"]["code"], "execution_failed")


class GeminiIntegrationTests(unittest.TestCase):
    def test_function_response_construction(self):
        part = make_function_response("get_system_info", {"success": True})
        self.assertEqual(part.function_response.name, "get_system_info")
        self.assertTrue(part.function_response.response["success"])

    def test_automatic_execution_is_disabled(self):
        self.assertTrue(GEMINI_TOOL_CONFIG.automatic_function_calling.disable)

    def test_normal_response_behavior(self):
        client = FakeClient([[text_chunk("Hello")]])
        ultron = UltronIntelligence(client=client)
        self.assertEqual(ultron.respond("Hi", []), "Hello")
        self.assertEqual(len(client.models.calls), 1)

    def test_function_call_routes_through_dispatcher(self):
        client = FakeClient([[function_chunk("get_system_info", {})], [text_chunk("Windows details returned.")]])
        ultron = UltronIntelligence(client=client)
        result = {"success": True, "tool": "get_system_info", "data": {"operating_system": "Windows"}}
        with patch("intelligence.execute_tool", return_value=result) as dispatcher:
            answer = ultron.respond("What OS?", [], approval_callback=approval(True))
        self.assertEqual(answer, "Windows details returned.")
        dispatcher.assert_called_once()
        self.assertEqual(len(client.models.calls), 2)
        second_contents = client.models.calls[1]["contents"]
        self.assertEqual(second_contents[-2].role, "model")
        self.assertEqual(second_contents[-1].role, "user")
        self.assertEqual(second_contents[-1].parts[0].function_response.name, "get_system_info")
        self.assertNotIn("tools", client.models.calls[1]["config"])

    def test_unknown_call_is_returned_to_model_not_executed(self):
        client = FakeClient([[function_chunk("delete_everything", {})], [text_chunk("That tool is unavailable.")]])
        ultron = UltronIntelligence(client=client)
        answer = ultron.respond("Do it", [], approval_callback=approval(True))
        response = client.models.calls[1]["contents"][-1].parts[0].function_response.response
        self.assertEqual(answer, "That tool is unavailable.")
        self.assertEqual(response["error"]["code"], "unknown_tool")

    def test_multiple_function_calls_are_batched(self):
        client = FakeClient([[
            function_chunk("get_system_info", {}),
            function_chunk("get_system_metrics", {"metrics": ["uptime"]}),
        ], [text_chunk("Both results received.")]])
        ultron = UltronIntelligence(client=client)
        answer = ultron.respond("Identify and measure", [], approval_callback=approval(True))
        responses = client.models.calls[1]["contents"][-1].parts
        self.assertEqual(answer, "Both results received.")
        self.assertEqual(len(responses), 2)
        self.assertTrue(all(part.function_response.response["success"] for part in responses))

    def test_denial_result_is_returned_to_model(self):
        client = FakeClient([[function_chunk("get_system_info", {})], [text_chunk("Access was denied.")]])
        ultron = UltronIntelligence(client=client)
        answer = ultron.respond("What OS?", [], approval_callback=approval(False))
        response = client.models.calls[1]["contents"][-1].parts[0].function_response.response
        self.assertEqual(answer, "Access was denied.")
        self.assertEqual(response["error"]["code"], "permission_denied")


if __name__ == "__main__":
    unittest.main()
