"""Native QML smoke/capture with simulated voice events and temporary storage."""
from pathlib import Path
import os
import tempfile
from unittest.mock import Mock, patch

from PySide6.QtCore import QTimer, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from ui.controller import DashboardController
from ui.storage import ConversationStore


def main():
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE","Basic")
    warnings=[]
    qInstallMessageHandler(lambda kind,context,message:warnings.append(message))
    app=QGuiApplication([])
    with tempfile.TemporaryDirectory(prefix="ultron-voice-ui-") as directory:
        with patch("ui.controller.ConversationStore",side_effect=lambda:ConversationStore(Path(directory)/"chats.json")),patch("ui.controller.load_memory",return_value=[]):
            controller=DashboardController()
        controller._voice.listen=Mock(return_value=True)
        controller._voice.speak=Mock(return_value=True)
        controller._pool=Mock()
        engine=QQmlApplicationEngine()
        engine.rootContext().setContextProperty("ultron",controller)
        engine.load(QUrl.fromLocalFile(str(Path(__file__).parent/"qml/Main.qml")))
        if not engine.rootObjects():raise RuntimeError(str(warnings))
        window=engine.rootObjects()[0]
        if not isinstance(window,QQuickWindow):raise RuntimeError("Expected a Qt Quick window")
        destination=Path(__file__).resolve().parents[1]/"artifacts/phase5"
        destination.mkdir(parents=True,exist_ok=True)
        failures=[]
        def capture(name):
            try:
                if not window.grabWindow().save(str(destination/f"ui_{name}.png")):
                    failures.append("Capture failed: "+name)
            except Exception as error:
                failures.append(type(error).__name__+": "+name)
        def listen():
            controller.toggleMute();controller.startListening()
            controller._voice_event(dict(kind="listening"))
            controller._voice_event(dict(kind="partial",text="Please tell me the system status"))
        def speak():
            controller._voice_event(dict(kind="capture_done",text="Please tell me the system status",error="",cancelled=False))
            controller._on_delta("Voice UI verification.")
            controller._on_finished("Voice UI verification. This is a simulated response; no tool was executed.")
        def done():
            controller.interrupt()
            controller._voice_event(dict(kind="speech_done",error="",cancelled=True))
            controller.toggleMute()
        QTimer.singleShot(1000,listen)
        QTimer.singleShot(1800,lambda:capture("listening"))
        QTimer.singleShot(2100,speak)
        QTimer.singleShot(2900,lambda:capture("speaking"))
        QTimer.singleShot(3200,done)
        QTimer.singleShot(3900,lambda:capture("muted"))
        QTimer.singleShot(4100,app.quit)
        try:app.exec()
        finally:controller.close()
        qml_errors=[w for w in warnings if any(key in w for key in ("Error:","is not defined","Cannot assign","failed to load"))]
        if failures or qml_errors:raise RuntimeError(str(failures+qml_errors))
        print("Native QML loaded; listening, speaking, interruption and mute captures saved. Events simulated; no Gemini call.")


if __name__=="__main__":main()
