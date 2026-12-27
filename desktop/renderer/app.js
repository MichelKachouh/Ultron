import { createOrb } from './orb.js';
import { renderMarkdown, escapeHtml } from './markdown.js';

const $ = (id) => document.getElementById(id);
const api = window.ultron;
const demo = new URLSearchParams(location.search).get('demo');
const CATEGORIES = [['gemini', 'GEMINI', 'Remote model channel'], ['domains', 'DOMAINS', 'Authorized network targets'], ['tools', 'TOOLS', 'Registered execution'],
  ['applications', 'APPLICATIONS', 'No app control'], ['memory', 'MEMORY', 'Validated local context'], ['databases', 'DATABASES', 'No active connection'],
  ['files', 'FILES', 'Authorized file events'], ['folders', 'FOLDERS', 'Authorized path events']];
const ICON = {
  edit: '<svg viewBox="0 0 16 16"><path d="M3 13v-2.5L10.5 3 13 5.5 5.5 13z"/></svg>',
  close: '<svg viewBox="0 0 16 16"><path d="M4 4l8 8M12 4l-8 8"/></svg>',
};

let snap = { state: 'muted', muted: true, busy: false, reducedMotion: false, status: 'CONNECTING', title: 'New conversation', voiceTranscript: '', pendingApproval: {},
  quality: 'Balanced', activities: {}, messages: [], logs: [], telemetry: [], conversations: [], memories: [] };
const seen = {};
let logPaused = false, activeConversation = null;

const changed = (key, value) => { const s = JSON.stringify(value); if (seen[key] === s) return false; seen[key] = s; return true; };
const send = (cmd, ...args) => api.send(cmd, ...args);

/* ---------- core ---------- */
const reduceQuery = matchMedia('(prefers-reduced-motion: reduce)');   // OS setting; the in-app MOTION toggle also counts
const core = createOrb($('core'), { quality: snap.quality, forceFallback: new URLSearchParams(location.search).get('renderer') === '2d' });
core.start();
const reducedMotion = () => snap.reducedMotion || reduceQuery.matches;
reduceQuery.addEventListener('change', () => core.set({ reducedMotion: reducedMotion() }));

/* ---------- dialogs ---------- */
function confirmDialog(title) {
  return new Promise((resolve) => {
    $('confirmTitle').textContent = title; const dialog = $('confirm');
    const done = (value) => { dialog.close(); $('confirmYes').onclick = $('confirmNo').onclick = null; resolve(value); };
    $('confirmYes').onclick = () => done(true); $('confirmNo').onclick = () => done(false); dialog.oncancel = () => resolve(false); dialog.showModal();
  });
}
function promptDialog(title, value) {
  return new Promise((resolve) => {
    $('promptTitle').textContent = title; $('promptField').value = value; const dialog = $('prompt');
    const done = (result) => { dialog.close(); $('promptYes').onclick = $('promptNo').onclick = null; resolve(result); };
    $('promptYes').onclick = () => done($('promptField').value); $('promptNo').onclick = () => done(null); dialog.oncancel = () => resolve(null); dialog.showModal(); $('promptField').focus();
  });
}

/* ---------- renderers ---------- */
function renderHeader() {
  document.body.dataset.state = snap.state;
  const label = snap.state.toUpperCase();
  $('stateText').textContent = label; $('readState').textContent = label; $('readStatus').textContent = snap.status;
  $('motion').textContent = snap.reducedMotion ? 'MOTION: REDUCED' : 'MOTION: ACTIVE';
  $('motion').classList.toggle('muted-tone', snap.reducedMotion);
  if (document.activeElement !== $('quality')) $('quality').value = snap.quality;
  core.set({ state: snap.state, quality: snap.quality, reducedMotion: reducedMotion() });
}

function renderTelemetry() {
  if (!changed('telemetry', snap.telemetry)) return;
  $('gauges').innerHTML = snap.telemetry.map((m) => {
    const available = m.value !== 'Unavailable', gauge = m.label !== 'UPTIME';
    const lit = available ? Math.round(Math.max(0, Math.min(100, m.percent)) * 32 / 100) : 0;
    const bar = Array.from({ length: 32 }, (_, i) => `<i class="${i < lit ? (i > 27 ? 'hot' : 'on') : ''}"></i>`).join('');
    return `<li class="gauge${available ? '' : ' off'}${gauge ? '' : ' plain'}"><b>${escapeHtml(m.label)}</b><span>${escapeHtml(m.value)}</span><div class="bar">${bar}</div></li>`;
  }).join('');
  [...$('gauges').children].forEach((li, i) => li.style.setProperty('--c', snap.telemetry[i].accent));   // CSSOM: allowed under the strict CSP
}

