# Phase 3 Plan: Security, Reliability, and Control

## Baseline architecture and guarantees

Phase 2 keeps Gemini outside the authorization boundary. Gemini may request only schemas derived from the explicit registry. The dispatcher validates tool names, permission classes, and arguments before asking for approval, and only approved `read_only` implementations execute. SDK automatic function execution is disabled and the second model request exposes no tools. Memory is validated JSON written through atomic replacement.

## Objectives and exclusions

Phase 3 will add a backend-facing approval state machine, privacy-safe audit events, cooperative cancellation/deadlines, bounded Gemini retry policy, explicit network timeouts, and stronger verification of memory/secret behavior. It will preserve the CLI, streaming, manual function calling, memory format, registry, schemas, and existing diagnostics.

It will not add a GUI, shell or Python execution, filesystem tools, browser/application control, autonomous work, privilege elevation, new sensitive permission classes, mandatory encryption, or model-controlled authorization.

## Threat model and trust boundaries

Untrusted inputs are user/model tool names and arguments, approval identifiers supplied by an external UI, memory-file contents, and remote Gemini responses/errors. Trusted code consists of the local registry, schemas, dispatcher, approval state machine, and configured adapters. The model cannot create approval decisions. A decision is valid only when it matches one live request identifier and that request's immutable tool, permission, arguments digest, and expiry. Terminal requests cannot be reused.

Denials, cancellation, expiry, malformed decisions, audit failures, and unsupported permission classes fail closed. Raw prompts, memory, API keys, unrestricted arguments, and exception text never enter audit fields.

## Proposed module responsibilities

- `approval.py`: immutable requests/decisions, unique IDs, pending/terminal state, exact binding, expiry, cancellation, replay prevention, and a CLI adapter.
- `audit.py`: stable event names, UTC timestamps, correlation IDs, allowlisted metadata, configurable sinks, and non-bypassing failure isolation.
- `control.py`: thread-safe cancellation token and monotonic execution deadline context. Cancellation is cooperative; no unsafe thread termination is claimed.
- `network.py`: bounded retry policy with exponential backoff and jitter for transient failures before a stream is returned.
- `tools/dispatcher.py`: remains the sole execution boundary and orchestrates validation, approval, audit, cancellation, and deadline checks.
- `intelligence.py`: applies network policy/timeouts to idempotent Gemini requests and emits safe network audit events.
- `config.py`: environment-configurable bounded timeout, retry, approval, and tool-deadline settings. Audit enablement remains an injected backend policy so enabling it also requires choosing an explicit sink.

## Approval lifecycle and cancellation

The dispatcher validates first, then asks an `ApprovalManager` to create an immutable request with a UUID, timestamps, expiry, and SHA-256 digest of canonical arguments. An adapter displays the request and submits `approve`, `deny`, or `cancel` separately by request ID. The manager atomically transitions a pending request once. Unknown, expired, duplicate, and replayed decisions are rejected. No response or adapter error becomes denial. The dispatcher consumes a single approved decision immediately before execution.

Future UIs can retain a request ID and submit a decision through the same manager; Phase 3 implements only the synchronous CLI adapter. A cancellation token can cancel pending approval and is passed into cooperative tool execution. Cancellation or deadline checks occur before execution, during multi-metric collection, and after return.

## Timeout and network strategy

Approval expiry uses monotonic time. Local tools execute in the caller thread to avoid leaving unkillable background threads. The execution context provides cooperative cancellation and a deadline; a blocking third-party call cannot be forcibly stopped safely, so a late return is classified as timeout without claiming preemption. Existing local calls are short and bounded.

Gemini client connect/read/request timeouts will use installed-SDK-supported HTTP options. A small configurable retry count applies only when an idempotent model-request operation fails before yielding a stream. Transient transport errors, rate limits, and selected server errors use exponential backoff plus bounded jitter. Streaming failures after output begins are not replayed, avoiding duplicate output and repeated tool requests. Tool authorization/execution is never retried.

## Audit schema and privacy

Each event contains `event`, an ISO-8601 UTC `timestamp`, and optional opaque `correlation_id`, `request_id`, `tool`, `permission`, `outcome`, `error_code`, and numeric `duration_ms`/`attempt`. Event names cover request, validation, approval, execution, timeout/cancellation, and network retry/failure states. The logger drops unknown fields and never accepts prompts, memory, secrets, exception strings, or raw argument values. Audit sinks are configurable and disabled by default; sink failures cannot grant authorization or crash execution.

## Memory and secrets

`.env` compatibility remains unchanged and API keys stay outside Git, output, audit data, and user-facing exception details. Existing memory schema validation, corrupted-file refusal, and atomic `os.replace` writes remain. Tests will prove compatibility and that corruption is not overwritten. Plaintext memory remains an acknowledged limitation. Windows DPAPI or Credential Manager is a future opt-in design requiring migration and recovery behavior, not a Phase 3 dependency.

## Backward compatibility

`execute_tool(name, arguments, approval_callback=...)`, `UltronIntelligence.respond`, CLI prompts, memory JSON, Gemini streaming, registry schemas, and current tools remain usable. Legacy boolean approval callbacks will be adapted into explicit manager decisions; a boolean is never accepted as a free-standing authorization token.

## Acceptance criteria

Automated tests must cover exact-request approval, deny, cancel, expiry, unknown/duplicate/replayed decisions, approval timeout, invalid tools/arguments, permission enforcement, audit redaction and sink failure, cooperative execution timeout/cancellation, bounded retries, streaming routing, memory compatibility/corruption/atomic preservation, and legacy CLI behavior. Manual checks include compilation, CLI startup/exit, dispatcher approve/deny, sensitive-file ignore rules, prohibited-path scan, and live Gemini text/tool checks when available. All tests must pass before one local commit; nothing will be pushed.
