// Holographic core: instanced circuit-panel shell, gyroscopic rings, reactor, particles.
// Motion model and per-state speeds follow the Qt Quick 3D version (ui/qml/prototypes/LiveHolographicCore.qml).
import * as THREE from '../node_modules/three/build/three.module.js';

const PALETTE = {
  idle: '#ffac1c', muted: '#7d8a96', thinking: '#358bff', tool: '#358bff',
  speaking: '#f52337', error: '#f52337', listening: '#2ab9d2', approval: '#ff693b',
};
// degrees per second: [shell, inner, reactor]
const SPEEDS = {
  muted: [6, -12, 24], thinking: [26, -64, 125], listening: [8, 0, 15], speaking: [14, -38, 65],
  tool: [32, -46, 90], approval: [5, -8, 20], idle: [20, -24, 48], error: [10, -16, 30],
};
const ENERGY = { muted: .2, thinking: 2.3, listening: .7, speaking: 1.4, tool: 1.8, approval: .4, idle: 1, error: .6 };
const PANELS = { Low: 500, Balanced: 1000, High: 1800 };
const PARTICLES = { Low: 160, Balanced: 380, High: 700 };
const SHELL_RADIUS = 2.3;

function glowTexture() {
  const size = 128, canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const c = canvas.getContext('2d'), g = c.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.25, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  c.fillStyle = g; c.fillRect(0, 0, size, size);
  return new THREE.CanvasTexture(canvas);
}

