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
    args = parser.parse_args()
    app = QGuiApplication([])
    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(Path(args.qml).resolve())))
    if not engine.rootObjects():
        return 2
    window = engine.rootObjects()[0]
    if args.quality:
        orb = window.findChild(QObject, "orb")
        if orb:
            orb.setProperty("quality", args.quality)
    process = psutil.Process(os.getpid())
    process.cpu_percent(None)
    frames = 0
    started = time.perf_counter()

    def frame():
        nonlocal frames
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
        print(f"cpu_percent={process.cpu_percent(None):.2f}")
        print(f"rss_mib={process.memory_info().rss/1024/1024:.2f}")
        app.quit()

    QTimer.singleShot(int(args.seconds * 1000), finish)
    app.exec()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
