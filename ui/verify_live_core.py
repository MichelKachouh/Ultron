"""Sequential, matched-size real-time measurements; run separately from capture."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    out = ROOT/"artifacts/live_core"
    out.mkdir(parents=True,exist_ok=True)
    env = os.environ.copy()
    for key in ("QT_QPA_PLATFORM","QSG_RHI_PREFER_SOFTWARE_RENDERER","QT_QUICK_BACKEND"):
        env.pop(key,None)
    # Test-only DPI override makes framebuffer size identical across monitors.
    env.update(QSG_RHI_BACKEND="d3d11",QT_D3D_ADAPTER_INDEX="1",QT_SCALE_FACTOR="1",QT_SCREEN_SCALE_FACTORS="1",QT_ENABLE_HIGHDPI_SCALING="0")
    records=[]
    jobs=[]
    for repeat in (1,2):
        for state in ("idle","thinking","listening","speaking"):
            for renderer in ("baseline","live"):
                jobs.append((renderer,state,repeat,[]))
    jobs += [("live","idle",1,["--set","collectStats=true"]),
             ("live","idle",1,["--set","lockGeometry=true"])]
    viewport=None
    for renderer,state,repeat,extra in jobs:
        scene="HolographicCoreV31Prototype.qml" if renderer=="baseline" else "LiveCorePrototype.qml"
        command=[sys.executable,str(ROOT/"ui/benchmark_orb.py"),str(ROOT/"ui/qml/prototypes"/scene),
                 "--warmup","3","--seconds","8","--state",state,"--quality","Balanced","--graphics-info",*extra]
        if renderer=="live" and state=="speaking":
            command += ["--set","audioAvailable=true","--set","speechLevel=0.6"]
        run=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,text=True,timeout=40)
        metrics=dict(line.split("=",1) for line in run.stdout.splitlines() if "=" in line and not line.startswith("qt_log="))
        current=(metrics.get("window_size"),metrics.get("device_pixel_ratio"))
        viewport=viewport or current
        if current!=viewport or current[0]!="720x720" or metrics.get("window_exposed")!="True":
            raise RuntimeError(f"Invalid or inconsistent benchmark viewport: {current}, expected {viewport}\n{run.stdout}")
        if run.returncode or "qt_log=file:" in run.stdout or "failed to" in run.stdout.lower():
            raise RuntimeError(run.stdout+run.stderr)
        record=dict(renderer=renderer,state=state,repeat=repeat,extra=extra,metrics=metrics,stdout=run.stdout,stderr=run.stderr)
        records.append(record)
        (out/"benchmark.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({key:value for key,value in record.items() if key not in ("stdout","stderr")}),flush=True)


if __name__=="__main__":main()
