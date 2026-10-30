# Quick 3D CPU profiling

V3.1 remains the active renderer. The isolated 3D prototype's high CPU cost comes primarily from submitting many separate objects on every animated frame. GPU instancing preserves its geometry and appearance while substantially reducing that cost. It does not improve the prototype's visual design enough to replace V3.1.

## What was measured

The native scene used a 720×720 logical window, 1.25 device pixel ratio (900×900 rendered pixels), Balanced geometry, the same camera, lights, materials, ambient occlusion, and High MSAA. Measurements used a two-second warmup followed by eight seconds of animation. CPU, RSS, frame-swap intervals, exposure state, and graphics API were recorded by the same Python harness. Screenshots were taken separately at a fixed angle using `QQuickWindow.grabWindow()`, which captures Qt's rendered image even when another desktop window overlaps it.

Process CPU percentages use psutil's convention: 100% means approximately one logical CPU. This machine exposes 12 logical CPUs, so 95% process CPU is roughly 7.9% of total logical CPU capacity, not 95% of the whole machine. It is still much more work than the approved texture renderer.

Qt's diagnostic messages confirmed the threaded render loop, Direct3D 11, and the Intel Iris Xe hardware adapter by default. The Microsoft Basic Render Driver was enumerated but **not selected**. Explicit `QT_D3D_ADAPTER_INDEX=1` selected the NVIDIA MX570 A. The high CPU usage therefore was not explained by a software-rasterizer fallback.

## Confirmed comparison

Two consecutive runs per variant on Iris Xe, with all graphics settings retained:

| Variant | Process CPU | Frame swaps/s | P95 interval | RSS |
|---|---:|---:|---:|---:|
| Original separate Models | 97.9–107.4% | 57.48–59.54 | 24.51–25.92 ms | 211.30–214.19 MiB |
| Same geometry, GPU instances | 17.2–18.5% | 58.86–60.10 | 18.01–19.35 ms | 181.02–181.54 MiB |
| Original, AO disabled | 59.9–68.7% | 59.90–60.14 | 19.04–20.18 ms | 219.73–220.45 MiB |
| Instanced, AO disabled | 12.9–19.9% | 60.09–60.13 | 17.94–18.16 ms | 182.27–184.07 MiB |

Mean process CPU fell from 102.65% to 17.85%, about an 83% reduction, with the same AO and MSAA settings. Disabling AO helped the original renderer, but the small instanced samples do not establish a reliable additional CPU gain from disabling it.

Qt's extended render counters were collected in separate instrumented runs:

| Counter | Original | Instanced |
|---|---:|---:|
| Draw calls across rendering passes | 545 | 17 |
| Mesh data bytes | 179,048 | 179,048 |
| Last reported render time | 4.136 ms | 1.362 ms |
| Last reported sync time | 0.135 ms | 0.046 ms |

The timings are snapshots, not averaged GPU measurements. The draw-call reduction and unchanged mesh memory directly support the object-submission diagnosis. The original already used static built-in meshes; its only continuous geometry-related change was the parent transform. It did not regenerate mesh vertices every frame.

## Other controlled experiments

The initial exploratory batch used the same window, warmup, duration, and graphics settings, changing only the named factor. Baseline in that batch was 85.5% process CPU at 60.25 swaps/s.

| Change | Process CPU | Finding |
|---|---:|---|
| Disable MSAA | 85.9% | No material CPU improvement; RSS fell from 217.28 to 196.07 MiB. |
| Disable AO and MSAA | 58.4% | Similar to disabling AO alone (61.5%). |
| Approximately halve fragment/frame/structure count | 80.7% | Modest improvement, with reduced detail. |
| Keep only the two nucleus models | 20.7% | Large reduction when almost all object submissions are removed. |
| Stop animation | 1.6% | Rendering becomes idle; no swaps during the measured interval. |
| Switch to OpenGL | 101.4% | No CPU benefit in this test. |

Fresh adapter comparisons used Direct3D 11 and the same eight-second method:

| Scene / adapter | Process CPU | Frame swaps/s | RSS |
|---|---:|---:|---:|
| Original / MX570 A | 56.2% | 60.24 | 223.18 MiB |
| Instanced / MX570 A | 16.8% | 60.31 | 148.94 MiB |
| V3.1 / default Iris Xe | 11.9% | 60.21 | 130.52 MiB |

GPU selection helps the original, but instancing has the larger effect. No production adapter setting was changed. Selecting an adapter by index is machine-specific; index 1 must not be assumed to mean NVIDIA on other systems.

## Implementation and visual verification

`generate_quick3d_instances.py` reproduces all 270 Balanced cube transforms and groups them into six material-specific XML instance tables. `Quick3DOrbInstanced.qml` uses six instanced cube Models and the original two sphere Models, replacing 272 separate Models with eight. Tables are loaded once; animation rotates their shared parent. This batches identical geometry without discarding detail.

The original and instanced fixed-angle framebuffer captures are `artifacts/quick3d_profile_original.png` and `artifacts/quick3d_instanced.png`. They were inspected and compared numerically: both are 900×900, mean absolute channel difference is 0.0000204 on a 0–255 scale, and no channel differs by more than five levels. The remaining differences are negligible rasterization/rounding differences. The optimized prototype still has the same sparse blocks and simple nucleus; V3.1 retains the stronger golden circuitry and dark interior design.

Raw measurements and adapter diagnostics are in `artifacts/quick3d_profile_confirmed.json`, `quick3d_profile_adapters.json`, `quick3d_profile_effects.json`, and `quick3d_profile_geometry.json`. The first two contain the fresh repeated/adapter comparisons; the last two are the earlier exploratory batch. An interrupted initial instancing run had an inconsistent frame count and an invalid capture, so it was excluded and repeated.

## Reproduce

```powershell
.\.venv\Scripts\python.exe ui\generate_quick3d_instances.py
.\.venv\Scripts\python.exe ui\profile_quick3d.py baseline instanced no_ao instanced_no_ao --repeats 2 --output artifacts\quick3d_profile_confirmed.json
.\.venv\Scripts\python.exe ui\profile_quick3d.py nvidia instanced_nvidia v31 --output artifacts\quick3d_profile_adapters.json
.\.venv\Scripts\python.exe ui\benchmark_orb.py ui\qml\prototypes\Quick3DOrbInstanced.qml --warmup 2 --seconds 8 --set collectStats=true
```

Frame swaps are not a complete smoothness measure. These are short native-window experiments under desktop load, not a GPU hardware-counter or power-consumption study. No exact CPU function-level attribution is claimed. Qt counters, identical geometry, and controlled ablations establish the practical bottleneck well enough to retain instancing as the preferred prototype architecture. Integrating it remains unjustified until the 3D artwork clearly improves on V3.1.

References: [Qt instanced rendering](https://doc.qt.io/qt-6/quick3d-instancing.html), [FileInstancing format](https://doc.qt.io/qt-6/qml-qtquick3d-fileinstancing.html), [Qt graphics backend selection](https://doc.qt.io/qt-6.12/qtquick-visualcanvas-scenegraph-renderer.html).

Validation: all 50 existing unit tests passed, the three profiling/generation Python tools compiled successfully, and both native QML scenes rendered without load errors. The active `HolographicCore.qml` still selects V3.1. No Python backend or production layout was changed.
