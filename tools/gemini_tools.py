"""Gemini declarations derived from the validated local registry."""

from google.genai import types

from tools.registry import registered_tools


def _declaration(definition):
    return types.FunctionDeclaration(
        name=definition.name,
        description=definition.description,
        parameters_json_schema=definition.parameters,
    )


GEMINI_TOOLS = [types.Tool(function_declarations=[
    _declaration(definition) for definition in registered_tools()
])]

GEMINI_TOOL_CONFIG = types.GenerateContentConfig(
    tools=GEMINI_TOOLS,
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)


def make_function_response(name, result):
    return types.Part.from_function_response(name=name, response=result)