function renderChats() {
  const term = $('search').value.trim().toLowerCase();
  const rows = snap.conversations.filter((c) => !term || c.title.toLowerCase().includes(term));
  if (!changed('chats', [rows, term, snap.title])) return;
  $('chats').innerHTML = rows.map((c) => `<li class="chat-row${c.title === snap.title && c.conversationId === activeConversation ? ' active' : ''}" data-id="${escapeHtml(c.conversationId)}">
    <button class="open" type="button"><strong>${escapeHtml(c.title)}</strong><small>${escapeHtml(c.timestamp)}  //  ${escapeHtml(c.preview)}</small></button>
    <button class="icon" type="button" data-act="rename" title="Rename" aria-label="Rename conversation">${ICON.edit}</button>
    <button class="icon del" type="button" data-act="delete" title="Delete" aria-label="Delete conversation">${ICON.close}</button></li>`).join('');
}

function renderMessages() {
  if (!changed('messages', snap.messages)) return;
  const box = $('messages'), pinned = box.scrollHeight - box.scrollTop - box.clientHeight < 60;
  box.innerHTML = snap.messages.length ? snap.messages.map((m) => {
    const mine = m.role === 'user', err = m.kind === 'error', who = mine ? 'YOU' : err ? 'SYSTEM FAULT' : 'ULTRON';
    return `<div class="msg${mine ? ' me' : ''}${err ? ' err' : ''}"><header><b>${who}</b><time>${escapeHtml(m.timestamp)}</time></header><div class="body">${renderMarkdown(m.text)}</div></div>`;
  }).join('') : '<div class="empty"><b>AWAITING DIRECTIVE</b><span>Type below or press LISTEN to speak</span></div>';
  if (pinned) box.scrollTop = box.scrollHeight;
}

function renderLog() {
  if (logPaused) return;
  const category = $('logCategory').value, term = $('logFilter').value.toLowerCase();
  const rows = snap.logs.filter((l) => (category === 'All' || l.category === category) && (!term || l.message.toLowerCase().includes(term)));
  if (!changed('log', [rows, category, term])) return;
  const box = $('log'), pinned = box.scrollHeight - box.scrollTop - box.clientHeight < 40;
  box.innerHTML = rows.map((l) => `<div class="${escapeHtml(l.severity)}"><time>${escapeHtml(l.timestamp)}</time><b>${escapeHtml(l.category.toUpperCase())}</b><span>${escapeHtml(l.message)}</span></div>`).join('');
  if (pinned) box.scrollTop = box.scrollHeight;
}

function renderChat() {
  $('title').textContent = snap.title; $('status').textContent = snap.status; $('status').classList.toggle('busy', snap.busy);
  $('busyDot').classList.toggle('busy', snap.busy); $('chatMeta').textContent = snap.busy ? 'PROCESSING' : 'STANDBY';
  const composer = $('composer'); composer.disabled = snap.busy;
  composer.placeholder = snap.state === 'listening' ? (snap.voiceTranscript || 'LISTENING...') : snap.busy ? 'ULTRON IS PROCESSING...' : 'Enter directive';
  $('send').disabled = snap.busy || !composer.value.trim();
  $('interrupt').disabled = !snap.busy; $('interrupt').classList.toggle('strong', snap.busy);
  $('interrupt').textContent = snap.busy ? 'STOP  //  INTERRUPT OPERATION' : 'INTERRUPT STANDBY';
  $('mic').textContent = snap.muted ? 'MICROPHONE MUTED' : 'MICROPHONE ARMED'; $('mic').classList.toggle('muted-tone', snap.muted);
  $('listen').disabled = snap.muted || snap.busy;
}

function renderApproval() {
  const request = snap.pendingApproval || {}, dialog = $('approval');
  if (request.requestId) {
    if (changed('approval', request)) {
      $('approvalFields').innerHTML = [['TOOL', request.tool || ''], ['RISK', (request.permission || 'UNKNOWN').toUpperCase()], ['OPERATION', request.summary || ''], ['TARGET', request.target || 'REDACTED']]
        .map(([k, v]) => `<dt>${k}</dt><dd>${escapeHtml(String(v))}</dd>`).join('');
      $('approvalId').textContent = `Request ${request.requestId}`;
    }
    if (!dialog.open) dialog.showModal();
  } else if (dialog.open) { dialog.close(); seen.approval = null; }
}

