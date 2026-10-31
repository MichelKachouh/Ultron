# V4 — mechanical surfaces and reactor refinement

2026-10-31 · `feature/ultron-v4-surface-refinement`

**Decision: retain V3.1 as the active renderer and fallback.** This V4 iteration
has clearer mechanical surfaces, a more coherent nucleus, and real changing
occlusion, but it does not yet surpass the approved artwork's visual fidelity.
Short laptop benchmarks sustain about 60 FPS. They do not justify integration
without passing the visual requirement as well.

## Implementation

V3.1's seed, chassis, trusses, panels, partial rings, and spatial circuitry remain
the source of the instanced geometry. The old nucleus's many fine radial spokes
are omitted; its segmented arcs remain, with nine layered coils forming an
engine aperture. Seven interrupted curved assemblies, seven tangential panel
banks, and six segmented radial conduits create larger recognizable structures.

The previous scene's main weakness was a nearly uniform luminous circuit cloud.
The new circuit material explicitly carries `INSTANCE_COLOR` from its vertex
shader and uses it to vary emission. This gives each segment's seeded intensity
a visible role. Dark backing panels now have antialiased procedural etching,
bus paths, pads, and seeded missing traces on their actual UV-mapped faces.
Lighting reveals their gray/bronze surfaces while HDR bloom highlights selected
energy paths. The panel banks contain deliberate gaps and unequal dimensions.

The structural geometry and original spatial circuit paths are solid 3D cubes,
not camera-facing images. The smallest panel etching is surface shading rather
than separately extruded geometry; it follows the same panel depth/occlusion.
No screenshot or texture of the reference is placed into the 3D scene.

There are still only five instanced cube Models plus one nucleus sphere, with
shared materials and static instance tables. Balanced now has **13,493 cube
instances**, down from 16,877 in the first V4 checkpoint (about 20% fewer).
Low has 11,828 and High 14,787. No per-frame Python geometry generation occurs;
one parent transform rotates the entire assembly in 44 seconds. Procedural
etching runs in the GPU shader, not a new QML object per trace.

The Item interface remains `coreState`, `quality`, and `reducedMotion`. Gold
idle/approval, dark purple/teal/amber thinking, crimson speaking, and gray muted
states were rendered and inspected. Muted disables bloom. Quality presets use
separate static tables while keeping the main structures. The production
wrapper, UI layout, Python backend, and finalized Phase 5 voice code are unchanged.

