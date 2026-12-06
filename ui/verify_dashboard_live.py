"""Exercise ui_main.py and real dashboard/controller with isolated user data.

Demo states are injected at the controller boundary; TTS runs for real. Never
calls Gemini or grants tool approvals. Benchmark and recording are separate.
"""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import traceback
from unittest.mock import patch

import psutil
from PySide6.QtCore import QObject, QSettings, QTimer, Qt, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtQuick import QQuickWindow

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ui.controller import DashboardController
from ui.storage import ConversationStore


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=["benchmark","record","smoke"],default="smoke")
    parser.add_argument("--renderer",choices=["Live 3D","V3.1"],default="Live 3D")
    parser.add_argument("--state",choices=["idle","muted","thinking","speaking"],default="idle")
    parser.add_argument("--seconds",type=float,default=12)
    parser.add_argument("--width",type=int,default=1500)
    parser.add_argument("--height",type=int,default=900)
    parser.add_argument("--stats",action="store_true")
    parser.add_argument("--output",type=Path,default=ROOT/"artifacts/dashboard_live")
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    os.environ.update(QT_ENABLE_HIGHDPI_SCALING="0",QSG_RHI_BACKEND="d3d11",QSG_INFO="1")
    messages=[]
    qInstallMessageHandler(lambda kind,context,message:messages.append(message))
    result={"mode":args.mode,"renderer":args.renderer,"state":args.state,
            "fixture":"Actual ui_main.py/Main.qml/controller; isolated chats/settings/memory; injected state events, real TTS; no network/tool execution"}
    errors=[]; refs=[]; frames=[]; observations=[]
    process=psutil.Process()
    started=None; video=None; encoded=0; peak=0.0
    window=controller=wrapper=None
    timers=[]

    def schedule(ms,callback):
        def guarded():
            try: callback()
            except Exception as exc:
                errors.append(repr(exc))
                print(f"Verification callback failed: {exc!r}",flush=True)
                traceback.print_exc()
                if finished:
                    QGuiApplication.instance().quit()
                else:
                    finish()
        QTimer.singleShot(ms,guarded)

    def find_item(root,name):
        # Repeater delegates are visual children, not QObject children, so findChild misses them.
        for child in root.childItems():
            if child.objectName()==name: return child
            found=find_item(child,name)
            if found is not None: return found
        return None

    def core(): return wrapper.property("renderedCore")

    def inspect(label):
        item=core()
        refs.append(item)
        assert item is not None,label
        assert item.property("coreState")==controller.state,(label,item.property("coreState"),controller.state)
        assert abs(wrapper.width()-wrapper.height())<1
        assert wrapper.width()>100 and wrapper.width()<=wrapper.parentItem().width()
        nodes=window.findChild(QObject,"activityNodes")
        for name in controller.activities:
            node=find_item(nodes,"activityNode_"+name)
            assert node is not None,name
            assert node.x()>=0 and node.x()+node.width()<=nodes.width()+1,(label,name,"horizontal clipping")
            assert node.y()>=0 and node.y()+node.height()<=nodes.height()+1,(label,name,"vertical clipping")
        observation=dict(label=label,state=controller.state,live=wrapper.property("live"),
            window=[window.width(),window.height()],core_size=[wrapper.width(),wrapper.height()],
            turn=item.property("turn"),inner=item.property("innerAngle"),activity=controller.speechActivity,
            color=item.property("goldColor").name() if wrapper.property("live") else None,
            nodes=nodes.property("activities"))
        observations.append(observation)
        assert window.grabWindow().save(str(args.output/f"{label}.png"))

    def choose_renderer(name):
        selector=window.findChild(QObject,"rendererSelector")
        index=0 if name=="Live 3D" else 1
        selector.setProperty("currentIndex",index)
        selector.activated.emit(index)
        assert controller.graphicsRenderer==name

    def frame():
        if started is not None: frames.append(time.perf_counter())

    def meter():
        nonlocal peak
        peak=max(peak,controller.speechActivity)

    def capture_video():
        nonlocal video,encoded
        if started is None:return
        try:
            elapsed=time.perf_counter()-started
            target=int(elapsed*15)+1
            if target<=encoded:return
            image=window.grabWindow()
            canvas=QImage(1500,900,QImage.Format.Format_RGBA8888)
            canvas.fill(Qt.GlobalColor.black)
            scaled=image.scaled(1500,900,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            painter=QPainter(canvas)
            painter.drawImage((1500-scaled.width())//2,(900-scaled.height())//2,scaled)
            painter.end()
            if video is None:
                import imageio_ffmpeg
                video=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-loglevel","error","-f","rawvideo","-pixel_format","rgba",
                    "-video_size","1500x900","-framerate","15","-i","-","-an","-c:v","libx264","-preset","fast","-crf","24",
                    "-pix_fmt","yuv420p","-movflags","+faststart",str(args.output/"dashboard_live.mp4")],stdin=subprocess.PIPE,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            for _ in range(target-encoded):video.stdin.write(canvas.bits())
            encoded=target
        except Exception as exc:
            errors.append(repr(exc));finish()

    finished=False
    def finish():
        nonlocal finished
        if finished:return
        finished=True
        for timer in timers:timer.stop()
        if args.mode=="benchmark" and started:
            elapsed=time.perf_counter()-started
            intervals=sorted((b-a)*1000 for a,b in zip(frames,frames[1:]))
            result.update(fps=len(frames)/elapsed,cpu_percent=process.cpu_percent(None),rss_mib=process.memory_info().rss/2**20,
                seconds=elapsed,frames=len(frames),p95_ms=intervals[int((len(intervals)-1)*.95)] if intervals else None,
                viewport=[window.width(),window.height()],dpr=window.devicePixelRatio(),exposed=window.isExposed())
            rendered=core()
            result["motion_end"]={key:rendered.property(key) for key in ("turn","innerAngle","motionClock","energyClock","shellSpeed","visible","reducedMotion","enableAnimation","externalClock")}
            animator=rendered.findChild(QObject,"liveAnimator")
            if animator:result["animator"]={key:animator.property(key) for key in ("running","currentFrame","frameTime","elapsedTime")}
            if args.stats and core():
                result["draw_calls"]=core().property("profileDrawCalls")
            window.grabWindow().save(str(args.output/f"benchmark_{args.renderer.replace(' ','_')}_{args.state}_{args.width}.png"))
        else:
            result.update(observations=observations,peak_real_speech_activity=peak,video_frames=encoded,
                video_fps=15,video_note="Wall-time native framebuffer capture, padded to fixed size. Late samples repeated; no interpolated frames. Silent recording; actual SAPI output was active.")
            if not errors:
                try:
                    assert peak>0,"Real TTS activity not observed"
                    assert observations[1]["turn"]>observations[0]["turn"],"Startup muted core did not rotate"
                    assert not next(row for row in observations if row["label"]=="fallback")["live"]
                    assert observations[-1]["live"]
                except Exception as exc:errors.append(repr(exc))
        result["errors"]=errors
        for message in messages:
            if message.startswith("file:") or "failed to compile" in message.lower():
                errors.append(message)
        result["qt_log"]=messages
        stem=f"benchmark_{args.renderer.replace(' ','_')}_{args.state}_{args.width}" if args.mode=="benchmark" else args.mode
        (args.output/f"{stem}.json").write_text(json.dumps(result,indent=2,default=str)+"\n",encoding="utf-8")
        print(json.dumps({k:v for k,v in result.items() if k not in ("qt_log","observations")}),flush=True)
        QGuiApplication.instance().quit()

    def ready():
        nonlocal window,wrapper,started
        window=next(w for w in QGuiApplication.topLevelWindows() if w.objectName()=="mainDashboard")
        window.resize(args.width,args.height)
        wrapper=window.findChild(QObject,"dashboardCore")
        wrapper.setProperty("collectStats",args.stats)
        controller.setGraphicsRenderer(args.renderer)
        window.frameSwapped.connect(frame)
        controller.speechActivityChanged.connect(meter)
        if args.mode=="benchmark":
            if args.state!="muted":controller.toggleMute()
            if args.state not in ("idle","muted"):
                controller._set_busy(True,args.state,"CONTROLLED BENCHMARK")
            if args.state=="speaking":controller._voice_event(dict(kind="speech_activity",level=.6))
            def start_measurement():
                nonlocal started
                frames.clear();process.cpu_percent(None);started=time.perf_counter()
                rendered=core()
                refs.append(rendered)
                result["motion_start"]={key:rendered.property(key) for key in ("turn","innerAngle","motionClock","energyClock")}
            schedule(3000,start_measurement)
            schedule(int((3+args.seconds)*1000),finish)
            return
        # Cold shader creation may delay the first frame. Check motion only
        # after the window has warmed up, while leaving startup muted intact.
        schedule(3000,start_demo)

    def start_demo():
        nonlocal started
        started=time.perf_counter()
        if args.mode=="record":
            timer=QTimer();timer.setInterval(67);timer.timeout.connect(capture_video);timer.start();timers.append(timer)
        schedule(600,lambda:inspect("startup_muted"))
        schedule(1600,lambda:inspect("muted_moving"))
        schedule(2000,controller.toggleMute)
        schedule(3000,lambda:inspect("idle_gold"))
        schedule(5000,lambda:controller._set_busy(True,"thinking","CONTROLLED STATE VERIFICATION"))
        schedule(6000,lambda:inspect("thinking_blue"))
        schedule(8000,lambda:controller._voice_event(dict(kind="listening")))
        schedule(9000,lambda:inspect("listening"))
        schedule(11000,lambda:controller._audit_event(dict(event="tool.execution_started")))
        schedule(12000,lambda:inspect("tool"))
        def speak():
            controller._voice_cancelled=False;controller._voice_turn=True
            controller._set_busy(True,"speaking","REAL WINDOWS TTS VERIFICATION")
            assert controller._voice.speak("The live core is now integrated in the Ultron dashboard. Speech activity comes from the real Windows voice. You can interrupt me.")
        schedule(14000,speak)
        schedule(17000,lambda:inspect("speaking_crimson"))
        schedule(19000,controller.interrupt)
        def interrupted():
            assert controller.speechActivity==0
            inspect("interrupted")
        schedule(20000,interrupted)
        schedule(21000,lambda:window.resize(1180,720))
        schedule(22000,lambda:inspect("minimum_size"))
        schedule(23000,window.showMaximized)
        schedule(24000,lambda:inspect("maximized"))
        schedule(25000,lambda:choose_renderer("V3.1"))
        schedule(26000,lambda:inspect("fallback"))
        schedule(27000,lambda:choose_renderer("Live 3D"))
        schedule(28000,lambda:inspect("live_restored"))
        schedule(29000,finish)

    with tempfile.TemporaryDirectory(prefix="ultron-dashboard-check-") as folder:
        settings=QSettings(str(Path(folder)/"settings.ini"),QSettings.Format.IniFormat)
        def factory():
            nonlocal controller
            controller=DashboardController();refs.append(controller)
            schedule(0,ready)
            return controller
        with patch("ui.application.DashboardController",side_effect=factory), patch("ui.controller.QSettings",return_value=settings), \
                patch("ui.controller.ConversationStore",side_effect=lambda:ConversationStore(Path(folder)/"chats.json")), \
                patch("ui.controller.load_memory",return_value=[]):
            try:runpy.run_path(str(ROOT/"ui_main.py"),run_name="__main__")
            except SystemExit as exc:
                if exc.code:errors.append(f"Application exited: {exc.code}")
    if video:
        video.stdin.close()
        if video.wait(timeout=60):errors.append("Video encoding failed")
    return 1 if errors or not finished else 0


if __name__=="__main__":raise SystemExit(main())
