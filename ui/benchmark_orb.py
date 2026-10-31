"""Measure representative QML orb FPS, process CPU, RSS, and capture a PNG."""

import argparse
import os
import time
from pathlib import Path

import psutil
from PySide6.QtCore import QObject, QTimer, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("qml")
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--screenshot")
    parser.add_argument("--quality", choices=["Low", "Balanced", "High"])
    parser.add_argument("--state", choices=["idle", "thinking", "listening", "speaking", "muted", "approval"])
    parser.add_argument("--turn", type=float, help="Freeze a 3D prototype at this yaw angle")
    parser.add_argument("--warmup", type=float, default=0.0)
    parser.add_argument("--graphics-info", action="store_true")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                        help="Set a prototype root property for controlled experiments")
    args = parser.parse_args()
    if args.graphics_info:
        os.environ["QSG_INFO"] = "1"
        qInstallMessageHandler(lambda kind, context, message: print("qt_log=" + message, flush=True))
    app = QGuiApplication([])
    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(Path(args.qml).resolve())))
    if not engine.rootObjects():
        return 2
    window = engine.rootObjects()[0]
    orb = window.findChild(QObject, "orb")
    if orb:
        if args.quality:
            orb.setProperty("quality", args.quality)
        if args.state:
            orb.setProperty("coreState", args.state)
    elif args.quality and window.property("quality") is not None:
        window.setProperty("quality", args.quality)
    if args.turn is not None:
        window.setProperty("reducedMotion", True)
        window.setProperty("turn", args.turn)
    for assignment in args.set:
        name, raw = assignment.split("=", 1)
        value = True if raw.lower() == "true" else False if raw.lower() == "false" else int(raw) if raw.lstrip("-").isdigit() else float(raw)
        if window.property(name) is None:
            raise ValueError(f"Unknown root property: {name}")
        window.setProperty(name, value)
    process = psutil.Process(os.getpid())
    process.cpu_percent(None)
    frames = 0
    intervals = []
    last_frame = None
    started = None
    thread_start = {}

    def start_measurement():
        nonlocal started, frames, last_frame, thread_start
        frames = 0
        intervals.clear()
        last_frame = None
        process.cpu_percent(None)
        thread_start = {t.id: t.user_time + t.system_time for t in process.threads()}
        started = time.perf_counter()

    def frame():
        nonlocal frames, last_frame
        if started is None:
            return
        now = time.perf_counter()
        if last_frame is not None:
            intervals.append((now - last_frame) * 1000)
        last_frame = now
        frames += 1

    window.frameSwapped.connect(frame)

    def finish():
        elapsed = time.perf_counter() - started
        print(f"renderer={Path(args.qml).stem}")
        print(f"graphics_api={QQuickWindow.graphicsApi()}")
        print(f"window_size={window.width()}x{window.height()}")
        print(f"device_pixel_ratio={window.devicePixelRatio()}")
        print(f"logical_cpus={psutil.cpu_count()}")
        if args.quality:
            print(f"quality={args.quality}")
        print(f"fps={frames/elapsed:.2f}")
        print(f"measured_seconds={elapsed:.3f}")
        print(f"frame_count={frames}")
        print(f"window_exposed={window.isExposed()}")
        if intervals:
            sorted_intervals = sorted(intervals)
            print(f"frame_median_ms={sorted_intervals[len(sorted_intervals)//2]:.2f}")
            print(f"frame_p95_ms={sorted_intervals[int((len(sorted_intervals)-1)*.95)]:.2f}")
            print(f"frame_max_ms={sorted_intervals[-1]:.2f}")
        print(f"cpu_percent={process.cpu_percent(None):.2f}")
        print(f"rss_mib={process.memory_info().rss/1024/1024:.2f}")
        thread_end = {t.id: t.user_time + t.system_time for t in process.threads()}
        busiest = sorted(((tid, (total-thread_start.get(tid, total))/elapsed*100)
                          for tid, total in thread_end.items()), key=lambda pair: pair[1], reverse=True)
        print("top_threads_cpu_percent=" + ",".join(f"{tid}:{cpu:.1f}" for tid,cpu in busiest[:3]))
        if window.property("collectStats"):
            for name in ("profileDrawCalls", "profileMeshBytes", "profileRenderMs", "profileSyncMs"):
                print(f"{name}={window.property(name)}")
        if args.screenshot:
            if not window.grabWindow().save(args.screenshot):
                raise RuntimeError("Could not save the rendered window image")
        app.quit()

    QTimer.singleShot(int(args.warmup * 1000), start_measurement)
    QTimer.singleShot(int((args.warmup + args.seconds) * 1000), finish)
    app.exec()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
