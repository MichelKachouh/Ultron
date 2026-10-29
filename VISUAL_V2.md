# ULTRON Visual Overhaul V2

## Renderer evaluation

| Approach | Visual potential | Runtime/package cost | Python/security integration | Decision |
|---|---|---|---|---|
| Enhanced Qt Quick/QML | High with layered scene-graph transforms, cached procedural Canvases, batched fragments, and state-driven geometry | Existing PySide6 Essentials; no new runtime | Direct typed properties/signals; existing approval boundary unchanged | **Selected** |
| React + Three.js/R3F | Highest ceiling for true 3D and GLSL postprocessing | Requires npm build assets plus approximately 132 MB Qt WebEngine runtime; additional GPU/web process memory | Requires WebChannel allowlist, navigation lockdown, CSP, and duplicated design system | Rejected for this phase |
| Hybrid QML + Three.js | Strong specialized core | Highest packaging/compositing complexity; transparent webview and input/focus edge cases | Adds a privileged bridge solely for one visual element | Rejected |

Qt Quick 3D and custom precompiled shaders were also considered. They improve physical 3D lighting but introduce asset/shader compilation and fallback complexity. The layered Qt Quick prototype already produced a large measured and visible improvement with the installed zero-cost stack.

## Prototype method and results

Both isolated 720x720 prototypes ran for five seconds using the Qt offscreen renderer. `frameSwapped`, process CPU time, and RSS were measured by `ui/benchmark_orb.py`; frames were captured with `QScreen.grabWindow`.

| Prototype | Frame swaps/s | Process CPU | RSS | CPU / delivered frame |
|---|---:|---:|---:|---:|
| V1 monolithic Canvas | 49.31 | 89.3% | 54.85 MiB | 1.81 |
| V2 layered, Balanced | 85.18 | 132.5% | 62.30 MiB | 1.56 |
| V2 layered, Low | 64.66 | 162.6% | 63.57 MiB | 2.51 |
| V2 layered, High | 55.58 | 135.9% | 64.95 MiB | 2.44 |

Offscreen rendering is uncapped, so absolute CPU and frame rates are not equivalent to visible vsynced operation. Low/High were measured sequentially, but their counterintuitive CPU ordering demonstrates that offscreen animator scheduling is unsuitable for predicting visible power use. The useful baseline comparison is identical default-mode throughput: Balanced V2 delivered 73% more frame swaps with 14% lower CPU cost per delivered frame while rendering substantially more geometry.

The actual visible full dashboard in Balanced mode measured over five seconds at 42.62% of one logical CPU core (approximately 3.55% of total 12-thread capacity), 270.07 MiB working set, and 241.32 MiB private memory.

Captured comparisons:

- `artifacts/visual_v2_before.png` — original monolithic orb.
- `artifacts/visual_v2_prototype.png` — selected layered renderer.

## Implemented renderer

- Bright multi-layer energy nucleus with independent pulse.
- Three independently rotating spherical circuit shells with different apparent latitude compression, density, tint, opacity, axes, and direction.
- Hundreds of cached circuit fragments per shell; High mode exceeds one thousand authored procedural details across shells, filaments, rings, and particles.
- Sparse perspective orbital rings, 84 curved radial filaments, foreground/background fragments, and dark negative space.
- Idle, listening, thinking, speaking, tool, approval, and error palettes remain driven by real application state. Microphone mute remains a separate control and no longer desaturates unrelated processing.
- Low/Balanced/High quality controls adjust shell detail and particles. Reduced motion freezes continuous rotations and nucleus pulsing while retaining the complete static structure.

## Dashboard refinements

- Telemetry includes 32-sample sparklines without increasing the existing 1.5-second poll rate.
- Eight activity categories now surround the core. Only backend audit/memory/network events create short-lived active states; inactive nodes explicitly remain idle and expandable.
- Updated near-black, amber, gold, bronze, crimson, cyan, and muted-gray tokens.
- Floating orb reuses the exact renderer, quality setting, reduced-motion state, 350 ms materialization, and 8-second follow-up behavior.

## Security and compatibility

No React, WebEngine, JavaScript bridge, HTTP server, external assets, remote scripts, or new dependency was introduced. QML still has no direct execution capability. The Python dispatcher remains the only tool boundary; approval, Gemini, memory, conversation, and CLI behavior are unchanged.

## Known visual gap

The golden reference images requested by the brief were not present in the attachment directory. V2 is substantially more dimensional and complex than V1, but its outer orbital structures remain intentionally geometric and cleaner than a high-end offline-rendered cinematic asset. True volumetric bloom, occluding 3D meshes, and physically lit depth would require the Qt Quick 3D/shader path or a secured WebEngine renderer in a future phase.
