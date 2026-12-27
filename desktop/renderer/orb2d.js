// 2D fallback orb: same states, colours and motion as the 3D core, drawn with Canvas 2D.
// Used when WebGL is unavailable, or on request with ?renderer=2d.
import { createSim, setState, stepSim, driveOf, isSettled, frameDue, pixelRatio, FPS_CAP } from './orb-model.mjs';

const TICKS = 120;
const DOTS = Array.from({ length: 48 }, (_, i) => ({ a: (i * 2.399963) % (Math.PI * 2), r: 1.2 + ((i * 37) % 100) / 100 * .5 }));   // golden-angle scatter

export class Orb2D {
  constructor(canvas, { quality = 'Balanced' } = {}) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    if (!this.ctx) throw new Error('2D canvas unavailable');
    this.quality = quality;
    this.sim = createSim('muted');
    this.running = false; this.last = 0; this.lastDraw = -Infinity; this.w = 1; this.h = 1; this.dpr = 1;
    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(canvas.parentElement);
    document.addEventListener('visibilitychange', () => (document.hidden ? this.stop() : this.start()));
    this.resize();
  }

  set({ state, quality, reducedMotion }) {
    if (state && state !== this.sim.state) { setState(this.sim, state); this.wake(); }
    if (typeof reducedMotion === 'boolean' && reducedMotion !== this.sim.reduced) { this.sim.reduced = reducedMotion; this.wake(); }
    if (quality && quality !== this.quality) { this.quality = quality; this.resize(); }
  }
  setSpeech(level, available) { this.sim.speech = level; this.sim.speechAvailable = available; if (!this.running) this.start(); }

  resize() {
    const box = this.canvas.parentElement.getBoundingClientRect();
    this.w = Math.max(1, box.width); this.h = Math.max(1, box.height);
    this.dpr = pixelRatio(devicePixelRatio, this.quality);
    this.canvas.width = Math.round(this.w * this.dpr); this.canvas.height = Math.round(this.h * this.dpr);
    this.draw();
  }

  wake() { if (!this.running) this.start(); }
  start() { if (this.running || document.hidden) return; this.running = true; this.last = performance.now(); requestAnimationFrame((t) => this.frame(t)); }
  stop() { this.running = false; }

  frame(now) {
    if (!this.running) return;
    const dt = (now - this.last) / 1000; this.last = now;
    stepSim(this.sim, dt);
    if (frameDue(now, this.lastDraw, FPS_CAP[this.quality])) { this.draw(); this.lastDraw = now; }
    if (this.sim.reduced && isSettled(this.sim)) { this.draw(); this.running = false; return; }
    requestAnimationFrame((t) => this.frame(t));
  }

  draw() {
    const { ctx, w, h, dpr, sim } = this, [r, g, b] = sim.color.map((v) => Math.round(v * 255));
    const rgb = (alpha) => `rgba(${r},${g},${b},${alpha})`, rad = Math.PI / 180;
    const drive = driveOf(sim), energy = sim.energy, a = sim.angles;
    const cx = w / 2, cy = h / 2 - 14, R = Math.min(w, h - 40) * .3;
    const pulse = 1 + .06 * Math.sin(energy * 2.1) + drive * .5;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    ctx.lineWidth = 1;

    // glow
    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, R * 2.2);
    glow.addColorStop(0, rgb(.32 + .12 * Math.sin(energy * 1.3) + drive * .4)); glow.addColorStop(1, rgb(0));
    ctx.fillStyle = glow; ctx.fillRect(0, 0, w, h);

    // gyroscopic rings (elliptical projections of the 3D rings)
    [[1.0, 1.1], [1.25, -1.3], [1.5, 1.1]].forEach(([scale, dir], i) => {
      const rx = R * scale * (1 + drive * .03), ry = rx * (.35 + .12 * i);
      ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, (a[1] * rad * dir) + i, 0, Math.PI * 2);
      ctx.strokeStyle = rgb(.6 - i * .12); ctx.stroke();
    });

    // tick ring, shell graticule and drifting dots
    ctx.beginPath();
    for (let i = 0; i < TICKS; i++) {
      const t = (i / TICKS) * Math.PI * 2 + a[1] * rad * .3, len = i % 5 === 0 ? 10 : 4, outer = R * 1.42;
      ctx.moveTo(cx + Math.cos(t) * outer, cy + Math.sin(t) * outer * .8);
      ctx.lineTo(cx + Math.cos(t) * (outer + len), cy + Math.sin(t) * (outer + len) * .8);
    }
    ctx.strokeStyle = rgb(.5); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(cx, cy, R * 1.12, R * 1.12 * .42, a[0] * rad, 0, Math.PI * 2); ctx.strokeStyle = rgb(.22); ctx.stroke();
    ctx.fillStyle = rgb(.7);
    for (const d of DOTS) {
      const t = d.a + a[0] * rad * .5;
      ctx.fillRect(cx + Math.cos(t) * R * d.r, cy + Math.sin(t) * R * d.r * .55, 1.6, 1.6);
    }

    // reactor: hexagonal cage and bright core
    ctx.beginPath();
    for (let i = 0; i <= 6; i++) { const t = a[2] * rad * .6 + (i / 6) * Math.PI * 2; ctx.lineTo(cx + Math.cos(t) * R * .62, cy + Math.sin(t) * R * .62 * .9); }
    ctx.strokeStyle = rgb(.9); ctx.stroke();
    const core = ctx.createRadialGradient(cx, cy, 0, cx, cy, R * .42 * pulse);
    core.addColorStop(0, 'rgba(255,255,255,.95)'); core.addColorStop(.35, rgb(.9)); core.addColorStop(1, rgb(0));
    ctx.fillStyle = core; ctx.beginPath(); ctx.arc(cx, cy, R * .42 * pulse, 0, Math.PI * 2); ctx.fill();
  }
}
