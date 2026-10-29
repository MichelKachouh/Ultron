"""JSON-compatible schemas for every Gemini-visible tool."""

SYSTEM_INFO_SCHEMA = {
    "name": "get_system_info",
    "description": (
        "Identify the operating system, architecture, and Python version. "
        "This is identification only and does not diagnose system health."
    ),
    "parameters": {
        "type": "object", "properties": {}, "required": [],
        "additionalProperties": False,
    },
}

SYSTEM_METRICS_SCHEMA = {
    "name": "get_system_metrics",
    "description": (
        "Measure selected local CPU, memory, system-disk, or uptime values. "
        "Report only returned measurements and do not infer hardware health."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "metrics": {
                "type": "array",
                "description": "One or more measurement groups to retrieve.",
                "items": {"type": "string", "enum": ["cpu", "memory", "disk", "uptime"]},
                "minItems": 1, "maxItems": 4, "uniqueItems": True,
            }
        },
        "required": ["metrics"],
        "additionalProperties": False,
    },
}

TOOL_SCHEMAS = [SYSTEM_INFO_SCHEMA, SYSTEM_METRICS_SCHEMA]
