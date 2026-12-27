// Floating orb: the same core as the main window, at Low quality, driven by the same bridge messages.
import { createOrb } from './orb.js';

const api = window.ultron;
const params = new URLSearchParams(location.search);
const demo = params.get('demo');
const reduceQuery = matchMedia('(prefers-reduced-motion: reduce)');
const orb = createOrb(document.getElementById('orb'), { quality: 'Low', forceFallback: params.get('renderer') === '2d' });
const caption = document.getElementById('caption');
let reducedApp = false;

function apply(state, reducedMotion) {
  reducedApp = Boolean(reducedMotion);
  document.body.dataset.state = state;
  caption.textContent = state.toUpperCase();
  orb.set({ state, reducedMotion: reducedApp || reduceQuery.matches });
}
reduceQuery.addEventListener('change', () => orb.set({ reducedMotion: reducedApp || reduceQuery.matches }));
orb.start();

if (demo) apply(demo, false);
api.onMessage((message) => {
  if (message.type === 'snapshot') apply(message.state, message.reducedMotion);
  else if (message.type === 'audio') orb.setSpeech(message.level, message.available);
  else if (message.type === 'offline') apply('error', false);
});

document.getElementById('holder').addEventListener('dblclick', () => api.window('showMain'));
document.getElementById('show').onclick = () => api.window('showMain');
document.getElementById('close').onclick = () => api.window('closeFloat');
