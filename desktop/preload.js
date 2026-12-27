const { contextBridge, ipcRenderer } = require('electron');

// The renderer may only send these commands; the bridge enforces the same list.
const COMMANDS = new Set(['sendMessage', 'interrupt', 'toggleMute', 'startListening', 'toggleReducedMotion',
  'setGraphicsQuality', 'decideApproval', 'newConversation', 'selectConversation', 'renameConversation',
  'deleteConversation', 'clearChats', 'editMemory', 'deleteMemory', 'clearMemory', 'clearVisibleLogs', 'refreshMemory']);

const WINDOW_ACTIONS = new Set(['toggleFloat', 'showMain', 'closeFloat']);

contextBridge.exposeInMainWorld('ultron', {
  send(cmd, ...args) { if (COMMANDS.has(cmd)) ipcRenderer.send('bridge:send', { cmd, args }); },
  onMessage(callback) { ipcRenderer.on('bridge:message', (_event, line) => { try { callback(JSON.parse(line)); } catch { /* ignore malformed */ } }); },
  restartBridge() { ipcRenderer.send('app:reload-bridge'); },
  // Window actions only: the floating orb toggle and show/hide. Main process checks the same list.
  window(action) { if (WINDOW_ACTIONS.has(action)) ipcRenderer.send('app:window', action); },
});
