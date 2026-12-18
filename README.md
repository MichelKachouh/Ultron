# ULTRON

A private, auditable AI desktop assistant for Windows. Type or talk to a Gemini-backed assistant, and watch its work in a live 3D command interface. It can only run allowlisted local tools, and only after you explicitly approve the exact request.

![ULTRON dashboard](docs/screenshot.png)

## Why it is built this way

**Approval and audit are the headline feature.** The model can ask for a tool, but it never runs one directly.

- **Allowlist only.** Tools exist only if they are registered in `tools/registry.py`, each with a permission class (`read_only`, `sensitive_read`, `write`, `destructive`). Only `read_only` is implemented today.
- **Exact-request approval.** Each request is bound to a SHA-256 digest of its arguments. The approval is accepted only for that digest, once, and only before its expiry (`approval.py`). Changed arguments need a new approval.
- **Terminal outcomes.** Requests end as `approved`, `denied`, `cancelled` or `expired`. Timeouts default to deny.
- **Privacy-safe audit log.** Events are whitelisted fields only (tool, permission, outcome, error code, duration, attempt). Prompts, responses and argument values are never written (`audit.py`). Audit failures never change an authorization outcome.
- **Visible state.** The UI shows real execution context and says "unavailable" when a metric is unavailable. It does not invent reasoning.

## Architecture

```
ui/           PySide6 / Qt Quick app, controller, Live 3D + V3.1 core renderers
voice/        Optional push-to-talk pipeline: capture (sounddevice), VAD, Vosk STT, TTS
intelligence.py  Gemini client with timeouts and bounded retries
approval.py   Exact-request approval state machine
tools/        Allowlisted tool registry, permission policy, dispatcher, system info
audit.py      Privacy-safe security event logger
memory.py / ui/storage.py   Local conversation and memory persistence
```

## Setup (Windows, Python 3.13)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # then set GEMINI_API_KEY
python ui_main.py             # desktop app
```

Optional voice input:

```bash
pip install -r requirements-voice.txt
```

Set `ULTRON_VOSK_MODEL` to a local Vosk model folder. Models are not included in the repository.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | (required) | Gemini API key, read from `.env` |
| `ULTRON_APPROVAL_TIMEOUT` | `60` | Seconds before an unanswered approval expires |
| `ULTRON_TOOL_TIMEOUT` | `5` | Tool execution timeout |
| `ULTRON_GEMINI_TIMEOUT` | `30` | Gemini request timeout |
| `ULTRON_GEMINI_RETRY_ATTEMPTS` | `3` | Retry attempts (1 to 5) |
| `ULTRON_VOSK_MODEL` | (none) | Path to a local Vosk speech model |
| `ULTRON_INPUT_DEVICE` | (default) | Microphone device index |

## Tests

```bash
python -m pytest test_phase3.py test_tools.py test_voice.py test_voice_pipeline.py
```

The Qt/QML tests need PySide6 installed. The voice tests need `requirements-voice.txt`.

## Privacy notes

- Your API key stays in a local `.env` file, which is git-ignored. Only `.env.example` is tracked.
- Conversations, memory, audit logs and audio are stored locally and git-ignored. Nothing is uploaded except the prompts you send to Gemini.
- Speech models and recordings are not in the repository.

## License

MIT. See [LICENSE](LICENSE).
