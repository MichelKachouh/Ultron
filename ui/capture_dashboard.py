"""Capture the running QML dashboard after assets and telemetry settle."""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from ui.controller import DashboardController


def main():
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "artifacts/visual_v3_dashboard.png")
    app = QGuiApplication([])
    engine = QQmlApplicationEngine()
    controller = DashboardController()
    engine.rootContext().setContextProperty("ultron", controller)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).parent / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 2
    window = engine.rootObjects()[0]

    def capture():
        target.parent.mkdir(parents=True, exist_ok=True)
        window.screen().grabWindow(int(window.winId())).save(str(target))
        app.quit()

    QTimer.singleShot(3000, capture)
    app.exec()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
