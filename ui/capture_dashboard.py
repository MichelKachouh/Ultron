"""Capture and time the running QML dashboard."""

import argparse
import os
import time
from pathlib import Path

import psutil
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from ui.controller import DashboardController


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", nargs="?", default="artifacts/visual_v3_dashboard.png")
    parser.add_argument("--seconds", type=float, default=3)
    args = parser.parse_args()
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    target = Path(args.target)
    app = QGuiApplication([])
    engine = QQmlApplicationEngine()
    controller = DashboardController()
    engine.rootContext().setContextProperty("ultron", controller)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).parent / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 2
    window = engine.rootObjects()[0]
    process = psutil.Process(os.getpid())
    process.cpu_percent(None)
    started = time.perf_counter()
    frames = []
    window.frameSwapped.connect(lambda: frames.append(time.perf_counter()))

    def capture():
        target.parent.mkdir(parents=True, exist_ok=True)
        window.screen().grabWindow(int(window.winId())).save(str(target))
        elapsed = time.perf_counter() - started
        intervals = sorted((b-a)*1000 for a,b in zip(frames,frames[1:]))
        print(f"dashboard_swaps_per_second={len(frames)/elapsed:.2f}")
        if intervals:
            print(f"dashboard_frame_median_ms={intervals[len(intervals)//2]:.2f}")
            print(f"dashboard_frame_p95_ms={intervals[int((len(intervals)-1)*.95)]:.2f}")
        print(f"dashboard_cpu_percent={process.cpu_percent(None):.2f}")
        print(f"dashboard_rss_mib={process.memory_info().rss/1024/1024:.2f}")
        app.quit()

    QTimer.singleShot(int(args.seconds*1000), capture)
    app.exec()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
