"""Authorization policy independent from Gemini and tool execution."""

PERMISSION_LEVELS = frozenset({"read_only", "sensitive_read", "write", "destructive"})
IMPLEMENTED_PERMISSIONS = frozenset({"read_only"})


def permission_is_supported(permission):
    return permission in IMPLEMENTED_PERMISSIONS


def describe_permission(permission):
    descriptions = {
        "read_only": "reads a limited set of non-sensitive system values",
        "sensitive_read": "may read sensitive local information",
        "write": "may change local state",
        "destructive": "may remove or irreversibly change local state",
    }
    return descriptions.get(permission, "has an unknown permission classification")
