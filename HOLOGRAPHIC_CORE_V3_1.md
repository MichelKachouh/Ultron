# Holographic Core V3.1

## Reference comparison

The user supplied `artifacts/visual_v3_reference.jpg`. Its key visual traits are a broken spherical silhouette, large asymmetric assemblies, deep dark gaps, foreground and background circuitry, concentrated golden light, and an intricate central nucleus. V3 used randomly distributed projected line work and read as a flat wireframe. The V3.1 idle and native dashboard captures show a denser volume with overlapping machinery, rectangular plates, stronger nucleus, selective bright points, and irregular detached pieces. V3.1 is substantially closer in a paused frame.

The reference also has finer photographic scattering and spatial ambiguity that the present asset cannot reproduce at every zoom level. The V3.1 composition remains broadly circular and its true rotation range is limited because its main volume is a pre-rendered image.

## Architecture

The installed runtime includes `PySide6_Essentials==6.12.0` but no Qt Quick 3D module. V3.1 stays in Qt Quick. A new original transparent volumetric orb asset was generated with the user image as visual reference, then incorporated as `ui/qml/assets/v31/volumetric_master.png`. It is not an extracted movie frame or a downloaded 3D model. `ui/prepare_holographic_core_v31.py` creates Low (600 px), Balanced (900 px), and High (1254 px) copies, plus thinking, speaking, muted, and approval colors. It preserves transparent edges and luminance during recoloring. The gold idle, darker mixed thinking, crimson speaking, and gray muted variants were inspected as real QML captures.

`ui/generate_holographic_core_v31.py` generates a seeded independent circuit overlay with seed `7189301`. The overlay has restrained opacity and counter-rotation. QML crossfades state textures over 420 ms and slowly rocks the volume by 2.2 degrees over 48 seconds. Reduced motion and invisibility stop the animations. The existing `HolographicCore.qml` public properties remain unchanged, so both dashboard and floating orb use V3.1 without backend changes. The floating orb continues to use Low quality and its existing summon/dismiss behavior.

The microphone mute flag remains separate from the AI state. The existing microphone control turns gray when muted; it does not falsely interrupt a speaking or thinking state. The V3.1 core also supports an explicit gray `muted` visual state for future use. No audio amplitude is simulated.

The base image is a cached texture, not live 3D geometry. Its apparent volume and occlusion are baked into the art. Independent layers add subtle movement, but a full turn would reveal the same face. True 3D parallax requires Qt Quick 3D and authored geometry; that is a later architectural change with a new dependency and performance budget.

## Reproduction

```powershell
.\.venv\Scripts\python.exe ui\generate_holographic_core_v31.py
.\.venv\Scripts\python.exe ui\prepare_holographic_core_v31.py
.\.venv\Scripts\python.exe ui_main.py
```

The master asset is retained because its artistic generation is not deterministic. Preset and state assets, the circuit overlay, and the QML composition are reproducible from the committed sources.

## Captured visual review

- Supplied reference: `artifacts/visual_v3_reference.jpg`
- Prior V3: `artifacts/visual_v3_idle.png`
- V3.1 standalone idle: `artifacts/visual_v31_prototype.png`
- V3.1 thinking, speaking, muted: `artifacts/visual_v31_thinking.png`, `visual_v31_speaking.png`, `visual_v31_muted.png`
- Full native Windows dashboard: `artifacts/visual_v31_dashboard_native.png`

The native capture was inspected. The unchanged three-column layout, activity nodes, telemetry, history, log, and conversation panel remained visible. An offscreen dashboard capture is also included for comparison, but its font rendering is incomplete on this machine.

## Performance and validation

Standalone 720×720 QML scene, Balanced, offscreen platform: idle 181.06 frame swaps/s, 5.32 ms median and 10.27 ms p95 frame intervals, 63.20% process CPU, 63.27 MiB RSS. Thinking and speaking remained above 170 swaps/s in short offscreen runs. Low idle measured 175.81 swaps/s and 61.20 MiB RSS; High idle measured 180.93 swaps/s and 65.84 MiB RSS. These offscreen numbers are useful for comparing variants, but they do not establish native GPU frame rate.

A 10-second **native Windows full-dashboard** Balanced run measured 56.48 frame swaps/s, 5.09 ms median and 31.46 ms p95 inter-swap intervals, 32.50% process CPU, and 249.47 MiB RSS. This is near the 60 FPS target and above the 30 FPS fallback on the test machine, but the p95 interval shows occasional slower frames. Measurements include dashboard telemetry and UI. They do not establish performance on every MX570A driver or power mode.

The final unit suite and QML startup were checked before commit. No remote push was made.
