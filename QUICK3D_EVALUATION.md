# Qt Quick 3D evaluation

## Compatibility and module loading

The application venv uses Python 3.13.15, Windows x64, `PySide6_Essentials==6.12.0`, and `shiboken6==6.12.0`. `PySide6_Addons==6.12.0` has a `cp310-abi3-win_amd64` wheel compatible with this interpreter. The optional add-on was installed into the project venv with `pip install --no-deps PySide6_Addons==6.12.0`; `pip check` found no broken requirements. `import PySide6.QtQuick3D` succeeded. The standalone `Quick3DOrbPrototype.qml` imported `QtQuick3D`, created a `View3D`, and rendered native Windows screenshots without QML load errors.

The base `requirements.txt` remains unchanged. A new `requirements-quick3d.txt` pins the optional add-on. The production dashboard still loads `HolographicCoreV31.qml` and does not import Qt Quick 3D. A fresh base install therefore keeps the approved V3.1 renderer without installing the add-on.

Package and API references: [PySide6 Addons 6.12.0](https://pypi.org/project/PySide6-Addons/6.12.0/), [Qt Quick 3D 6.12](https://doc.qt.io/qt-6.12/qtquick3d-index.html), [Repeater3D](https://doc.qt.io/qt-6/qml-qtquick3d-repeater3d.html).

## Standalone prototype

`ui/qml/prototypes/Quick3DOrbPrototype.qml` uses actual 3D `Model` meshes, PBR emissive materials, a perspective camera, lights, broken spatial frames, asymmetric structures, inner fragments, and a central nucleus. Parent rotation changes which parts obscure others. Screenshots at yaw 0° and 90° show different occlusion. Low/Balanced/High change the number of structures and fragments. The `reducedMotion` property freezes rotation.

Run it after installing the optional requirement:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-quick3d.txt
.\.venv\Scripts\python.exe ui\benchmark_orb.py ui\qml\prototypes\Quick3DOrbPrototype.qml --seconds 10 --screenshot artifacts\quick3d_orb_prototype.png
```

The frozen angle comparison uses `--turn 0` and `--turn 90`. A frozen scene produces almost no `frameSwapped` events, so those runs demonstrate occlusion only and are excluded from animation performance results.

## Visual decision

The inspected native captures are `artifacts/quick3d_orb_prototype.png`, `quick3d_angle_0.png`, `quick3d_angle_90.png`, and the matched `v31_comparison_native.png`. The 3D prototype demonstrates true spatial rotation and occlusion. Its simple primitive meshes have sparse circuitry, a flat nucleus, weak selective glow, and little of V3.1's dark mechanical density. V3.1 is clearly stronger in a static comparison. **The production renderer remains V3.1.** A later 3D candidate needs authored or batched geometry and carefully designed materials before reconsideration.

## Native performance comparison

Same 720×720 standalone window, native Windows renderer, 10-second animation, Balanced preset on this machine:

| Renderer | Frame swaps/s | Median interval | P95 interval | Process CPU | RSS |
|---|---:|---:|---:|---:|---:|
| Quick 3D prototype | 57.37 | 16.61 ms | 18.78 ms | 95.30% | 223.09 MiB |
| Approved V3.1 | 59.45 | 2.38 ms | 32.82 ms | 13.80% | 131.39 MiB |

Frame swaps are an imperfect measure of experienced smoothness; the two renderers schedule frames differently. The prototype uses much more CPU and memory for a visually inferior result. The 3D runtime added approximately 40.5 MB of downloaded wheel data to the optional environment, and its packaging and license obligations would need review before production adoption.

The existing unit suite passed 50 tests. The unchanged native dashboard was loaded and captured as `artifacts/quick3d_fallback_dashboard.png`. No backend files or production QML layout were modified. No remote push was made.
