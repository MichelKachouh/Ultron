"""Sole validation, authorization, and local execution boundary."""

import time
import uuid

from approval import ApprovalManager, CallbackApprovalAdapter, CLIApprovalAdapter
from audit import NULL_AUDIT_LOGGER
from config import APPROVAL_TIMEOUT_SECONDS, TOOL_TIMEOUT_SECONDS
from control import CancellationToken, ExecutionContext, OperationCancelled, OperationTimedOut
from tools.permissions import permission_is_supported
from tools.registry import get_registered_tool


def validate_arguments(arguments, schema):
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, dict):
        return None, "Arguments must be an object"
    properties = schema.get("properties", {})
    missing = [name for name in schema.get("required", []) if name not in arguments]
    if missing:
        return None, "Missing required argument(s): " + ", ".join(missing)
    unexpected = [name for name in arguments if name not in properties]
    if unexpected and schema.get("additionalProperties", True) is False:
        return None, "Unexpected argument(s): " + ", ".join(unexpected)
    type_checks = {
        "string": lambda item: isinstance(item, str),
        "boolean": lambda item: isinstance(item, bool),
        "integer": lambda item: isinstance(item, int) and not isinstance(item, bool),
        "number": lambda item: isinstance(item, (int, float)) and not isinstance(item, bool),
        "array": lambda item: isinstance(item, list),
        "object": lambda item: isinstance(item, dict),
    }
    validated = {}
    for name, value in arguments.items():
        rule = properties.get(name)
        if rule is None:
            validated[name] = value
            continue
        expected = rule.get("type")
        if expected in type_checks and not type_checks[expected](value):
            return None, f"Argument '{name}' must be of type {expected}"
        if expected == "array":
            if len(value) < rule.get("minItems", 0):
                return None, f"Argument '{name}' has too few items"
            if len(value) > rule.get("maxItems", float("inf")):
                return None, f"Argument '{name}' has too many items"
            if rule.get("uniqueItems") and len(value) != len(set(value)):
                return None, f"Argument '{name}' must contain unique items"
            item_rule = rule.get("items", {})
            for item in value:
                if item_rule.get("type") == "string" and not isinstance(item, str):
                    return None, f"Items in '{name}' must be of type string"
                if "enum" in item_rule and item not in item_rule["enum"]:
                    return None, f"Unsupported value in '{name}': {item!r}"
        elif "enum" in rule and value not in rule["enum"]:
            return None, f"Unsupported value for '{name}'"
        validated[name] = value
    return validated, None


def _failure(tool_name, code, message, permission=None, request_id=None):
    result = {"success": False, "tool": tool_name if isinstance(tool_name, str) else None, "error": {"code": code, "message": message}}
    if permission:
        result["permission"] = permission
    if request_id:
        result["request_id"] = request_id
    return result


def execute_tool(
    tool_name,
    arguments=None,
    approval_callback=None,
    approval_adapter=None,
    approval_manager=None,
    audit_logger=None,
    cancellation_token=None,
    approval_timeout=APPROVAL_TIMEOUT_SECONDS,
    execution_timeout=TOOL_TIMEOUT_SECONDS,
    correlation_id=None,
):
    audit = audit_logger or NULL_AUDIT_LOGGER
    correlation_id = correlation_id or str(uuid.uuid4())
    audit.emit("tool.requested", correlation_id=correlation_id, tool=tool_name if isinstance(tool_name, str) else None)
    if not isinstance(tool_name, str) or not tool_name.strip():
        audit.emit("tool.validation_rejected", correlation_id=correlation_id, error_code="invalid_tool_name")
        return _failure(tool_name, "invalid_tool_name", "Tool name must be a non-empty string")
    definition = get_registered_tool(tool_name)
    if definition is None:
        audit.emit("tool.validation_rejected", correlation_id=correlation_id, tool=tool_name, error_code="unknown_tool")
        return _failure(tool_name, "unknown_tool", "Tool is not registered")
    if not permission_is_supported(definition.permission):
        audit.emit("tool.validation_rejected", correlation_id=correlation_id, tool=tool_name, permission=definition.permission, error_code="permission_not_supported")
        return _failure(tool_name, "permission_not_supported", "This permission class is not implemented", definition.permission)
    validated, error = validate_arguments(arguments, definition.parameters)
    if error:
        audit.emit("tool.validation_rejected", correlation_id=correlation_id, tool=tool_name, permission=definition.permission, error_code="invalid_arguments")
        return _failure(tool_name, "invalid_arguments", error, definition.permission)
    audit.emit("tool.arguments_validated", correlation_id=correlation_id, tool=tool_name, permission=definition.permission)

    token = cancellation_token or CancellationToken()
    manager = approval_manager or ApprovalManager()
    request = manager.create_request(tool_name, validated, definition.permission, approval_timeout)
    audit.emit("approval.requested", correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, permission=definition.permission)
    adapter = approval_adapter
    if adapter is None:
        adapter = CallbackApprovalAdapter(approval_callback) if approval_callback else CLIApprovalAdapter()
    try:
        decision_result = adapter.resolve(request, manager, token)
    except Exception:
        decision_result = manager.submit_decision(request.request_id, "deny")
    if not decision_result.accepted or not decision_result.decision:
        code = decision_result.code
        event = "approval.expired" if code == "expired_request" else "approval.denied"
        audit.emit(event, correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, permission=definition.permission, error_code=code)
        public_code = "approval_timeout" if code == "expired_request" else "approval_invalid"
        message = "Approval expired; the tool was not executed" if code == "expired_request" else "Approval decision was invalid"
        return _failure(tool_name, public_code, message, definition.permission, request.request_id)

    outcome = decision_result.decision.outcome
    event = {"approved": "approval.granted", "denied": "approval.denied", "cancelled": "approval.cancelled", "expired": "approval.expired"}[outcome]
    audit.emit(event, correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, permission=definition.permission, outcome=outcome)
    if outcome != "approved":
        code = {"denied": "permission_denied", "cancelled": "operation_cancelled", "expired": "approval_timeout"}[outcome]
        message = {"denied": "User denied permission; the tool was not executed", "cancelled": "Approval was cancelled; the tool was not executed", "expired": "Approval expired; the tool was not executed"}[outcome]
        return _failure(tool_name, code, message, definition.permission, request.request_id)

    context = ExecutionContext(execution_timeout, token)
    started = time.perf_counter()
    try:
        context.check()
        audit.emit("tool.execution_started", correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, permission=definition.permission)
        data = definition.implementation(**validated, execution_context=context)
        context.check()
    except OperationCancelled:
        audit.emit("tool.execution_cancelled", correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, error_code="cancelled")
        return _failure(tool_name, "operation_cancelled", "Tool execution was cancelled", definition.permission, request.request_id)
    except OperationTimedOut:
        audit.emit("tool.execution_timed_out", correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, error_code="timeout")
        return _failure(tool_name, "execution_timeout", "Tool execution exceeded its deadline", definition.permission, request.request_id)
    except Exception:
        audit.emit("tool.execution_failed", correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, error_code="execution_failed")
        return _failure(tool_name, "execution_failed", "Tool execution failed", definition.permission, request.request_id)
    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    audit.emit("tool.execution_completed", correlation_id=correlation_id, request_id=request.request_id, tool=tool_name, permission=definition.permission, duration_ms=duration_ms, outcome="success")
    return {"success": True, "tool": tool_name, "permission": definition.permission, "request_id": request.request_id, "data": data}