function renderMemory() {
  if (!changed('memory', snap.memories)) return;
  $('memoryList').innerHTML = snap.memories.map((m) => `<li data-index="${Number(m.index)}"><div><small>${escapeHtml(String(m.role).toUpperCase())}  #${Number(m.index)}</small><p>${escapeHtml(m.text)}</p></div>
    <button class="btn" type="button" data-act="edit">EDIT</button><button class="btn danger" type="button" data-act="delete">DELETE</button></li>`).join('') || '<li><div><p>No memory entries.</p></div></li>';
}

function layoutNodes() {
  const holder = $('nodes'), W = holder.clientWidth, H = holder.clientHeight;
  holder.querySelectorAll('.node').forEach((node, i) => {
    const angle = ((i * 45 - 90) * Math.PI) / 180, w = node.offsetWidth, h = node.offsetHeight;
    const rx = Math.min(W * .43, (W - w) / 2 - 8), ry = Math.min(H * .42, (H - h) / 2 - 8);
    node.style.left = `${W / 2 + Math.cos(angle) * rx}px`; node.style.top = `${H / 2 + Math.sin(angle) * ry}px`;
  });
}
function renderNodes() {
  const holder = $('nodes');
  if (!holder.children.length) {
    holder.innerHTML = CATEGORIES.map(([key, label, detail]) => `<div class="node" data-key="${key}" title="${detail}">${label}</div>`).join('');
    layoutNodes();
  }
  holder.querySelectorAll('.node').forEach((node) => node.classList.toggle('active', Boolean(snap.activities[node.dataset.key])));
}

function render() {
  renderHeader(); renderTelemetry(); renderChats(); renderMessages(); renderLog(); renderChat(); renderApproval(); renderMemory(); renderNodes();
}

/* ---------- events ---------- */
$('motion').onclick = () => send('toggleReducedMotion');
$('float').onclick = () => api.window('toggleFloat');
$('quality').onchange = (e) => send('setGraphicsQuality', e.target.value);
$('send').onclick = submit;
$('composer').addEventListener('input', () => { $('send').disabled = snap.busy || !$('composer').value.trim(); });
$('composer').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(); } });
function submit() { const text = $('composer').value.trim(); if (!text || snap.busy) return; send('sendMessage', text); $('composer').value = ''; $('send').disabled = true; }
$('interrupt').onclick = () => send('interrupt');
$('mic').onclick = () => send('toggleMute');
$('listen').onclick = () => send('startListening');
$('newChat').onclick = () => send('newConversation');
$('search').oninput = renderChats;
$('openMemory').onclick = () => { send('refreshMemory'); $('memory').showModal(); };
$('memoryClose').onclick = () => $('memory').close();
$('clearChats').onclick = async () => { if (await confirmDialog('Clear all conversations?')) send('clearChats'); };
$('clearMemory').onclick = async () => { if (await confirmDialog('Clear legacy memory?')) send('clearMemory'); };
$('logCategory').onchange = renderLog; $('logFilter').oninput = renderLog;
$('logPause').onclick = () => { logPaused = !logPaused; $('logPause').textContent = logPaused ? 'RESUME' : 'PAUSE'; $('logPause').classList.toggle('cyan', logPaused); renderLog(); };
$('logClear').onclick = () => send('clearVisibleLogs');
$('deny').onclick = () => send('decideApproval', snap.pendingApproval.requestId, 'deny');
$('approve').onclick = () => send('decideApproval', snap.pendingApproval.requestId, 'approve');
$('approval').addEventListener('cancel', (e) => e.preventDefault());   // must be answered explicitly
$('reconnect').onclick = () => { api.restartBridge(); $('offline').hidden = true; };

$('chats').addEventListener('click', async (e) => {
  const row = e.target.closest('.chat-row'); if (!row) return;
  const id = row.dataset.id, act = e.target.closest('[data-act]')?.dataset.act, item = snap.conversations.find((c) => c.conversationId === id);
  if (act === 'rename') { const title = await promptDialog('Rename conversation', item?.title || ''); if (title !== null && title.trim()) send('renameConversation', id, title.trim()); }
  else if (act === 'delete') { if (await confirmDialog('Delete this conversation?')) send('deleteConversation', id); }
  else { activeConversation = id; send('selectConversation', id); }
});
$('memoryList').addEventListener('click', async (e) => {
  const act = e.target.closest('[data-act]')?.dataset.act, li = e.target.closest('li'); if (!act || !li?.dataset.index) return;
  const index = Number(li.dataset.index), item = snap.memories.find((m) => Number(m.index) === index);
  if (act === 'edit') { const text = await promptDialog('Edit memory entry', item?.text || ''); if (text !== null) send('editMemory', index, text); }
  else if (await confirmDialog('Delete this memory entry?')) send('deleteMemory', index);
});

