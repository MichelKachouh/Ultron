"""Native GPU motion/energy/pause checks, separate from the unit test process."""
import json
import os
from pathlib import Path

import numpy as np
from PySide6.QtCore import QObject, QTimer, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow

ROOT=Path(__file__).resolve().parents[1]


def main():
    os.environ.update(QSG_RHI_BACKEND="d3d11",QT_D3D_ADAPTER_INDEX="1",QT_ENABLE_HIGHDPI_SCALING="0")
    messages=[]
    qInstallMessageHandler(lambda kind,context,message: messages.append(message))
    app=QGuiApplication([])
    engine=QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(ROOT/"ui/qml/prototypes/LiveCorePrototype.qml")))
    if not engine.rootObjects():
        raise RuntimeError(messages)
    window=engine.rootObjects()[0]
    orb=window.findChild(QObject,"orb")
    reactor=window.findChild(QObject,"liveReactor")
    orb.setProperty("externalClock",0)
    out=ROOT/"artifacts/live_core"
    out.mkdir(parents=True,exist_ok=True)
    clock=0
    results={}
    failures=[]

    def advance(seconds):
        nonlocal clock
        for _ in range(round(seconds*60)):
            clock+=1/60
            orb.setProperty("externalClock",clock)

    def snapshot(name):
        image=window.grabWindow().convertToFormat(QImage.Format.Format_RGBA8888)
        image.save(str(out/f"{name}.png"))
        # Interior crop excludes shell edges and all labels.
        return np.frombuffer(image.bits(),dtype=np.uint8).reshape(image.height(),image.width(),4)[210:510,210:510,:3].copy()

    def state():
        return [orb.property(key) for key in ("turn","innerAngle","reactorAngle","energyClock")]

    def verify():
        try:
            orb.setProperty("lockShell",True)
            before=state(); first=snapshot("held_start")
            advance(3)
            second=snapshot("held_after_3s"); after=state()
            change=float(np.abs(first.astype(float)-second.astype(float)).mean())
            assert after[0]==before[0] and abs(after[1]-before[1])>60 and abs(after[2]-before[2])>100
            assert change>5, change
            results["shell_held"]=dict(before=before,after=after,interior_mean_pixel_change=change)
            orb.setProperty("lockShell",False)
            advance(18)
            assert abs(orb.property("turn")-360)<.01
            snapshot("full_rotation")
            results["full_rotation_degrees"]=orb.property("turn")
            orb.setProperty("lockGeometry",True)
            first=snapshot("energy_start"); before=state()
            advance(1)
            second=snapshot("energy_after_1s"); after=state()
            change=float(np.abs(first.astype(float)-second.astype(float)).mean())
            assert before[:3]==after[:3] and change>1
            results["energy_only"]=dict(before=before,after=after,interior_mean_pixel_change=change)
            orb.setProperty("lockGeometry",False)
            rates={}
            for name in ("idle","thinking","listening","speaking"):
                orb.setProperty("coreState",name)
                before=state(); advance(1); after=state()
                rates[name]=[round(b-a,3) for a,b in zip(before,after)]
            assert len({tuple(v) for v in rates.values()})==4
            results["state_rates_degrees_per_second_and_energy"]=rates
            orb.setProperty("audioAvailable",True)
            orb.setProperty("speechLevel",0)
            a=reactor.property("pulse")
            orb.setProperty("speechLevel",.8)
            b=reactor.property("pulse")
            assert b-a>.3
            orb.setProperty("audioAvailable",False)
            assert abs(reactor.property("pulse")-a)<.001
            results["audio_drive"]=dict(silent_scale=a,active_scale=b,unavailable_scale=reactor.property("pulse"))
            orb.setProperty("reducedMotion",True)
            before=state();advance(1);assert before==state()
            orb.setProperty("reducedMotion",False)
            orb.setProperty("coreState","muted")
            before=state();advance(1);after=state()
            assert 0 < after[0]-before[0] < 10
            results["reduced_motion_freezes_muted_keeps_slow_motion"]=True
            assert not any("failed" in message.lower() or message.startswith("file:") for message in messages),messages
            results["qml_messages"]=messages
        except Exception as exc:
            failures.append(repr(exc))
        finally:
            results["failures"]=failures
            (out/"motion_checks.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
            print(json.dumps(results,indent=2),flush=True)
            app.quit()

    QTimer.singleShot(2000,verify)
    app.exec()
    return 1 if failures else 0


if __name__=="__main__":raise SystemExit(main())
