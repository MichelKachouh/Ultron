"""Measure representative QML orb FPS, process CPU, RSS, and capture a PNG."""

import argparse
import os
import time
from pathlib import Path

import psutil
from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("qml")
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--screenshot")
    parser.add_argument("--quality", choices=["Low", "Balanced", "High"])
    parser.add_argument("--state", choices=["idle", "thinking", "speaking", "muted", "approval"])
    parser.add_argument("--turn", type=float, help="Freeze a 3D prototype at this yaw angle")
    args = parser.parse_args()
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
    process = psutil.Process(os.getpid())
    process.cpu_percent(None)
    frames = 0
    intervals = []
    last_frame = None
    started = time.perf_counter()

    def frame():
        nonlocal frames, last_frame
        now = time.perf_counter()
        if last_frame is not None:
            intervals.append((now - last_frame) * 1000)
        last_frame = now
        frames += 1

    window.frameSwapped.connect(frame)

    def finish():
        elapsed = time.perf_counter() - started
        if args.screenshot:
            window.screen().grabWindow(int(window.winId())).save(args.screenshot)
        print(f"renderer={Path(args.qml).stem}")
        if args.quality:
            print(f"quality={args.quality}")
        print(f"fps={frames/elapsed:.2f}")
        if intervals:
            sorted_intervals = sorted(intervals)
            print(f"frame_median_ms={sorted_intervals[len(sorted_intervals)//2]:.2f}")
            print(f"frame_p95_ms={sorted_intervals[int((len(sorted_intervals)-1)*.95)]:.2f}")
        print(f"cpu_percent={process.cpu_percent(None):.2f}")
        print(f"rss_mib={process.memory_info().rss/1024/1024:.2f}")
        app.quit()

    QTimer.singleShot(int(args.seconds * 1000), finish)
    app.exec()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