new ResizeObserver(layoutNodes).observe($('nodes'));
setInterval(() => { $('clock').textContent = new Date().toLocaleTimeString('en-GB'); }, 1000); $('clock').textContent = new Date().toLocaleTimeString('en-GB');

/* ---------- backend ---------- */
api.onMessage((message) => {
  if (message.type === 'snapshot') {
    const { type, ...rest } = message; snap = rest;
    if (!activeConversation) activeConversation = (snap.conversations.find((c) => c.title === snap.title) || {}).conversationId || null;
    $('offline').hidden = true; render();
  } else if (message.type === 'audio') core.setSpeech(message.level, message.available);
  else if (message.type === 'offline') { $('offline').hidden = false; core.set({ state: 'error' }); }
});

/* ---------- demo mode (verification only: no backend) ---------- */
if (demo) {
  const states = { idle: 'SYSTEM READY', thinking: 'CONTROLLED STATE VERIFICATION', speaking: 'REAL WINDOWS TTS VERIFICATION', listening: 'MICROPHONE ARMED', approval: 'APPROVAL REQUIRED', muted: 'SYSTEM READY', error: 'REQUEST FAILED' };
  const now = '17:42:08';
  snap = { ...snap, state: demo, muted: demo === 'muted', busy: ['thinking', 'speaking'].includes(demo), status: states[demo] || 'SYSTEM READY', title: 'Network diagnostics', quality: 'Balanced',
    activities: { gemini: demo === 'thinking', tools: demo === 'tool', memory: true },
    telemetry: [
      { label: 'CPU', value: '24%  /  1.70 GHz', percent: 24, accent: '#ffb52e', samples: [] }, { label: 'GPU', value: 'Unavailable', percent: 0, accent: '#626a73', samples: [] },
      { label: 'RAM', value: '72%  /  11.3/15.7 GiB', percent: 72, accent: '#d57a2a', samples: [] }, { label: 'DISK', value: '88%  /  R 0.0 / W 0.3 MiB/s', percent: 88, accent: '#b71532', samples: [] },
      { label: 'NETWORK', value: 'UP 0.3 / DOWN 1.2 KiB/s', percent: 14, accent: '#2ab9d2', samples: [] }, { label: 'UPTIME', value: '0d 4h 9m', percent: 100, accent: '#77a875', samples: [] }],
    conversations: [{ conversationId: 'a', title: 'Network diagnostics', timestamp: '2026-12-06 17:40', preview: 'Checking latency to the gateway' }, { conversationId: 'b', title: 'Morning briefing', timestamp: '2026-12-05 08:12', preview: 'Summarise calendar and mail' }],
    messages: [{ role: 'user', text: 'Check my network latency and tell me if anything looks off.', timestamp: now, kind: 'text' },
      { role: 'assistant', text: 'Gateway latency is **4 ms** with no packet loss.\n\n- DNS resolves in 11 ms\n- Download ~ 1.2 KiB/s idle\n\nNothing looks off. Want a longer sample?', timestamp: now, kind: 'text' }],
    logs: [{ timestamp: '17:41:58', category: 'Memory', severity: 'INFO', message: 'Legacy memory loaded: 28 entries' }, { timestamp: '17:41:58', category: 'System', severity: 'INFO', message: 'ULTRON command interface initialized' },
      { timestamp: '17:42:03', category: 'Network', severity: 'INFO', message: 'Gemini request started' }, { timestamp: '17:42:06', category: 'Security', severity: 'WARN', message: 'Approval requested for network.ping' }] };
  activeConversation = 'a'; render();
  core.setSpeech(.6, true);
  if (demo === 'speaking') setInterval(() => core.setSpeech(.35 + .55 * Math.abs(Math.sin(performance.now() / 160)), true), 60);
  if (demo === 'approval') { snap.pendingApproval = { requestId: 'req-7f3a', tool: 'network.ping', permission: 'network', summary: 'Send 4 ICMP echo requests', target: '192.168.1.1' }; renderApproval(); }
}
