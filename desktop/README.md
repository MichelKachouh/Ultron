# ULTRON desktop (Electron)

Web front end for the existing Python controller. Gemini, voice, tool approval and
audit logging are unchanged; this app only replaces the Qt/QML window.

```
Electron main  --spawn-->  python -m ui.web_bridge   (hosts DashboardController headlessly)
   |  JSON lines on stdio: snapshots + audio level out, allowlisted commands in
Renderer (HTML/CSS/JS + three.js core), sandboxed, no Node access, strict CSP
```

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
npm test                                   # Markdown renderer (HTML escaping)
..\.venv\Scripts\python.exe -m unittest test_web_bridge   # bridge protocol and allowlist
$env:ULTRON_DEMO="thinking"; $env:ULTRON_CAPTURE="shot.png"; npm start   # no-backend state capture
```

`ULTRON_DEMO` accepts `idle|thinking|speaking|listening|approval|muted`. `ULTRON_CAPTURE`
saves a PNG after `ULTRON_CAPTURE_MS` (default 6000) and quits.

## Security notes

- Renderer: `contextIsolation`, `sandbox`, no `nodeIntegration`, CSP `default-src 'none'`.
- Commands are allowlisted in `preload.js` and again in `ui/web_bridge.py`; nothing can call
  arbitrary controller methods, tools or the filesystem.
- Model output is Markdown-escaped first; no links, images or raw HTML are rendered.
- Tool approval cannot be dismissed without an explicit Deny/Approve.

## Not ported yet

The floating orb / "Summon core" window and the 2D V3.1 fallback renderer.
