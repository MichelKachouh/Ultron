# Live holographic core — standalone motion evaluation

## Decision

The standalone prototype now animates actual circuitry and mechanical geometry,
with independent shell, machinery and reactor motion, changing occlusion, and
traveling energy. **V3.1 remains the active dashboard renderer.** No backend,
dispatcher, approval, voice-controller or dashboard changes are included.

Motion and target-laptop performance pass this prototype evaluation. Visual
parity does not: the prototype is recognizably golden and mechanically dense,
but V3.1 still has a richer, more continuous translucent shell. The new version
has more exposed angular traces, hard opaque panels and a smaller dense central
volume. It must not be presented as a reference-faithful replacement yet.

## Review the result

- [Side-by-side video](artifacts/live_core/ultron_live_motion.mp4)
- [Capture timeline](artifacts/live_core/video_capture.json)
- [Native motion checks](artifacts/live_core/motion_checks.json)
- [Matched benchmark records](artifacts/live_core/benchmark.json)
- [Real audio playback check](artifacts/live_core/audio_playback_checks.json)
- Regression output for this run was not kept: the saved log only recorded a failed run ("Access was denied"), so it was removed. Current status: `.venv\Scripts\python.exe -m unittest discover` (120 tests) and `npm test` in `desktop/`.

The video uses equal 640×640 logical viewports. The left side is the unmodified
V3.1 component, including its existing subtle animation. The right side uses
depth-tested geometry throughout; no sphere bitmap or image overlay is used.

| Video time | Demonstration |
|---|---|
| 0–6 s | Outer shell held fixed; internal machinery and reactor keep moving |
| 6–24 s | Full 360° shell rotation; internal layers continue independently |
| 24–32 s | Thinking: faster counter-rotation and energy traversal |
| 32–40 s | Listening: slow shell, rocking machinery, inward energy, nucleus breathing |
| 40–54 s | Speaking: actual Windows TTS samples drive nucleus expansion and illumination |
| 54–58 s | Muted: gray, motion and energy flow stop |

This is a **fixed-timestep native framebuffer recording**, encoded at 30 FPS,
not a recording-speed benchmark. Every frame is rendered by Qt; no frames are
interpolated. Capture and encoding run separately from real-time measurements.
The old V3.1 render-thread animation follows capture wall time; its extremely
small movement is therefore not an exact simulation-time comparison. Do not
infer native FPS or CPU from the exported video.

## Implementation

`generate_live_core.py` partitions the existing seeded V4/V3.1-derived components
into three spatial volumes, retaining every component. Balanced has 13,493
cube instances. Six static instance tables share two custom materials; one
small sphere supplies the central energy source. No per-frame geometry rebuild
or Python animation callback runs in the native preview/benchmark.

`LiveHolographicCore.qml` advances three transforms using Qt `FrameAnimation`.
Machinery also rocks and moves along the depth axis. GPU material phases move
bright packets across real paths and etched panels. Dark panel faces remain
opaque to create real occlusion. The initial material-data attribute was fixed
to Qt's documented `custom`; `customData` is silently ignored by FileInstancing.
Illumination was adjusted after viewing captures, because squaring the dark
instance levels hid most inherited circuitry.

| State | Shell °/s | Inner °/s relative to shell | Reactor °/s | Other movement |
|---|---:|---:|---:|---|
| Idle | 20 | −24 | 48 | Slow depth excursion and reactor breathing |
| Thinking | 26 | −64 | 125 | Faster energy flow and counter-rotation |
| Listening | 8 | 0 | 15 | Faster rocking, larger breathing, inward energy |
| Speaking | 14 | −38 | 65 | Actual audio level expands the nucleus and shifts the interior |
| Muted | 0 | 0 | 0 | Energy phase freezes |

The prototype retains the `coreState`, `quality`, and `reducedMotion` inputs.
It adds optional `speechLevel` (0–1) and `audioAvailable`. Without audio, speaking
still has its own motion pattern but **does not fabricate an audio envelope**.
Gold is retained in every active state so motion can be judged independently
of color. Reduced motion freezes geometry and energy clocks.

`live_audio.py` measures RMS from actual mono PCM16 samples in 20 ms windows.
The interactive preview reads the corresponding envelope at the media player's
actual playback position and resets it when playback stops. The video aligns
the same WAV and envelope at 40 s. Windows TTS generated a 12.995 s sample;
Qt playback advanced, produced a nonzero meter, and stopped/reset on interruption.
This verifies the playback/meter path, not subjective speaker audibility or
lip synchronization. The existing SAPI backend does not expose PCM activity to
QML; connecting live production speech would require a separately reviewed
interface change and is deliberately not part of this prototype.

## Laptop measurements

Hardware: i7-1355U, 12 logical CPUs, approximately 15.65 GiB usable RAM,
NVIDIA GeForce MX570 A. Python 3.13.15, PySide6/Qt 6.12.0, native D3D11.
Adapter selection and hardware rendering are recorded in the Qt logs.

