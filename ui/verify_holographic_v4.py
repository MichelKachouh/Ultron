"""Sequential native V4/V3.1 captures and matched laptop measurements."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--captures", action="store_true")
    parser.add_argument("--stats", action="store_true", help="Enable extra Qt counters; separate from normal timing runs")
    parser.add_argument("--output-dir", default="artifacts", help="Keep each evaluation's evidence separate")
    args = parser.parse_args()
    environment = os.environ.copy()
    for key in ("QT_QPA_PLATFORM", "QT_D3D_ADAPTER_INDEX", "QSG_RHI_PREFER_SOFTWARE_RENDERER", "QT_QUICK_BACKEND"):
        environment.pop(key, None)
    environment.update(QSG_RHI_BACKEND="d3d11", QT_SCALE_FACTOR="1", QT_SCREEN_SCALE_FACTORS="1")
    records = []
    output = ROOT / args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    viewport = None
    jobs = []
    if args.captures:
        for renderer in ("v4", "v31"):
            for angle in (0,45,90):
                jobs.append((renderer, "idle", angle, "Balanced", 0, 1))
        for state in ("thinking", "speaking", "muted", "approval"):
            jobs.append(("v4", state, 0, "Balanced", 0, 1))
        for quality in ("Low", "High"):
            jobs.append(("v4", "idle", 0, quality, 0, 1))
    else:
        # Interleave comparisons, avoiding concurrent renderers competing for GPU.
        for repeat in (1,2):
            for adapter in (0,1):
                for renderer in ("v31", "v4"):
                    jobs.append((renderer, "idle", None, "Balanced", adapter, repeat))
    for renderer, state, angle, quality, adapter, repeat in jobs:
        scene = "HolographicCoreV4Prototype.qml" if renderer == "v4" else "V31Comparison.qml"
        command = [sys.executable, str(ROOT/"ui/benchmark_orb.py"), str(ROOT/"ui/qml/prototypes"/scene),
                   "--seconds", "2" if args.captures else "8", "--warmup", "2", "--graphics-info",
                   "--quality", quality, "--state", state]
        if renderer == "v4" and (args.captures or args.stats):
            command += ["--set", "collectStats=true"]
        if angle is not None:
            command += ["--turn", str(angle), "--screenshot", str(output/f"{renderer}_{state}_{quality.lower()}_{angle}.png")]
        environment["QT_D3D_ADAPTER_INDEX"] = str(adapter)
        run = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True, timeout=45)
        metrics = dict(line.split("=",1) for line in run.stdout.splitlines() if "=" in line and not line.startswith("qt_log="))
        current_viewport = (metrics.get("window_size"), metrics.get("device_pixel_ratio"))
        if viewport is None:
            viewport = current_viewport
        if current_viewport != viewport or current_viewport[0] != "720x720":
            raise RuntimeError("Window size or DPI changed during comparison; repeat the suite")
        record = dict(renderer=renderer,state=state,angle=angle,quality=quality,adapter=adapter,repeat=repeat,
                      returncode=run.returncode,stdout=run.stdout,stderr=run.stderr)
        records.append(record)
        print(json.dumps(record), flush=True)
        failures = ("failed to load", "failed to compile", "failed to build", "shader compilation failed")
        if run.returncode or any(message in run.stdout.lower() for message in failures) or "qt_log=file:" in run.stdout:
            raise RuntimeError("Scene verification failed")
        if not args.captures and (float(metrics.get("fps",0)) < 1 or metrics.get("window_exposed") != "True"):
            raise RuntimeError("Animated benchmark was not rendering visibly")
    target = output / ("v4_captures.json" if args.captures else "v4_instrumented.json" if args.stats else "v4_benchmark.json")
    target.write_text(json.dumps(records,indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
