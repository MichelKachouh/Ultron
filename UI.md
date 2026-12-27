# ULTRON Desktop Command Interface

## Launch

Preferred: the Electron front end, see `desktop/README.md` (`ultron.cmd` or `cd desktop && npm start`).
The Qt/QML interface below remains available.

```powershell
.\.venv\Scripts\python.exe ui_main.py
```

The existing CLI remains available through `main.py`.

## Architecture

- `ui/application.py` owns the single Qt application and QML engine.
- `ui/controller.py` is the shared dashboard/floating-orb controller. Gemini runs through `QThreadPool`; UI models are updated through queued Qt signals.
- `ui/storage.py` provides atomic, versioned, per-conversation storage in ignored `conversations.json`. Legacy `memory.json` remains compatible and separate.
- `ui/models.py` exposes small dictionary list models to QML.
- `ui/qml/` contains the responsive command-center layout and reusable components.
- The existing dispatcher remains the sole tool execution boundary. `ApprovalBridge` displays a Phase 3 request and submits approve/deny/cancel by the exact request ID; QML cannot execute tools.

## Implemented interface

- Three-column command center with live CPU, frequency, RAM, disk, disk I/O, network I/O, and uptime. Unsupported GPU telemetry explicitly shows `Unavailable`.
- Detailed 2.5D holographic core rendered from more than 200 circuit segments, 12 segmented rings, radial paths, nodes, halos, parallax-like latitude layers, and state colors.
- V2 layered renderer with independently rotating circuit shells, luminous nucleus, curved filaments, particles, Low/Balanced/High quality, and measured performance; see `VISUAL_V2.md`.
- Verified activity nodes for Gemini network and registered tools; idle categories stay inactive.
- Searchable, isolated conversations with create, select, rename backend support, and confirmation-gated deletion/clear APIs.
- Legacy memory inspector and atomic edit/delete/clear backend APIs. Destructive QML actions require confirmation.
- Live privacy-safe event console with category/search filters, paused auto-scroll, and view-only clearing.
- Markdown conversation rendering, streamed deltas, safe errors, interrupt requests, and separate microphone mute state.
- Tool approval dialog showing tool, permission, safe operation summary, redacted target, and approve-once/deny actions.
- Reduced-motion option and floating orb sharing the same controller. Materialization is 350 ms and idle dismissal is 8 seconds; it stays visible while busy or awaiting approval.

## Voice status

No production speech-recognition, synthesis, or wake-word service exists in the repository. The microphone state and service contracts are present, but controls explicitly say capture/voice is unavailable. No placeholder audio is presented as working functionality.

## Security and privacy

The UI has no shell, arbitrary Python, unrestricted filesystem, browser, application-control, or privilege path. Gemini cannot authorize tools. Logs consume the Phase 3 allowlisted audit records and never display prompts, API keys, raw tool arguments, memory contents, or exception text. Conversation storage and legacy memory are plaintext local JSON and remain known risks.

## Verification results

- 35 automated tests passed, including all Phase 2/3 regressions and new UI storage/model/approval tests.
- Python compilation and QML root loading passed with zero load warnings.
- Existing CLI startup/exit passed.
- Native Windows window launched and was visually inspected at 1500x900 and maximized laptop resolution.
- Screenshot verification confirmed the three-column layout, genuine telemetry, detailed center core, activity nodes, live log, and conversation panel.
- The current UI Gemini smoke attempt reached the worker and failed safely because Gemini was unavailable; no live UI response is claimed.

## Known limitations

- The requested reference image was not present in the supplied attachment directory, so fidelity was based on the written visual specification.
- GPU metrics require a future optional vendor-neutral provider; no value is invented.
- Cancellation is cooperative and bounded by the Phase 3 network timeout.
- The application-local `Ctrl+Shift+U` shortcut summons the orb while ULTRON is active; a system-wide hotkey and wake word require a separately authorized background service.
- Memory and conversation files are plaintext.
