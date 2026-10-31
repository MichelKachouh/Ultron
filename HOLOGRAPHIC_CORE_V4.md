# Holographic Core V4 — isolated evaluation

Historical first checkpoint (`501f9f0` / `9cc0aa1`). The current isolated renderer
has a subsequent [surface refinement evaluation](HOLOGRAPHIC_CORE_V4_SURFACES.md).
The measurements below describe the first checkpoint, not the newer code.

Date: 2026-10-30. Branch: `feature/ultron-holographic-v4`.

**Decision: keep V3.1 active.** V4 proves that the seeded circuitry can become
instanced, depth-tested geometry with real rotation. It does not yet beat the
approved artwork in visual fidelity. This is a verified experimental checkpoint,
not approval to integrate the renderer. No backend, production wrapper, UI layout,
dependency versions, or graphics-adapter defaults were changed.

## Geometry and interfaces

`ui/generate_holographic_core_v4.py` adapts the existing V3.1 generator offline.
It reuses its seed, asymmetric chassis paths, lattice structures, radial trusses,
clustered elbow circuits, silhouette fragments, and nucleus paths. The adapter
temporarily redirects drawing calls, restores them on exit, and converts each
segment into an oriented solid cube instance. A second, lower-density circuit
volume is rotated 90 degrees to provide side-facing structure. Raster-only glows
are discarded; they are not billboards in the 3D scene.

Five designed interrupted curved assemblies add dark backing, edge rails,
surface circuits, and cross ribs. Seven nested nucleus cages surround a small
energy sphere. Dark plates occlude rear circuits. These are real opaque meshes,
not an alpha-blended sphere texture. No geometry buffers are rebuilt per frame.

Balanced contains 16,877 cube instances in five shared-material batches, plus
one shared sphere mesh. Low and High adjust circuit density while preserving
the main assemblies. XML assets are generated deterministically and committed
so launching the prototype needs no generation step. The five cube Models and
one sphere Model rotate through one parent transform in 44 seconds.

The opt-in `HolographicCoreV4.qml` Item exposes the existing `coreState`,
`quality`, and `reducedMotion` properties. Idle/approval use gold, thinking uses
dark purple/teal/amber, speaking uses crimson, and muted uses gray without bloom.
Low/Balanced/High load separate static tables. Hidden or reduced-motion Items
stop rotation. Production `HolographicCore.qml` still instantiates V3.1.

