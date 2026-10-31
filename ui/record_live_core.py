"""Record actual QQuickWindow frames at a fixed simulation step, not an FPS test.

An optional real Windows TTS WAV drives the meter and is muxed into the video
at second 40. No synthetic audio amplitude or interpolated video frames.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow  # Register native capture wrapper.

from live_audio import WaveEnvelope

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT/"artifacts/live_core")
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()
    if not 1 <= args.fps <= 60:
        parser.error("--fps must be between 1 and 60")
    import imageio_ffmpeg
    env = os.environ
    env.update(QSG_RHI_BACKEND="d3d11", QT_D3D_ADAPTER_INDEX="1", QT_SCALE_FACTOR="1", QT_SCREEN_SCALE_FACTORS="1",QT_ENABLE_HIGHDPI_SCALING="0")
    envelope = WaveEnvelope(args.audio) if args.audio else None
    args.output.mkdir(parents=True, exist_ok=True)
    app = QGuiApplication([])
    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(ROOT/"ui/qml/prototypes/LiveCoreComparison.qml")))
    if not engine.rootObjects():
        raise RuntimeError("Comparison QML did not load")
    window = engine.rootObjects()[0]
    window.setProperty("audioAvailable", envelope is not None)
    frames = 0
    records = []
    encoder = None
    failure = None
    started = time.perf_counter()
    raw_video = args.output/"motion_silent.mp4"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    keyframes = {0,3,6,10,15,20,24,28,36,42,46,51,56}

    def step():
        nonlocal frames, encoder, failure
        try:
            t = frames/args.fps
            window.setProperty("timeline", t)
            window.setProperty("speechLevel", envelope.at(t-40) if envelope else 0.0)
            window.setProperty("externalClock", t)
            rendered = window.grabWindow()
            if rendered.isNull():
                raise RuntimeError("Native framebuffer capture failed")
            if encoder is None:
                if rendered.width() % 2 or rendered.height() % 2:
                    raise RuntimeError("Video requires even framebuffer dimensions")
                encoder = subprocess.Popen([ffmpeg,"-y","-loglevel","error","-f","rawvideo","-pixel_format","rgba",
                    "-video_size",f"{rendered.width()}x{rendered.height()}","-framerate",str(args.fps),"-i","-",
                    "-an","-c:v","libx264","-preset","fast","-crf","24","-pix_fmt","yuv420p",str(raw_video)],
                    stdin=subprocess.PIPE, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            rgba = rendered.convertToFormat(QImage.Format.Format_RGBA8888)
            encoder.stdin.write(rgba.bits())
            if frames % args.fps == 0:
                records.append(dict(time=t, state=window.property("stateName"), turn=window.property("turn"),
                    inner=window.property("innerAngle"), reactor=window.property("reactorAngle"),
                    energy=window.property("energyClock"), speech=window.property("speechLevel")))
                if int(t) in keyframes:
                    rendered.save(str(args.output/f"comparison_{int(t):02}.png"))
                if int(t) % 8 == 0:
                    print(f"captured_seconds={t:.0f}", flush=True)
            frames += 1
            if frames < 58*args.fps:
                QTimer.singleShot(0,step)
            else:
                app.quit()
        except Exception as exc:
            failure = exc
            app.quit()

    QTimer.singleShot(1800,step)  # Allow the baseline's asynchronous assets to load.
    app.exec()
    if encoder:
        encoder.stdin.close()
        if encoder.wait(timeout=60):
            raise RuntimeError("Video encoder failed")
    if failure:
        raise failure
    final = args.output/"ultron_live_motion.mp4"
    if envelope:
        subprocess.run([ffmpeg,"-y","-loglevel","error","-i",str(raw_video),"-itsoffset","40","-i",str(args.audio),
            "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-t","58","-movflags","+faststart",str(final)],check=True)
        raw_video.unlink()
    else:
        raw_video.replace(final)
    result = dict(capture="native framebuffer, fixed simulation timestep; not a realtime performance measurement",
        fps=args.fps, frames=frames, duration=58, wall_seconds=time.perf_counter()-started,
        framebuffer=[rendered_size for rendered_size in (window.width()*window.devicePixelRatio(),window.height()*window.devicePixelRatio())],
        audio_source=str(args.audio.name) if args.audio else None, audio_duration=envelope.duration if envelope else None, timeline=records)
    (args.output/"video_capture.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({key:value for key,value in result.items() if key!="timeline"}),flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
