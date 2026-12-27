import test from 'node:test';
import assert from 'node:assert/strict';
import { CORE_STATES, PALETTE, SPEEDS, ENERGY, FPS_CAP, createSim, setState, stepSim, driveOf, isSettled, frameDue, pixelRatio, orbState, hexToRgb } from '../renderer/orb-model.mjs';

test('the five core states all have a colour, speed and pulse', () => {
  for (const state of CORE_STATES) {
    assert.ok(PALETTE[state], `palette for ${state}`);
    assert.equal(SPEEDS[state].length, 3, `speeds for ${state}`);
    assert.ok(ENERGY[state] > 0, `energy for ${state}`);
  }
});

test('unknown controller states show as idle', () => {
  assert.equal(orbState('idle'), 'idle');
  assert.equal(orbState('speaking'), 'speaking');
  assert.equal(orbState('nonsense'), 'idle');
  assert.equal(orbState('__proto__'), 'idle');
});

test('frame rate and pixel ratio are capped for a laptop GPU', () => {
  assert.equal(FPS_CAP.Balanced, 30);
  assert.equal(pixelRatio(3, 'Balanced'), 1.5);
  assert.equal(pixelRatio(2, 'High'), 2);
  assert.equal(pixelRatio(2, 'Low'), 1);
  assert.equal(pixelRatio(0.5, 'High'), 1);
  assert.equal(pixelRatio(undefined, 'Balanced'), 1);
});

test('frameDue respects the cap with a little jitter slack', () => {
  assert.equal(frameDue(100, -Infinity, 30), true);
  assert.equal(frameDue(110, 100, 30), false);      // 10 ms after the last frame at 30 fps
  assert.equal(frameDue(134, 100, 30), true);       // 34 ms is past the 33.3 ms interval
  assert.equal(frameDue(124, 100, 24), false);      // 24 fps interval is ~41.7 ms
});

test('reduced motion keeps colour and pulse but freezes rotation', () => {
  const sim = createSim('idle');
  sim.reduced = true;
  setState(sim, 'error');
  const before = [...sim.angles];
  for (let i = 0; i < 120; i++) stepSim(sim, 1 / 30);
  assert.deepEqual(sim.angles, before);
  assert.equal(sim.energy, 0);
  assert.ok(Math.abs(sim.color[0] - hexToRgb(PALETTE.error)[0]) < .01, 'colour reaches the error tint');
});

test('reduced motion settles so the render loop can stop', () => {
  const sim = createSim('idle');
  sim.reduced = true;
  assert.equal(isSettled(sim), true);
  setState(sim, 'thinking');
  assert.equal(isSettled(sim), false);
  for (let i = 0; i < 300 && !isSettled(sim); i++) stepSim(sim, 1 / 30);
  assert.equal(isSettled(sim), true);
});

test('rotation advances when motion is on', () => {
  const sim = createSim('idle');
  stepSim(sim, 0.5);
  assert.ok(sim.angles[0] > 0 && sim.energy > 0);
});

test('step size is clamped so a long pause does not jump', () => {
  const sim = createSim('idle');
  stepSim(sim, 30);
  assert.ok(sim.angles[0] < SPEEDS.idle[0] * 0.2, 'at most one 0.1 s step of rotation');
});

test('speech only drives the core while speaking', () => {
  const sim = createSim('idle');
  sim.speech = 1; sim.smoothSpeech = 1; sim.speechAvailable = true;
  assert.equal(driveOf(sim), 0);
  setState(sim, 'speaking');
  assert.equal(driveOf(sim), 1);
  sim.speechAvailable = false;
  assert.equal(driveOf(sim), 0);
});

test('hexToRgb converts palette colours to unit RGB', () => {
  assert.deepEqual(hexToRgb('#ffffff'), [1, 1, 1]);
  const [r, g, b] = hexToRgb('#ff693b');
  assert.ok(Math.abs(r - 1) < 1e-9 && Math.abs(g - 105 / 255) < 1e-9 && Math.abs(b - 59 / 255) < 1e-9);
});
