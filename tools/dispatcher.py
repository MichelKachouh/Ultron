"""Central validation, authorization, and execution boundary for tools."""

from tools.permissions import describe_permission, permission_is_supported
from tools.registry import get_registered_tool


def request_tool_approval(tool_name, arguments, permission="read_only"):
    print(f"\n[Tool requested: {tool_name}]")
    print(f"[Permission: {permission} - {describe_permission(permission)}]")
    print(f"[Arguments: {arguments}]")
    try:
        approval = input("Allow this tool once? (y/N): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return approval in {"y", "yes"}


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

    validated = {}
    type_checks = {
        "string": lambda item: isinstance(item, str),
        "boolean": lambda item: isinstance(item, bool),
        "integer": lambda item: isinstance(item, int) and not isinstance(item, bool),
        "number": lambda item: isinstance(item, (int, float)) and not isinstance(item, bool),
        "array": lambda item: isinstance(item, list),
        "object": lambda item: isinstance(item, dict),
    }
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


def _failure(tool_name, code, message, permission=None):
    result = {
        "success": False,
        "tool": tool_name if isinstance(tool_name, str) else None,
        "error": {"code": code, "message": message},
    }
    if permission:
        result["permission"] = permission
    return result


def execute_tool(tool_name, arguments=None, approval_callback=None):
    if not isinstance(tool_name, str) or not tool_name.strip():
        return _failure(tool_name, "invalid_tool_name", "Tool name must be a non-empty string")

    definition = get_registered_tool(tool_name)
    if definition is None:
        return _failure(tool_name, "unknown_tool", "Tool is not registered")
    if not permission_is_supported(definition.permission):
        return _failure(tool_name, "permission_not_supported", "This permission class is not implemented", definition.permission)

    validated, error = validate_arguments(arguments, definition.parameters)
    if error:
        return _failure(tool_name, "invalid_arguments", error, definition.permission)

    approval = approval_callback or request_tool_approval
    if not approval(tool_name, validated, definition.permission):
        return _failure(tool_name, "permission_denied", "User denied permission; the tool was not executed", definition.permission)

    try:
        data = definition.implementation(**validated)
    except Exception:
        return _failure(tool_name, "execution_failed", "Tool execution failed", definition.permission)
    return {"success": True, "tool": tool_name, "permission": definition.permission, "data": data}
