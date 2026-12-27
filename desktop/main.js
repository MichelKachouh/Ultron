// Electron main process: owns the window and the Python bridge. The renderer
// never gets Node access; it can only send allowlisted commands via preload.
const { app, BrowserWindow, ipcMain, shell } = require('electron');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');

const ROOT = path.resolve(__dirname, '..');
const CAPTURE = process.env.ULTRON_CAPTURE || '';       // verification: save a PNG then quit
const DEMO = process.env.ULTRON_DEMO || '';            // verification: simulated core state

function pythonPath() {
  const venv = path.join(ROOT, '.venv', 'Scripts', 'python.exe');
  return fs.existsSync(venv) ? venv : 'python';
}

let win = null;
let bridge = null;
let quitting = false;

function startBridge() {
  bridge = spawn(pythonPath(), ['-m', 'ui.web_bridge'], { cwd: ROOT, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
  readline.createInterface({ input: bridge.stdout }).on('line', (line) => {
    if (win && !win.isDestroyed()) win.webContents.send('bridge:message', line);
  });
  bridge.stderr.on('data', () => {});                    // library logs; never shown to the UI
  bridge.on('exit', (code) => {
    bridge = null;
    if (!quitting && win && !win.isDestroyed()) win.webContents.send('bridge:message', JSON.stringify({ type: 'offline', code }));
  });
}

function createWindow() {
  win = new BrowserWindow({
    width: 1500, height: 900, minWidth: 1180, minHeight: 720, show: false,
    backgroundColor: '#04070b', title: 'ULTRON // COMMAND INTERFACE', autoHideMenuBar: true,
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false, sandbox: true },
  });
  win.removeMenu();
  win.once('ready-to-show', () => win.show());
  // Never navigate away from the app or open arbitrary windows.
  win.webContents.on('will-navigate', (event) => event.preventDefault());
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  const query = DEMO ? { demo: DEMO } : undefined;
  win.loadFile(path.join(__dirname, 'renderer', 'index.html'), { query });
  if (CAPTURE) {
    win.webContents.on('console-message', (_e, level, message, line, source) => console.log(`[renderer:${level}] ${message} (${path.basename(source)}:${line})`));
    const wait = Number(process.env.ULTRON_CAPTURE_MS || 6000);
    win.webContents.once('did-finish-load', () => setTimeout(async () => {
      const image = await win.webContents.capturePage();
      fs.writeFileSync(CAPTURE, image.toPNG());
      app.quit();
    }, wait));
  }
}

ipcMain.on('bridge:send', (_event, payload) => {
  if (bridge && bridge.stdin.writable && payload && typeof payload.cmd === 'string' && Array.isArray(payload.args || [])) {
    bridge.stdin.write(JSON.stringify({ cmd: payload.cmd, args: payload.args || [] }) + '\n');
  }
});
ipcMain.on('app:reload-bridge', () => { if (!bridge) startBridge(); });

app.whenReady().then(() => { if (!DEMO) startBridge(); createWindow(); });
app.on('before-quit', () => { quitting = true; if (bridge) { bridge.stdin.end(); setTimeout(() => bridge && bridge.kill(), 2500).unref(); } });
app.on('window-all-closed', () => app.quit());
