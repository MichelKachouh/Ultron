"""Run reproducible native Quick 3D ablations without touching production UI."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QML = ROOT / "ui/qml/prototypes/Quick3DOrbPrototype.qml"
BENCH = ROOT / "ui/benchmark_orb.py"
VARIANTS = {
    "baseline": ([], {}),
    "no_ao": (["--set", "disableAo=true"], {}),
    "no_msaa": (["--set", "disableMsaa=true"], {}),
    "no_ao_no_msaa": (["--set", "disableAo=true", "--set", "disableMsaa=true"], {}),
    "low_count": (["--set", "frameOverride=48", "--set", "structureOverride=22",
                   "--set", "fragmentOverride=60"], {}),
    "nucleus_only": (["--set", "frameOverride=0", "--set", "structureOverride=0",
                      "--set", "fragmentOverride=0"], {}),
    "static": (["--set", "enableAnimation=false"], {}),
    "opengl": ([], {"QSG_RHI_BACKEND": "opengl"}),
    "instanced": ([], {}),
    "instanced_no_ao": (["--set", "disableAo=true"], {}),
    "nvidia": ([], {"QT_D3D_ADAPTER_INDEX": "1"}),
    "instanced_nvidia": ([], {"QT_D3D_ADAPTER_INDEX": "1"}),
    "v31": ([], {}),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("variants", nargs="*", choices=VARIANTS, default=list(VARIANTS))
    parser.add_argument("--seconds", type=float, default=8)
    parser.add_argument("--warmup", type=float, default=2)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--output", default="artifacts/quick3d_profile.json")
    args = parser.parse_args()
    records = []
    for variant in args.variants:
        flags, env_changes = VARIANTS[variant]
        for repetition in range(args.repeats):
            scene = QML.with_name("Quick3DOrbInstanced.qml") if variant.startswith("instanced") else QML.with_name("HolographicCoreV31Prototype.qml") if variant == "v31" else QML
            command = [sys.executable, str(BENCH), str(scene), "--seconds", str(args.seconds),
                       "--warmup", str(args.warmup), "--graphics-info", *flags]
            environment = os.environ.copy()
            for key in ("QT_QPA_PLATFORM", "QSG_RHI_BACKEND", "QT_D3D_ADAPTER_INDEX",
                        "QSG_RHI_PREFER_SOFTWARE_RENDERER", "QT_QUICK_BACKEND"):
                environment.pop(key, None)
            environment["QSG_RHI_BACKEND"] = "d3d11"
            environment.update(env_changes)
            completed = subprocess.run(command, cwd=ROOT, env=environment,
                                       text=True, capture_output=True,
                                       timeout=args.seconds+args.warmup+25)
            values = {}
            for line in completed.stdout.splitlines():
                if "=" in line and not line.startswith("qt_log="):
                    key, value = line.split("=", 1)
                    values[key] = value
            record = {"variant": variant, "repetition": repetition+1,
                      "requested_seconds": args.seconds, "warmup_seconds": args.warmup,
                      "returncode": completed.returncode, "metrics": values,
                      "graphics_log": [line[7:] for line in completed.stdout.splitlines() if line.startswith("qt_log=")],
                      "stderr": completed.stderr[-2000:]}
            records.append(record)
            print(json.dumps({"variant": variant, "repetition": repetition+1,
                              "returncode": completed.returncode, "metrics": values}), flush=True)
    target = ROOT / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(records, indent=2), encoding="utf-8")
    return 0 if all(r["returncode"] == 0 for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
