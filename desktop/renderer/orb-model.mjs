// Shared motion model for every orb renderer (3D core, 2D fallback, floating orb).
// Pure functions only: no DOM, no three.js, so it can be unit tested with node --test.
// Speeds are degrees per second: [shell, inner, reactor]. Values follow the Qt Quick 3D version.

export const PALETTE = {
  idle: '#ffac1c', muted: '#7d8a96', thinking: '#358bff', tool: '#358bff',
  speaking: '#f52337', error: '#ff3650', listening: '#2ab9d2', approval: '#ff693b',
};
export const SPEEDS = {
  muted: [6, -12, 24], thinking: [26, -64, 125], listening: [8, 0, 15], speaking: [14, -38, 65],
  tool: [32, -46, 90], approval: [5, -8, 20], idle: [20, -24, 48], error: [4, -6, 10],
};
// Pulse rate multiplier: how fast the core breathes in each state.
export const ENERGY = { muted: .2, thinking: 2.3, listening: .7, speaking: 1.4, tool: 1.8, approval: .4, idle: 1, error: 2.6 };

// The five states the orb is designed around. Controller states outside PALETTE show as idle.
export const CORE_STATES = ['idle', 'listening', 'thinking', 'speaking', 'error'];

// Frame-rate cap and device-pixel-ratio cap per quality level. Keeps a laptop GPU (MX570) cool.
export const FPS_CAP = { Low: 24, Balanced: 30, High: 60 };
export const PIXEL_CAP = { Low: 1, Balanced: 1.5, High: 2 };

export function orbState(state) {
  return Object.prototype.hasOwnProperty.call(PALETTE, state) ? state : 'idle';
}

export function pixelRatio(devicePixelRatio, quality) {
  const cap = PIXEL_CAP[quality] ?? PIXEL_CAP.Balanced;
  return Math.max(1, Math.min(devicePixelRatio || 1, cap));
}

// True when enough time has passed for another drawn frame. 2 ms slack absorbs vsync jitter.
export function frameDue(now, lastDraw, fps) {
  return now - lastDraw >= 1000 / fps - 2;
}

export function hexToRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

export function createSim(state = 'muted') {
  const name = orbState(state);
  return {
    state: name, target: hexToRgb(PALETTE[name]), color: hexToRgb(PALETTE[name]),
    speeds: [...SPEEDS[name]], angles: [0, 0, 0], energy: 0,
    speech: 0, smoothSpeech: 0, speechAvailable: false, reduced: false,
  };
}

export function setState(sim, state) {
  sim.state = orbState(state);
  sim.target = hexToRgb(PALETTE[sim.state]);
  return sim;
}

// Advances the model by dt seconds. Reduced motion keeps colour and pulse, but freezes rotation.
export function stepSim(sim, dt) {
  const step = Math.min(.1, Math.max(0, dt));
  const colourEase = 1 - Math.exp(-step * 7);
  for (let i = 0; i < 3; i++) sim.color[i] += (sim.target[i] - sim.color[i]) * colourEase;
  const goal = SPEEDS[sim.state] || SPEEDS.idle, speedEase = 1 - Math.exp(-step * 3);
  for (let i = 0; i < 3; i++) sim.speeds[i] += (goal[i] - sim.speeds[i]) * speedEase;
  sim.smoothSpeech += (sim.speech - sim.smoothSpeech) * (1 - Math.exp(-step * 14));
  if (sim.reduced) return sim;
  sim.energy += step * (ENERGY[sim.state] ?? 1);
  for (let i = 0; i < 3; i++) sim.angles[i] += step * sim.speeds[i];
  return sim;
}

// Speech drives the core only while the assistant is speaking and audio levels are available.
export function driveOf(sim) {
  return sim.state === 'speaking' && sim.speechAvailable ? Math.min(1, Math.max(0, sim.smoothSpeech)) : 0;
}

// With reduced motion there is nothing left to animate once colour and pulse have settled.
export function isSettled(sim) {
  const colourDone = sim.color.every((v, i) => Math.abs(v - sim.target[i]) < .002);
  const pulseDone = Math.abs(sim.smoothSpeech - sim.speech) < .002;
  return colourDone && pulseDone;
}