The material implementation follows Qt's documented
[CustomMaterial instancing inputs and emissive output](https://doc.qt.io/qt-6/qml-qtquick3d-custommaterial.html).
Native D3D11 loading and shader compilation were verified on this laptop.

## Actual visual comparison

Final captures use identical 720×720 logical windows, actual DPR 1.25, and
900×900 framebuffer images, without post-processing the screenshots. All use
Balanced quality, the same dark background, and frozen yaw values. The V4
perspective camera remains at z=610, FOV 42 degrees. V3.1 retains its original
650-pixel artwork canvas. Occupied silhouette pixels therefore differ.

| View | V3.1 | Refined V4 |
|---|---|---|
| 0° | [front](artifacts/v4_surface/v31_idle_balanced_0.png) | [front](artifacts/v4_surface/v4_idle_balanced_0.png) |
| 45° | [oblique plane](artifacts/v4_surface/v31_idle_balanced_45.png) | [oblique volume](artifacts/v4_surface/v4_idle_balanced_45.png) |
| 90° | [edge-on plane](artifacts/v4_surface/v31_idle_balanced_90.png) | [side volume](artifacts/v4_surface/v4_idle_balanced_90.png) |

V3.1 has no true yaw or hidden surfaces: the comparison wrapper rotates the
existing flat image plane. Its 90° image is intentionally edge-on, not a fabricated
3D side view. Matching yaw is a dimensionality test, not identical camera optics
between a 2D artwork renderer and a perspective 3D renderer.

Direct inspection against the [Iron Man reference](artifacts/visual_v3_reference.jpg)
and the approved V3.1 front capture found:

- **Improved:** broad etched structures now read as surfaces. The nucleus reads
  as a layered engine rather than a loose starburst. Bright paths and darker
  circuits have more separation. The large tilted band retains dark interior
  panels with illuminated borders instead of appearing as an empty outline.
- **Depth passes:** at 45° the front panel bank hides parts of the engine; at
  90° the original front coil is edge-on while side panels and conduits remain
  visible. The volume stays assembled through rotation, with changing overlap.
- **Still below V3.1:** the tile banks and ribbon-like structures remain too
  regular. The reference has more varied machinery, translucent partial
  surfaces, and richer inner layers. The 3D version has larger empty regions
  and less nuanced light scattering. More random segments would not fix this.
- **Next visual prerequisite:** authored, varied curved mechanisms and selective
  translucent surfaces, evaluated for sorting and overdraw cost, before any
  production integration. No migration is recommended from this iteration.

Other captures: [thinking](artifacts/v4_surface/v4_thinking_balanced_0.png),
[speaking](artifacts/v4_surface/v4_speaking_balanced_0.png),
[muted](artifacts/v4_surface/v4_muted_balanced_0.png),
[approval](artifacts/v4_surface/v4_approval_balanced_0.png),
[Low](artifacts/v4_surface/v4_idle_low_0.png),
[High](artifacts/v4_surface/v4_idle_high_0.png).
The [first V4 front](artifacts/v4_idle_balanced_0.png) is preserved for comparison.

## Laptop benchmark

Existing i7-1355U / 16 GB RAM / Iris Xe / MX570 A environment, Python 3.13.15 and
PySide6 6.12. Sequential interleaved V3.1/V4 subprocesses; two repeats per GPU,
2-second warmup and 8-second measurement. Actual backend/adapter selection and
exposed windows are recorded in the logs. No software renderer was selected.
All runs report 720×720, DPR 1.25. V4 keeps High MSAA, AO, and glow; V3.1 keeps
its normal image pipeline. Effects cannot be identical across these renderers.

Ranges across two normal runs, with detailed Qt counters disabled:

| Renderer / adapter | FPS | Process CPU | RAM RSS MiB | Frame interval p95 ms |
|---|---:|---:|---:|---:|
| V3.1 / Iris Xe | 60.58–60.72 | 11.0–11.1% | 140.21–140.67 | 33.10–33.55 |
| Refined V4 / Iris Xe | 60.09–60.28 | 35.9–40.6% | 245.32–248.81 | 18.26–20.06 |
| V3.1 / MX570 A | 60.30–60.47 | 13.8–16.4% | 123.55–123.70 | 33.18–34.22 |
| Refined V4 / MX570 A | 60.31–60.40 | 28.3–28.5% | 161.18–161.96 | 18.11–18.29 |

Separately instrumented frozen captures report **28 draw calls** in lit states
and **14** when muted with glow disabled. Qt reports 179,048 mesh bytes; this
excludes instance data and other graphics allocations. V3.1's Qt Quick 2D draw
calls are not measured by Quick3D RenderStats and are not reported as zero.

Process CPU 100% is one logical CPU; this laptop reports 12 logical CPUs. FPS
counts frameSwapped signals, not GPU presentation timestamps. V3.1's measured
p95 intervals remain around 33 ms despite the 60 FPS average, so neither average
is claimed to prove perfectly even presentation. RAM is process RSS, not VRAM.
No battery/power, thermal-soak, or GPU utilization measurement was taken.

The sparse 17-draw-call prototype's earlier 17–19% CPU result is not a measured
result for this denser V4. Nor are different-day V4 CPU results treated as a
controlled speedup claim. The structural instance reduction is deterministic;
the new timings above are the observed resource cost of this scene.

The short-run frame-rate check passes, with higher resource use than V3.1.
**The combined fidelity/performance integration gate does not pass.**

Raw evidence: [benchmark](artifacts/v4_surface/v4_benchmark.json),
[capture and draw-call diagnostics](artifacts/v4_surface/v4_captures.json).

## Verification and reproduction

The full repository suite passed: **101 tests, zero failures**, including Phase
5 voice/security regressions and deterministic 3D geometry tests. Native captures
loaded all five states, all three quality presets, and 0°/45°/90° views. Captures
contain no QML or shader-compilation failures. Existing production code was
checked to remain unchanged.

```powershell
.\.venv\Scripts\python.exe ui\generate_holographic_core_v4.py
.\.venv\Scripts\python.exe ui\verify_holographic_v4.py --captures --output-dir artifacts/v4_surface
.\.venv\Scripts\python.exe ui\verify_holographic_v4.py --output-dir artifacts/v4_surface
.\.venv\Scripts\python.exe -m unittest -q
# Preview only the isolated V4 for one minute
.\.venv\Scripts\python.exe ui\benchmark_orb.py ui\qml\prototypes\HolographicCoreV4Prototype.qml --seconds 60 --quality Balanced
# Normal ULTRON still uses V3.1 and the finalized voice integration
.\.venv\Scripts\python.exe ui_main.py
```

No dependency changes, backend changes, push, merge, or automatic renderer
replacement are part of this refinement.
