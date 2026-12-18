# Phase 2: Secure Local Tool Execution

## Architecture

ULTRON keeps Gemini reasoning separate from local authorization. Gemini may request only declarations generated from `tools.registry`; it cannot execute Python functions directly. `tools.dispatcher` is the single execution boundary.

Execution lifecycle:

1. Gemini returns a manual function call.
2. The dispatcher looks up the name in the explicit allowlist.
3. Arguments are validated against the registered JSON-compatible schema.
4. The CLI shows the tool, permission class, and arguments. Approval defaults to **no**.
5. Only an approved implementation is invoked.
6. A structured success, denial, validation, or failure result is returned to Gemini.
7. Gemini receives its original function-call content plus the matching function response. The final request exposes no tools, preventing loops.

## Modules

- `tools/system_info.py`: non-sensitive OS identification and lightweight CPU, RAM, system-disk, and uptime measurements.
- `tools/schemas.py`: names, descriptions, argument types, required fields, and constraints.
- `tools/registry.py`: immutable metadata and the explicit implementation allowlist.
- `tools/permissions.py`: future-facing `read_only`, `sensitive_read`, `write`, and `destructive` classes. Phase 2 implements only `read_only`.
- `tools/dispatcher.py`: validation, user authorization, execution, and structured errors.
- `tools/gemini_tools.py`: Gemini declarations derived from the registry; SDK automatic function execution is disabled.
- `intelligence.py`: streaming, manual function-call routing, and one bounded tool round.

## Supported tools

- `get_system_info()`: OS, release/version, architecture, and Python version.
- `get_system_metrics(metrics)`: selected `cpu`, `memory`, `disk`, and `uptime` measurements. It never returns usernames, personal paths, process commands, environment contents, serial numbers, temperatures, or GPU details.

These values are observations, not a system-health diagnosis.

## Adding a future tool

1. Implement a narrow function without dynamic imports, `eval`, `exec`, or shell execution.
2. Add a complete schema to `tools/schemas.py` with `additionalProperties: false`.
3. Add a `ToolDefinition` to the registry with the correct permission class.
4. Implement policy support before enabling any class beyond `read_only`.
5. Add approval, denial, validation, exception, and Gemini-routing tests.

## Testing

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe -m compileall -q . -x "[.]venv"
```

Tests mock Gemini streams, consume no quota, avoid interactive input, and perform no personal-data writes.

## Dependencies

Python 3, `google-genai`, `httpx`, `python-dotenv`, and `psutil`. Exact tested versions are in `requirements.txt`.

## Security and remaining limitations

The model is not an authorization authority. Unknown tools, malformed arguments, unsupported permissions, and denied calls cannot reach an implementation. Exceptions are not exposed with local details. Conversation memory remains unencrypted JSON, approvals are per-call and CLI-only, metrics are point-in-time readings, and network retry behavior remains intentionally minimal.

## Phase 3 prerequisites

Keep the dispatcher boundary and require explicit policy design for any sensitive or state-changing capability. Before UI integration, define an approval interface contract, structured audit events, cancellation/timeouts, and secure secret/memory storage. Do not add shell, filesystem mutation, background autonomy, or privilege elevation without a separate threat model.