HDR emission and selective glow use Qt's
[ExtendedSceneEnvironment](https://doc.qt.io/qt-6/qml-qtquick3d-helpers-extendedsceneenvironment.html).
There are no new image-generated assets or per-frame Python callbacks.

## Actual screenshot review

All final captures use 720×720 logical windows and report DPR 1.25, yielding
900×900 PNGs from `QQuickWindow.grabWindow()`. Background, output dimensions,
Balanced quality, frozen angle, and capture procedure match. V4 uses a 42-degree
perspective camera at z=610; V3.1 retains its original 650-pixel artwork canvas.
Their silhouette shapes differ, so their occupied pixels are not identical.

| View | V3.1 | V4 |
|---|---|---|
| Front | [0 degrees](artifacts/v31_idle_balanced_0.png) | [0 degrees](artifacts/v4_idle_balanced_0.png) |
| Oblique | [45 degrees](artifacts/v31_idle_balanced_45.png) | [45 degrees](artifacts/v4_idle_balanced_45.png) |
| Side | [90 degrees](artifacts/v31_idle_balanced_90.png) | [90 degrees](artifacts/v4_idle_balanced_90.png) |

V3.1 has no true yaw interface or hidden 3D surfaces. The comparison-only wrapper
rotates its flat image plane about Y; at 90 degrees it becomes edge-on. This is
explicitly a dimensionality test, not a claim that V3.1 has a reconstructed side
view. Both production code and its artwork are unchanged.

Compared directly with the [Iron Man reference](artifacts/visual_v3_reference.jpg):

- V4's front, 45-degree and 90-degree views show changing overlap: the large
  band moves across the nucleus and hides different rear circuits. The side
  remains volumetric rather than disappearing.
- Golden circuits, dark gaps, partial mechanisms, and a luminous nucleus are
  present. Surface rails were lifted clear of their backing after an initial
  capture showed them hidden inside the dark plates.
- V3.1 remains substantially closer to the reference's rich translucent
  machinery, localized glow, layered panel detail, and irregular shell.
- V4 still looks too schematic: the fine elbow network is too evenly legible,
  some panels read as outlined dark ribbons, and the nucleus has too many
  radiating spokes. Bloom cannot substitute for the missing surface detail.
- The right next visual step is authored curved panel geometry with selective
  etched/emissive surfaces and a more coherent nested engine. Increasing random
  circuit count is not recommended.

State captures: [thinking](artifacts/v4_thinking_balanced_0.png),
[speaking](artifacts/v4_speaking_balanced_0.png),
[muted](artifacts/v4_muted_balanced_0.png),
[approval](artifacts/v4_approval_balanced_0.png).
Quality captures: [Low](artifacts/v4_idle_low_0.png),
[High](artifacts/v4_idle_high_0.png).

## Measurement method

Target laptop: i7-1355U, 16 GB RAM, Intel Iris Xe and NVIDIA MX570 A; 12 logical
CPUs reported by psutil. Existing Python 3.13 / PySide6 6.12 environment.
Sequential, interleaved V3.1/V4 subprocesses, two repeats per GPU, 2-second warmup
and 8-second measurement. D3D11 hardware selection is recorded in the raw Qt
logs. Both render at 720×720, DPR 1.25, with native exposure confirmed. V4 uses
High MSAA, AO, and bloom; V3.1 retains its normal image rendering settings.
The two renderers cannot share identical effects pipelines, but no effects
were disabled to make the V4 comparison faster.

FPS counts frameSwapped signals, not independent GPU timer queries. Process
CPU 100% means one logical CPU, not 100% of the entire laptop. RAM is process
RSS, not VRAM. Power, GPU utilization, and long-duration thermals were not measured.
The script requests screen-scale settings, but verifies actual reported DPI;
the measurements below all reported 1.25. Environment requests alone are not
treated as proof of matching framebuffer dimensions.

Detailed counters were measured separately because collection may affect
timing. V4 reports **28 draw calls** with glow and **14** for the muted no-glow
state, including scene/effect passes. Mesh bytes reported by Qt: 179,048; this
does not include all instance data, textures, render targets, or driver memory.
V3.1 uses the Qt Quick 2D renderer, which does not expose Quick3D RenderStats;
its comparable draw-call count is **not measured**, not zero.

Raw files: [normal timing](artifacts/v4_benchmark.json),
[instrumented timing](artifacts/v4_instrumented.json),
[capture diagnostics](artifacts/v4_captures.json).

Normal timing, ranges across the two repeats:

| Renderer / GPU | FPS | Process CPU | RSS MiB | Frame interval p95 ms |
|---|---:|---:|---:|---:|
| V3.1 / Intel | 60.37–60.71 | 11.9% | 140.30–140.59 | 33.28–33.74 |
| V4 / Intel | 60.07–60.24 | 42.8–57.2% | 242.58–242.99 | 18.44–20.67 |
| V3.1 / NVIDIA | 60.36–60.50 | 13.8–15.4% | 123.50–123.81 | 33.87–34.06 |
| V4 / NVIDIA | 60.29–60.48 | 27.9–33.2% | 161.21–161.39 | 18.34–18.72 |

Instrumented V4 runs were 38.4–47.6% CPU on Intel and 35.1–39.8% on NVIDIA,
also about 60 FPS. The variation does not isolate a consistent counter overhead;
normal runs are the primary results. These short samples are not confidence
intervals. FrameSwapped interval p95 values are retained as observed; a 60 FPS
average does not prove perfectly even presentation, especially for V3.1.

V4's many instances and effects cost more than the earlier sparse 17-draw-call
prototype. Draw-call count alone does not determine cost. This evaluation does
not attribute the additional CPU to a specific function without further
profiling. The frame-rate target passes in these short runs, but visual quality
does not pass and resource use is materially higher than V3.1. Therefore the
combined integration gate **does not pass**. V3.1 remains the active fallback.

## Verification and reproduction

The full unittest suite passes: **52 tests**, including endpoint reconstruction
in 3D and deterministic generation with restoration of V3.1 drawing functions.
All five states, all three quality tables, and three viewing angles loaded in
native QML without scene errors. Final screenshots were inspected against the
reference and approved artwork. Tests establish functional correctness, not
visual acceptance.

```powershell
# Regenerate the committed instance tables (optional)
.\.venv\Scripts\python.exe ui\generate_holographic_core_v4.py
# Matched captures, normal timing, and optional detailed-counter timing
.\.venv\Scripts\python.exe ui\verify_holographic_v4.py --captures
.\.venv\Scripts\python.exe ui\verify_holographic_v4.py
.\.venv\Scripts\python.exe ui\verify_holographic_v4.py --stats
# Watch the isolated animated prototype for one minute
.\.venv\Scripts\python.exe ui\benchmark_orb.py ui\qml\prototypes\HolographicCoreV4Prototype.qml --seconds 60 --quality Balanced
.\.venv\Scripts\python.exe -m unittest -q
# Normal ULTRON still uses V3.1
.\.venv\Scripts\python.exe ui_main.py
```

The optional Quick3D requirements remain in `requirements-quick3d.txt`.
No push or production renderer replacement is authorized by this evaluation.
