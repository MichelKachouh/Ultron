// Electron main process: owns the windows and the Python bridge. The renderer
// never gets Node access; it can only send allowlisted commands via preload.
const { app, BrowserWindow, ipcMain } = require('electron');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');

const ROOT = path.resolve(__dirname, '..');
const CAPTURE = process.env.ULTRON_CAPTURE || '';       // verification: save PNGs then quit
const DEMO = process.env.ULTRON_DEMO || '';            // verification: simulated core state
const RENDERER = process.env.ULTRON_RENDERER || '';    // verification: force the 2D orb ("2d")
const FLOAT_AT_START = process.env.ULTRON_FLOAT === '1';

function pythonPath() {
  const venv = path.join(ROOT, '.venv', 'Scripts', 'python.exe');
  return fs.existsSync(venv) ? venv : 'python';
}

let win = null;            // main command interface
let float = null;          // floating orb window (always on top, small)
let bridge = null;
let quitting = false;
let lastSnapshot = '';     // so a floating window opened later starts in the current state

const webPreferences = () => ({ preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false, sandbox: true });
const live = (w) => w && !w.isDestroyed();

function send(line) {
  if (live(win)) win.webContents.send('bridge:message', line);
  if (live(float)) float.webContents.send('bridge:message', line);
}

function startBridge() {
  bridge = spawn(pythonPath(), ['-m', 'ui.web_bridge'], { cwd: ROOT, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
  readline.createInterface({ input: bridge.stdout }).on('line', (line) => {
    if (line.startsWith('{"type": "snapshot"')) lastSnapshot = line;
    send(line);
  });
  bridge.stderr.on('data', () => {});                    // library logs; never shown to the UI
  bridge.on('exit', (code) => {
    bridge = null;
    if (!quitting) send(JSON.stringify({ type: 'offline', code }));
  });
}

function createWindow() {
  win = new BrowserWindow({
    width: 1500, height: 900, minWidth: 1180, minHeight: 720, show: false,
    backgroundColor: '#04070b', title: 'ULTRON // COMMAND INTERFACE', autoHideMenuBar: true,
    webPreferences: webPreferences(),
  });
  win.removeMenu();
  win.once('ready-to-show', () => win.show());
  // Never navigate away from the app or open arbitrary windows.
  win.webContents.on('will-navigate', (event) => event.preventDefault());
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  const query = { ...(DEMO ? { demo: DEMO } : {}), ...(RENDERER ? { renderer: RENDERER } : {}) };
  win.loadFile(path.join(__dirname, 'renderer', 'index.html'), { query: Object.keys(query).length ? query : undefined });
  win.on('closed', () => { win = null; });
  if (CAPTURE) {
    win.webContents.on('console-message', (_e, level, message, line, source) => console.log(`[renderer:${level}] ${message} (${path.basename(source)}:${line})`));
    const wait = Number(process.env.ULTRON_CAPTURE_MS || 6000);
    win.webContents.once('did-finish-load', () => setTimeout(async () => {
      fs.writeFileSync(CAPTURE, (await win.webContents.capturePage()).toPNG());
      if (live(float)) fs.writeFileSync(CAPTURE.replace(/\.png$/i, '-float.png'), (await float.webContents.capturePage()).toPNG());
      app.quit();
    }, wait));
  }
}

function openFloat() {
  if (live(float)) { float.show(); float.focus(); return; }
  float = new BrowserWindow({
    width: 220, height: 220, minWidth: 160, minHeight: 160, frame: false, transparent: true, hasShadow: false,
    alwaysOnTop: true, skipTaskbar: true, resizable: true, show: false, backgroundColor: '#00000000', title: 'ULTRON // CORE',
    webPreferences: webPreferences(), autoHideMenuBar: true,
  });
  float.setMenuBarVisibility(false);
  float.webContents.on('will-navigate', (event) => event.preventDefault());
  float.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  const query = { ...(DEMO ? { demo: DEMO } : {}), ...(RENDERER ? { renderer: RENDERER } : {}) };
  float.loadFile(path.join(__dirname, 'renderer', 'float.html'), { query: Object.keys(query).length ? query : undefined });
  float.webContents.once('did-finish-load', () => { if (lastSnapshot && !DEMO) float.webContents.send('bridge:message', lastSnapshot); });
  float.once('ready-to-show', () => float.showInactive());
  float.on('closed', () => { float = null; });
}

function closeFloat() { if (live(float)) float.close(); }
function showMain() { if (live(win)) { win.show(); win.focus(); } }

ipcMain.on('bridge:send', (_event, payload) => {
  // The bridge enforces the command allowlist and argument types; this only checks the envelope.
  if (bridge && bridge.stdin.writable && payload && typeof payload.cmd === 'string' && Array.isArray(payload.args || [])) {
    bridge.stdin.write(JSON.stringify({ cmd: payload.cmd, args: payload.args || [] }) + '\n');
  }
});
ipcMain.on('app:reload-bridge', () => { if (!bridge) startBridge(); });
ipcMain.on('app:window', (_event, action) => {
  if (action === 'toggleFloat') (live(float) ? closeFloat() : openFloat());
  else if (action === 'closeFloat') closeFloat();
  else if (action === 'showMain') showMain();
});

app.whenReady().then(() => {
  if (!DEMO) startBridge();
  createWindow();
  if (FLOAT_AT_START || (CAPTURE && process.env.ULTRON_CAPTURE_FLOAT === '1')) openFloat();
});
app.on('before-quit', () => { quitting = true; if (bridge) { bridge.stdin.end(); setTimeout(() => bridge && bridge.kill(), 2500).unref(); } });
app.on('window-all-closed', () => app.quit());
