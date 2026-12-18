# Phase 3: Security, Reliability, and Control

## Implementation summary

Phase 3 preserves Phase 2's explicit tool registry, schema validation, `read_only` policy, manual Gemini function calling, streaming, CLI, and JSON memory while adding a UI-ready approval state machine, privacy-safe audit events, cooperative cancellation/deadlines, and bounded Gemini retries.

## Architecture

- `approval.py` creates immutable approval requests with UUIDs, canonical argument digests, creation/expiry timestamps, and one terminal decision. Unknown, expired, duplicate, and replayed decisions fail closed. `CLIApprovalAdapter` preserves the terminal prompt; `CallbackApprovalAdapter` preserves test and backend compatibility.
- `audit.py` emits allowlisted structured fields through an optional sink. Logging is disabled by default, contains no prompts, memory, secrets, raw arguments, or exception text, and sink failures cannot affect authorization.
- `control.py` supplies a thread-safe cancellation token and monotonic execution deadline.
- `network.py` retries transient Gemini stream failures only before the first chunk. Exponential backoff and jitter are bounded; streams are never replayed after output begins.
- `tools/dispatcher.py` remains the sole local execution boundary and coordinates validation, approval, audit, cancellation, execution, and structured outcomes.
- `intelligence.py` applies configured Gemini timeouts/retries while retaining streaming and the single tool round.

## Approval and security lifecycle

1. The dispatcher rejects unknown tools, unsupported permissions, and invalid arguments.
2. An `ApprovalManager` creates a request bound to the validated tool, permission, arguments digest, and expiry.
3. An adapter separately submits approve, deny, or cancel by request ID.
4. The manager atomically transitions the request once. Terminal decisions cannot be reused.
5. Only a live `approved` decision reaches execution; all other states fail closed.
6. A cooperative cancellation/deadline context is checked before, during, and after supported tool work.

Gemini has no access to approval APIs and cannot approve its own requests. Only `read_only` remains implemented.

## Audit events

Stable events cover tool request/validation, approval request/grant/deny/cancel/expiry, execution start/completion/failure/cancellation/timeout, and network retry/failure. Records contain an ISO-8601 UTC timestamp plus allowlisted opaque IDs and classifications. To enable logging, inject `AuditLogger(sink=..., enabled=True)`; no persistent audit file is created automatically.

## Cancellation and timeout semantics

Pending requests can be cancelled through the manager/adapter, and cancelled requests cannot later execute. Local execution stays in the caller thread. Cancellation and deadlines are cooperative because Python cannot safely terminate an arbitrary running thread. A blocking library call may return after its deadline and is then classified as timed out; ULTRON does not claim it was forcibly stopped and leaves no uncontrolled worker thread.

The CLI's blocking `input()` cannot be interrupted portably by the approval timer. Expiry is checked atomically when a response arrives. A future GUI can submit decisions asynchronously and call the same manager APIs.

## Network configuration

Environment variables are bounded even if misconfigured:

- `ULTRON_GEMINI_TIMEOUT` (default 30 seconds, range 1-120)
- `ULTRON_GEMINI_RETRY_ATTEMPTS` (default 3, range 1-5)
- `ULTRON_GEMINI_RETRY_INITIAL_DELAY` (default 0.25 seconds)
- `ULTRON_GEMINI_RETRY_MAX_DELAY` (default 2 seconds)
- `ULTRON_GEMINI_RETRY_JITTER` (default 0.1 seconds)
- `ULTRON_APPROVAL_TIMEOUT` (default 60 seconds, range 1-600)
- `ULTRON_TOOL_TIMEOUT` (default 5 seconds, range 0.1-60)

Transient transport failures, HTTP 408/429, and selected 5xx failures are retryable. Non-transient errors and interrupted streams after output are not retried. Local tool authorization and execution are never retried.

## Memory and secrets

Existing `.env` loading and JSON memory remain compatible. API keys are never placed in source, output, audit events, or committed files. Memory is schema-validated before use; corruption raises `MemoryLoadError` and the CLI exits without overwriting the file. Writes still use a same-directory temporary file, flush/fsync, and atomic `os.replace`.

Memory remains plaintext. Optional Windows DPAPI or Credential Manager support is deferred until an opt-in migration, backup, recovery, and cross-machine strategy is designed.

## Verification

Commands used:

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe -m compileall -q . -x "[.]venv"
"exit" | .\.venv\Scripts\python.exe main.py
git diff --check
```

Actual results before commit:

- 31 automated tests passed; 0 failed; 0 skipped.
- Compilation and whitespace checks passed.
- CLI startup/exit, approval, and denial smoke tests passed.
- Existing memory loaded 28 entries; corruption-preservation tests passed.
- Sensitive-file ignore checks passed.
- Prohibited execution-path scan found no shell, subprocess, `eval`, or `exec` route.
- Live Gemini normal streaming passed in 1.22 seconds.
- Live Gemini approved tool calling passed in 2.80 seconds and returned `Windows`.

## Compatibility and residual risks

Phase 1/2 memory, CLI, streaming, tools, schemas, and legacy approval callbacks remain compatible. Plaintext memory, process-local approval state, blocking CLI input, cooperative rather than preemptive local cancellation, point-in-time metrics, and dependency on remote Gemini availability remain known limitations. No GUI, persistent audit store, sensitive tool class, or state-changing capability was added.
