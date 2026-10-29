# Holographic Core V3

## Reference analysis

The supplied image shows a roughly spherical but broken amber volume. Its outline has protruding arcs and detached circuitry. The interior is filled with fine, overlapping pathways, rectangular turns, short fragments, points, and incomplete circular mechanisms. The brightest region is a small off-axis nucleus; most other features are dim bronze or gold. Transparent foreground and background structures create depth. This is much denser and less orderly than the V2 globe.

## Graphics decision

Qt Quick 3D is a good long-term route for true depth, but the installed `PySide6_Essentials==6.12.0` does not include `QtQuick3D` or its QML module. Adding `PySide6_Addons` would change the project's runtime and packaging requirements. The V3 implementation therefore constructs original 3D coordinates offline, projects them with perspective into transparent Qt-painted textures, and composites three independently animated layers in Qt Quick. It avoids per-frame geometry rebuilding and adds no dependency. The source geometry, seed, and parameters are in `ui/generate_holographic_core.py`.

This is a 2.5D projection of 3D geometry, not actual volumetric 3D. It cannot reproduce motion parallax, occlusion, or cinematic bloom as faithfully as a true 3D renderer. A later Qt Quick 3D prototype should be measured on the target GPU before changing the runtime.

## Construction

- Seed: `318241`, with per-layer offsets of `7919`.
- Canvas: 1200×1200 transparent pixels; projected radius 470 pixels.
- Three batches: dense inner network, mid-sphere mechanisms, irregular outer fragments.
- Geometry includes tangent circuit paths, right-angle turns, radial links, point clusters, short arcs, and broken mechanical orbits. Layer 0 has a brighter off-axis nucleus. Layer 2 has protrusions beyond the main radius.
- Low/Balanced/High regenerate at densities `0.42 / 1.0 / 1.55`. Idle, thinking, speaking, and approval are generated as separate color variants. The generated PNGs are source assets; regenerate with `./.venv/Scripts/python.exe ui/generate_holographic_core.py`.
- QML rotates rear and middle layers by only a few degrees over 34–42 seconds and subtly pulses the nucleus. Idle and state textures crossfade over 350 ms. Reduced motion and hidden visibility stop those animations. There is no fabricated backend activity or fake audio amplitude.
- The existing `HolographicCore.qml` interface remains unchanged. Dashboard and floating orb use the same V3 component; the smaller floating orb uses Low density. Backend and approval logic are untouched. Listening retains gold because real audio amplitude is not available.

## Visual review

The captured files are `artifacts/visual_v3_reference.jpg`, `visual_v2_prototype.png`, `visual_v3_idle.png`, `visual_v3_thinking.png`, `visual_v3_speaking.png`, and `visual_v3_dashboard.png`. All V3 captures come from a running QML window using the offscreen Qt platform. The dashboard capture has missing font glyphs in that offscreen environment; the orb itself rendered. Run the native application for final on-screen inspection.

Compared with V2, V3 has much higher fine-line density, a less regular edge, and circuitry throughout the interior. Compared with the reference, its form is still too uniformly round and lacks the reference's large asymmetric structural clusters, glow bloom, and true volumetric depth. It is a closer original reconstruction, but not a film-quality match.

## Measurements and tests

Offscreen 720×720 standalone QML scene, 3-second run on this machine. Frame timing is measured from `frameSwapped`; it does not prove sustained native-window GPU frame rate. CPU is process utilization and may exceed 100% on a multicore system.

| Preset/state | Swaps/s | Median interval | P95 interval | Process CPU | RSS |
|---|---:|---:|---:|---:|---:|
| Balanced idle | 172.01 | — | — | 83.20% | 69.32 MiB |
| Balanced thinking | 134.89 | 5.94 ms | 18.11 ms | 146.80% | 88.23 MiB |
| Balanced speaking | 113.22 | 6.15 ms | 22.96 ms | 153.70% | 87.87 MiB |
| Low idle | 170.11 | 5.30 ms | 12.35 ms | 80.30% | 70.69 MiB |
| High idle | 175.67 | 5.21 ms | 12.07 ms | 79.30% | 71.04 MiB |

The similar performance across presets is expected because each uses three pre-rendered textures; higher presets mainly cost disk space and initial texture upload. State crossfades use six textures and cost more CPU and memory in this software-rendered offscreen test. The 36 assets total about 34.6 MB. The full dashboard was loaded and captured successfully. `python -m unittest -q` passed all 50 tests present in the workspace at final validation.

## Run

```powershell
.\.venv\Scripts\python.exe ui\generate_holographic_core.py
.\.venv\Scripts\python.exe ui_main.py
```

No third-party or proprietary model was used. No remote push was made.
