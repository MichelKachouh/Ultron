# ULTRON desktop (Electron)

Web front end for the existing Python controller. Gemini, voice, tool approval and
audit logging are unchanged; this app only replaces the Qt/QML window.

```
Electron main  --spawn-->  python -m ui.web_bridge   (hosts DashboardController headlessly)
   |  JSON lines on stdio: snapshots + audio level out, allowlisted commands in
Renderer (HTML/CSS/JS + three.js core), sandboxed, no Node access, strict CSP
```

## Orb

The core reacts to the controller state: `idle`, `listening`, `thinking`, `speaking`, `error`
(plus `muted`, `approval` and `tool`, which keep their own colours). Motion is shared by three renderers
through `renderer/orb-model.mjs`:

- **3D core** (three.js on WebGL) in the main window.
- **2D fallback** (`renderer/orb2d.js`) when WebGL is unavailable, or with `?renderer=2d`.
- **Floating orb** (`FLOAT ORB` button): a small frameless, always-on-top window at Low quality.
  Drag it by the orb, double-click to open the main window, `X` to hide it.

Performance: frame rate is capped (24 / 30 / 60 fps for Low / Balanced / High), the device pixel ratio is
capped (1 / 1.5 / 2), the loop stops while the window is hidden, and with reduced motion (in-app MOTION
toggle or the OS setting) rotation stops and the loop ends once colour and pulse settle.

## Run

```powershell
cd desktop
npm install        # first time only
npm start          # or run ..\ultron.cmd
```

Requires the repo's `.venv` (falls back to `python` on PATH).

If `npm install` leaves `node_modules/electron/dist` nearly empty (extraction stopped),
re-extract the cached zip from `%LOCALAPPDATA%\electron\Cache` into `node_modules/electron/dist`
and write `electron.exe` into `node_modules/electron/path.txt`.

## Verify

```powershell
npm test                                   # Markdown renderer (HTML escaping) and orb motion model
..\.venv\Scripts\python.exe -m unittest test_web_bridge   # bridge protocol and allowlist
$env:ULTRON_DEMO="thinking"; $env:ULTRON_CAPTURE="shot.png"; npm start   # no-backend state capture
```

`ULTRON_DEMO` accepts `idle|thinking|speaking|listening|approval|muted|error|tool`. `ULTRON_CAPTURE`
saves a PNG after `ULTRON_CAPTURE_MS` (default 6000) and quits. `ULTRON_RENDERER=2d` forces the 2D orb,
`ULTRON_FLOAT=1` opens the floating orb at start (its capture is written next to the main one as `-float.png`).

## Security notes

- Renderer: `contextIsolation`, `sandbox`, no `nodeIntegration`, CSP `default-src 'none'`.
- Commands are allowlisted in `preload.js` and again in `ui/web_bridge.py`; nothing can call
  arbitrary controller methods, tools or the filesystem.
- Model output is Markdown-escaped first; no links, images or raw HTML are rendered.
- Tool approval cannot be dismissed without an explicit Deny/Approve.

## Not ported yet

The Qt-only renderers (V3.1, V4 surfaces, Quick3D) stay in the Qt app; the desktop UI uses the 3D core
and the 2D fallback above.