Sequential, interleaved V3.1/live runs, two repetitions per active state; 3 s
warmup and approximately 8 s measurement each. Both windows were 720×720 with
verified DPR 1.0 (720×720 physical pixels). Test-only DPI scaling is disabled
to prevent monitor-dependent resolution changes. Both use Balanced quality
and the same D3D11 adapter/vsync settings. The live renderer additionally uses
High MSAA, AO, ACES tone mapping and bloom, which have no direct 2D counterpart.
Counters, framebuffer readback and video encoding are disabled in timing runs.
Speaking uses a constant 0.6 input as a repeatable load; the separate audio
verification/video uses real varying PCM levels.

| State | V3.1 process CPU | Live process CPU | Live FPS | Live RSS MiB |
|---|---:|---:|---:|---:|
| Idle | 14.3–21.7% | 28.9–30.3% | 60.29–60.37 | 164.9–170.0 |
| Thinking | 18.9–19.3% | 31.6–33.8% | 60.28–60.35 | 165.2–168.9 |
| Listening | 16.4–18.1% | 29.1–35.7% | 60.31–60.33 | 165.7–169.9 |
| Speaking | 16.4% | 30.5–36.7% | 60.28–60.37 | 165.8–169.1 |

CPU is psutil's process measure: **100% equals one logical CPU**. It is not
Task Manager's whole-machine percentage. The live range is approximately
2.4–3.1% when divided by 12 logical CPUs. This is higher than the earlier sparse
17-draw-call prototype; those older 17–19% figures do not describe this scene.
Live p95 frame intervals were 18.01–18.38 ms. FPS is based on `frameSwapped`,
not unique displayed content; V3.1's callbacks arrive in short/long bursts.

A separate instrumented run reports **30 draw calls**, 179,048 mesh bytes,
60.18 FPS, and 35.1% CPU. Render/sync counters are instantaneous snapshots,
not averages. Holding all geometry still while retaining energy animation
gave 60.28 FPS / 35.9% CPU: there is no evidence that these three moving
transforms are the dominant cost. This is a short-run benchmark, not a battery,
thermal-soak, integrated-dashboard, or long-session stability result.

## Verification

- Full suite: **106 passed, 0 failed** (101 existing + 5 new tests).
- Native QML loaded and rendered without QML/shader errors.
- Fixed shell: inner −72°, reactor +144° after 3 s; center-crop mean pixel
  change 56.84/255. Corresponding captures were inspected for changing anatomy.
- Full rotation: 360° after 18 s with the shell released.
- Energy-only check: transforms unchanged; center-crop mean pixel change
  13.35/255 after 1 s. This supplements, rather than substitutes for, visual review.
- Four distinct measured state motion profiles; audio-driven scale increase;
  unavailable audio produces no audio deformation; reduced motion/mute freeze.
- Real Qt WAV playback: position advanced to 1,152 ms, peak meter 1.0, interruption
  stopped playback and reset the meter to zero, no media-player errors.
- Tests protect lossless seeded partitioning, supported XML attributes,
  deterministic output, PCM levels, silence, end-of-audio, and format rejection.

The first benchmark batch was discarded when DPR changed between windows.
Initial draft captures had weak circuitry illumination and were replaced.
The final encoded video is reviewed using decoded frames, not only pre-encode
screenshots. Remaining acceptance work is visual fidelity, production audio
interface review, and longer integrated performance verification. Do not switch
the active renderer based on passing tests alone.

## Run locally

From the repository's PowerShell terminal:

```powershell
.\.venv\Scripts\python.exe ui\preview_live_core.py
```

Keys: **1** idle, **2** thinking, **3** listening, **4** speaking, **5** mute;
**Space** holds/releases only the shell. Close the window to exit.

Optional real audio sample and playback:

```powershell
powershell -NoProfile -File ui\create_live_tts_sample.ps1
.\.venv\Scripts\python.exe ui\preview_live_core.py --audio artifacts\live_core\tts_motion.wav
```

Press **4** to replay; any other state interrupts. WAV files remain ignored by
Git; the committed video includes the synthesized speech. The preview requires
the existing Quick 3D environment (`requirements-quick3d.txt`), no framework
migration. `--adapter 0` selects Intel on this laptop; adapter indices may
differ on other machines.

Reproduce verification/capture (run sequentially):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m pip install -r ui\requirements-capture.txt
.\.venv\Scripts\python.exe ui\verify_live_motion.py
.\.venv\Scripts\python.exe ui\preview_live_core.py --audio artifacts\live_core\tts_motion.wav --verify-audio
.\.venv\Scripts\python.exe ui\verify_live_core.py
.\.venv\Scripts\python.exe ui\record_live_core.py --audio artifacts\live_core\tts_motion.wav
```

The optional FFmpeg wheel is only needed for video capture. The native motion
verification uses the NumPy dependency already installed in this environment.

Qt references: [FileInstancing XML](https://doc.qt.io/qt-6/qml-qtquick3d-fileinstancing.html),
[FrameAnimation](https://doc.qt.io/qt-6/qml-qtquick-frameanimation.html),
[test-only DPI controls](https://doc.qt.io/qt-6.12/highdpi.html).
