"""Explicit allowlist binding tool metadata to local implementations."""

from dataclasses import dataclass
from typing import Callable

from tools.schemas import SYSTEM_INFO_SCHEMA, SYSTEM_METRICS_SCHEMA
from tools.system_info import get_system_info, get_system_metrics


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    parameters: dict
    permission: str
    implementation: Callable


def _definition(schema, permission, implementation):
    return ToolDefinition(
        schema["name"], schema["description"], schema["parameters"],
        permission, implementation,
    )


TOOL_REGISTRY = {
    "get_system_info": _definition(SYSTEM_INFO_SCHEMA, "read_only", get_system_info),
    "get_system_metrics": _definition(SYSTEM_METRICS_SCHEMA, "read_only", get_system_metrics),
}


def get_registered_tool(tool_name):
    return TOOL_REGISTRY.get(tool_name)


def registered_tools():
    return tuple(TOOL_REGISTRY.values())
