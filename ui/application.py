import os
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from ui.controller import DashboardController


def configure_graphics():
    """Prefer the laptop's NVIDIA adapter, while respecting explicit overrides."""
    if sys.platform != "win32" or os.environ.get("QSG_RHI_BACKEND", "d3d11") != "d3d11":
        return
    if "QT_D3D_ADAPTER_INDEX" in os.environ or os.environ.get("QSG_RHI_PREFER_SOFTWARE_RENDERER") == "1":
        return
    try:
        from PySide6.QtGui import QRhi, QRhiD3D11InitParams
        adapters = QRhi.enumerateAdapters(QRhi.Implementation.D3D11, QRhiD3D11InitParams())
        for index, adapter in enumerate(adapters):
            info = adapter.info()
            if info.vendorId == 0x10DE:
                os.environ["QT_D3D_ADAPTER_INDEX"] = str(index)
                break
    except (ImportError, AttributeError, RuntimeError):
        pass  # Qt's default hardware adapter remains available.


def run():
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("ULTRON Command Interface")
    app.setOrganizationName("Project ULTRON")
    configure_graphics()
    engine = QQmlApplicationEngine()
    controller = DashboardController()
    engine.rootContext().setContextProperty("ultron", controller)
    qml_path = Path(__file__).resolve().parent / "qml" / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_path)))
    if not engine.rootObjects():
        controller.close()
        return 1
    try:
        return app.exec()
    finally:
        controller.close()