function seeded(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

export class HolographicCore {
  constructor(canvas) {
    this.canvas = canvas;
    this.state = 'muted'; this.quality = 'Balanced'; this.reduced = false;
    this.speech = 0; this.speechAvailable = false;
    this.speeds = [...SPEEDS.muted]; this.angles = [0, 0, 0]; this.energy = 0; this.clock = 0;
    this.color = new THREE.Color(PALETTE.muted); this.target = new THREE.Color(PALETTE.muted);
    this.smoothSpeech = 0; this.running = false; this.offsetPx = 14;

    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setClearColor(0x000000, 0);
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(35, 1, .1, 100);
    this.root = new THREE.Group(); this.scene.add(this.root);
    this.shellGroup = new THREE.Group(); this.innerGroup = new THREE.Group(); this.reactorGroup = new THREE.Group();
    this.root.add(this.shellGroup, this.innerGroup, this.reactorGroup);
    this.materials = [];
    this.build();
    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(canvas.parentElement);
    document.addEventListener('visibilitychange', () => (document.hidden ? this.stop() : this.start()));
    this.resize();
  }

  mat(opacity, blending = THREE.AdditiveBlending, extra = {}) {
    const material = new THREE.MeshBasicMaterial({ color: this.color, transparent: true, opacity, blending, depthWrite: false, side: THREE.DoubleSide, ...extra });
    this.materials.push(material); return material;
  }
  lineMat(opacity) {
    const material = new THREE.LineBasicMaterial({ color: this.color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false });
    this.materials.push(material); return material;
  }

  build() {
    this.disposeGroup(this.shellGroup); this.disposeGroup(this.innerGroup); this.disposeGroup(this.reactorGroup);
    this.materials = [];
    this.buildShell(); this.buildInner(); this.buildReactor();
    this.applyColor(true);
  }

  buildShell() {
    const count = PANELS[this.quality], rand = seeded(7), dummy = new THREE.Object3D();
    const fill = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), this.mat(.2), count);
    const outline = [];
    const bands = Math.round(Math.sqrt(count / 2.2)), perBand = Math.ceil(count / bands);
    let n = 0;
    for (let b = 0; b < bands && n < count; b++) {
      const lat = -Math.PI / 2 + (Math.PI * (b + .5)) / bands, ring = Math.cos(lat);
      const slots = Math.max(6, Math.round(perBand * ring));
      for (let s = 0; s < slots && n < count; s++) {
        if (rand() < .34) continue;                                         // gaps read as circuitry, not a solid ball
        const lon = ((s + rand() * .3) / slots) * Math.PI * 2;
        const w = (Math.PI * 2 * SHELL_RADIUS * ring / slots) * (.4 + rand() * .45), h = (Math.PI * SHELL_RADIUS / bands) * (.4 + rand() * .45);
        const p = new THREE.Vector3(Math.cos(lat) * Math.cos(lon), Math.sin(lat), Math.cos(lat) * Math.sin(lon)).multiplyScalar(SHELL_RADIUS + (rand() - .5) * .08);
        dummy.position.copy(p); dummy.lookAt(p.clone().multiplyScalar(2)); dummy.scale.set(w, h, 1); dummy.updateMatrix();
        fill.setMatrixAt(n++, dummy.matrix);
        const corners = [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]].map(([x, y]) => new THREE.Vector3(x, y, 0).applyMatrix4(dummy.matrix));
        for (let k = 0; k < 4; k++) outline.push(corners[k], corners[(k + 1) % 4]);
      }
    }
    fill.count = n; fill.instanceMatrix.needsUpdate = true;
    const lines = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(outline), this.lineMat(.75));
    this.shellGroup.add(fill, lines);
    // latitude/longitude graticule behind the panels
    const grid = [];
    for (let i = 1; i < 8; i++) { const lat = -Math.PI / 2 + (Math.PI * i) / 8, r = Math.cos(lat) * (SHELL_RADIUS - .05), y = Math.sin(lat) * (SHELL_RADIUS - .05);
      for (let k = 0; k < 96; k++) { const a = (k / 96) * Math.PI * 2, b = ((k + 1) / 96) * Math.PI * 2; grid.push(new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r), new THREE.Vector3(Math.cos(b) * r, y, Math.sin(b) * r)); } }
    this.shellGroup.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(grid), this.lineMat(.14)));
    // particles drifting around the shell
    const pcount = PARTICLES[this.quality], positions = new Float32Array(pcount * 3);
    for (let i = 0; i < pcount; i++) { const r = 1.2 + rand() * 2.6, u = rand() * 2 - 1, t = rand() * Math.PI * 2, q = Math.sqrt(1 - u * u);
      positions.set([r * q * Math.cos(t), r * u, r * q * Math.sin(t)], i * 3); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const pm = new THREE.PointsMaterial({ color: this.color, size: .035, transparent: true, opacity: .8, blending: THREE.AdditiveBlending, depthWrite: false, sizeAttenuation: true });
    this.materials.push(pm); this.particles = new THREE.Points(geo, pm); this.shellGroup.add(this.particles);
  }

  buildInner() {
    // gyroscopic rings plus a counter-rotating wire lattice
    const ringSpecs = [[1.55, .010, [0, 0, 0]], [1.85, .008, [Math.PI / 2.4, 0, 0]], [2.75, .012, [Math.PI / 3.2, Math.PI / 5, 0]]];
    this.rings = ringSpecs.map(([r, tube, rot]) => { const mesh = new THREE.Mesh(new THREE.TorusGeometry(r, tube, 8, 160), this.mat(.7)); mesh.rotation.set(...rot); this.innerGroup.add(mesh); return mesh; });
    const ticks = [], R = 3.05;
    for (let i = 0; i < 120; i++) { const a = (i / 120) * Math.PI * 2, len = i % 5 === 0 ? .14 : .06;
      ticks.push(new THREE.Vector3(Math.cos(a) * R, Math.sin(a) * R, 0), new THREE.Vector3(Math.cos(a) * (R + len), Math.sin(a) * (R + len), 0)); }
    const tickRing = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(ticks), this.lineMat(.55)); tickRing.rotation.x = Math.PI / 2.8; this.innerGroup.add(tickRing);
    const lattice = new THREE.LineSegments(new THREE.WireframeGeometry(new THREE.IcosahedronGeometry(1.25, 1)), this.lineMat(.3)); this.innerGroup.add(lattice);
  }

  buildReactor() {
    this.core = new THREE.Mesh(new THREE.IcosahedronGeometry(.42, 2), this.mat(.95, THREE.AdditiveBlending));
    this.cage = new THREE.LineSegments(new THREE.WireframeGeometry(new THREE.IcosahedronGeometry(.62, 1)), this.lineMat(.9));
    this.glowMat = new THREE.SpriteMaterial({ map: this.glowMap ||= glowTexture(), color: this.color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: .9 });
    this.glow = new THREE.Sprite(this.glowMat); this.glow.scale.setScalar(2.6);
    this.reactorGroup.add(this.glow, this.core, this.cage);
  }

  disposeGroup(group) {
    for (const child of [...group.children]) {
      group.remove(child);
      child.geometry?.dispose();
      if (child.material) [].concat(child.material).forEach((m) => m.dispose());
    }
  }

  applyColor(force = false) {
    if (force) this.color.copy(this.target);
    const tint = this.color;
    for (const m of this.materials) m.color.copy(tint);
    if (this.glowMat) this.glowMat.color.copy(tint);
  }

  set({ state, quality, reducedMotion }) {
    if (state && state !== this.state) { this.state = state; this.target.set(PALETTE[state] || PALETTE.idle); this.wake(); }
    if (typeof reducedMotion === 'boolean' && reducedMotion !== this.reduced) { this.reduced = reducedMotion; this.wake(); }
    if (quality && quality !== this.quality) { this.quality = quality; this.renderer.setPixelRatio(quality === 'Low' ? 1 : Math.min(devicePixelRatio, 2)); this.build(); this.resize(); }
  }
  setSpeech(level, available) { this.speech = level; this.speechAvailable = available; }

  resize() {
    const box = this.canvas.parentElement.getBoundingClientRect(), w = Math.max(1, box.width), h = Math.max(1, box.height);
    this.renderer.setPixelRatio(this.quality === 'Low' ? 1 : Math.min(devicePixelRatio, 2));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    const usable = Math.min(w, h - 40) * .76, tan = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const z = (2.9 * h) / (usable * tan);                                  // tick ring (r~3.2) just exceeds `usable` px
    this.camera.position.set(0, 0, z); this.camera.updateProjectionMatrix();
    this.root.position.y = (this.offsetPx * 2 * z * tan) / h;               // lift the core to leave room for the readout
    this.draw();
  }

  wake() { if (!this.running) this.draw(); }
  start() { if (this.running || document.hidden) return; this.running = true; this.last = performance.now(); requestAnimationFrame((t) => this.frame(t)); }
  stop() { this.running = false; }

  frame(now) {
    if (!this.running) return;
    const dt = Math.min(.1, (now - this.last) / 1000); this.last = now;
    this.advance(dt); this.draw(); requestAnimationFrame((t) => this.frame(t));
  }

  advance(dt) {
    this.color.lerp(this.target, 1 - Math.exp(-dt * 7)); this.applyColor();
    const goal = SPEEDS[this.state] || SPEEDS.idle, ease = 1 - Math.exp(-dt * 3);
    for (let i = 0; i < 3; i++) this.speeds[i] += (goal[i] - this.speeds[i]) * ease;
    this.smoothSpeech += (this.speech - this.smoothSpeech) * (1 - Math.exp(-dt * 14));
    if (this.reduced) return;                                               // reduced motion: colour and pulse only, no rotation
    this.clock += dt; this.energy += dt * (ENERGY[this.state] ?? 1);
    for (let i = 0; i < 3; i++) this.angles[i] += dt * this.speeds[i];
  }

  draw() {
    const rad = THREE.MathUtils.degToRad, drive = this.state === 'speaking' && this.speechAvailable ? Math.min(1, Math.max(0, this.smoothSpeech)) : 0;
    this.shellGroup.rotation.y = rad(this.angles[0]);
    this.innerGroup.rotation.set(rad(this.angles[1]) * .3, rad(this.angles[1]), rad(this.angles[1]) * .15);
    this.reactorGroup.rotation.set(rad(this.angles[2]) * .6, rad(this.angles[2]), 0);
    this.rings.forEach((ring, i) => { ring.rotation.z = rad(this.angles[1]) * (i % 2 ? -1.3 : 1.1) + i; });
    const pulse = 1 + .06 * Math.sin(this.energy * 2.1) + drive * .5;
    this.core.scale.setScalar(pulse); this.glow.scale.setScalar(2.6 * (1 + drive * .7) + .15 * Math.sin(this.energy * 1.7));
    this.glowMat.opacity = .55 + .3 * Math.sin(this.energy * 1.3) * .5 + drive * .45;
    this.shellGroup.scale.setScalar(1 + drive * .03);
    this.renderer.render(this.scene, this.camera);
  }
}
