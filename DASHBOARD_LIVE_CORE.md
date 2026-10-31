# Live holographic core dashboard integration

## Result

The Qt Quick 3D live core is the default renderer in ULTRON's central dashboard.
It is loaded as a QML component inside `Main.qml`; the standalone preview window
is not embedded. V3.1 remains selectable from the renderer control in the main
toolbar. The selected renderer is persisted with `QSettings` and the loader
falls back to V3.1 if the 3D component cannot load.

No conversation, memory, Gemini, approval, dispatcher, or tool implementation
was replaced. Tool animation begins only after the existing dispatcher audit
event reports `tool.execution_started`; closing or denying an approval does not
pretend that a tool ran.

## State behavior

| Backend state | Integrated visual behavior |
|---|---|
| Muted | Gray, slow shell/inner/reactor motion, subdued energy flow |
| Idle | Dense gold circuitry, independent rotations and flowing energy |
| Listening | Gold, slow shell scan, rocking depth layer and nucleus breathing |
| Thinking | Blue, fast counter-rotation and accelerated energy pathways |
| Speaking | Crimson, independent motion plus real Windows TTS viseme activity |
| Tool | Gold, faster mechanical and reactor motion; TOOLS activity node lights |
| Approval | Gold, restrained waiting motion |

Reduced-motion still freezes geometry and energy. Microphone mute still defaults
to enabled. The gray muted renderer now moves as requested; muting does not arm
the microphone.

Windows `System.Speech` supplies real `VisemeReached` and silence events during
the existing output operation. Those events drive the speaking nucleus and are
cleared on cancellation, mute, completion, errors, or any non-speaking state.
They are synthesis activity, not a claim of measured speaker amplitude. User
text remains on process stdin and is never interpolated into PowerShell code.

## Dashboard verification

`ui/verify_dashboard_live.py` launches the actual `ui_main.py`, `Main.qml`, and
`DashboardController` with isolated temporary conversations, settings, and
memory. It does not call Gemini or execute/approve tools. It verified:

- Live 3D is present in the center panel and the eight activity nodes remain.
- Muted, idle, listening, thinking, speaking, and tool states reach the core.
- Startup muted motion advances; idle is gold, thinking blue, speaking crimson.
- Real Windows TTS produced activity events; interruption reset activity to 0.
- A real tool-execution audit event lights the existing TOOLS node.
- The core stays square and unclipped at 1180×720 and maximized 1920×1009.
- Every surrounding activity node remains inside the panel at both sizes.
- Switching to V3.1 unloads Live 3D; switching back restores it.
- Qt selected the NVIDIA GeForce MX570 A through native D3D11.
- No QML or shader compilation errors occurred.

Evidence:

- `artifacts/dashboard_live/dashboard_live.mp4` — 29-second wall-time native
  dashboard recording, 1500×900, 15 FPS, silent; SHA-256
  `7BD5544ABB43460D156A3BFA6960D5601ED80675B237B568E1A603B2384F9624`.
- `artifacts/dashboard_live/record.json` — state, motion, size, activity-node,
  fallback, real-TTS, adapter, and QML-log observations.
- State and resize screenshots are in `artifacts/dashboard_live/`.
- The MP4 was fully decoded after capture with FFmpeg; no decoder error occurred.

## Performance

Measurements use the actual dashboard at 1500×900 physical pixels, DPR 1.0,
Balanced quality, D3D11, and the MX570 A. They use a 3-second warmup and exclude
framebuffer recording. Process CPU follows psutil semantics: 100% is one logical
CPU, not the whole 12-thread laptop.

| Renderer/state | FPS | Process CPU | RSS | Frame p95 |
|---|---:|---:|---:|---:|
| Live 3D idle, warm cache | 60.05 | 33.0% | 246.7 MiB | 18.40 ms |
| Live 3D muted | 59.53 | 29.7% | 241.8 MiB | 23.09 ms |
| Live 3D thinking | 60.07 | 45.1% | 288.0 MiB | 30.16 ms |
| Live 3D speaking | 59.53 | 55.2% | 287.7 MiB | 30.44 ms |
| V3.1 idle | 60.21 | 31.0% | 261.7 MiB | 32.16 ms |

The instrumented speaking run reports 30 draw calls. The first cold idle sample
reached 72% CPU and 289.4 MiB while shader/assets initialized; a repeated
warm-cache 8-second run is reported above. These are short foreground runs, not
a battery, thermal-soak, or long-session benchmark.

## Tests

- Full automated suite: **113 passed, 0 failed**.
- Native geometry check: full 360-degree rotation, independent internal motion,
  energy-only animation, audio response, reduced-motion freeze, and slow muted
  movement all passed without QML/shader errors.
- Real Windows TTS activity test: 35 non-silence viseme events plus silence and
  final cleanup were observed from a spoken phrase.

## Run

```powershell
.\.venv\Scripts\python.exe ui_main.py
```

Use the `Live 3D / V3.1` toolbar control to change renderer. Graphics quality and
the existing Motion control continue to apply. Qt prefers the NVIDIA adapter on
Windows when no explicit adapter/backend override is present; explicit Qt
environment choices are respected.
