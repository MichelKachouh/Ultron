"""Headless bridge between the DashboardController and a web front end.

The controller (Gemini, voice, tool approval, audit) is unchanged. This process
hosts it without a window and speaks newline-delimited JSON on stdio:

  stdout  {"type": "snapshot", ...}   full UI state, debounced
          {"type": "audio", "level": float, "available": bool}
  stdin   {"cmd": "<allowlisted command>", "args": [...]}

Only the allowlisted commands below are callable; the front end cannot reach
arbitrary controller attributes, tools, or the filesystem.
"""
import json
import os
import sys
import threading

from PySide6.QtCore import QCoreApplication, QObject, QTimer, Signal

from ui.controller import DashboardController

_PROTOCOL = None  # set in main(): the real stdout, reserved for JSON lines

COMMANDS = {
    "sendMessage": (str,), "interrupt": (), "toggleMute": (), "startListening": (),
    "toggleReducedMotion": (), "setGraphicsQuality": (str,), "decideApproval": (str, str),
    "newConversation": (), "selectConversation": (str,), "renameConversation": (str, str),
    "deleteConversation": (str,), "clearChats": (), "editMemory": (int, str),
    "deleteMemory": (int,), "clearMemory": (), "clearVisibleLogs": (), "refreshMemory": (),
}


def coerce(command, args):
    kinds = COMMANDS[command]
    if len(args) != len(kinds):
        raise ValueError("wrong argument count")
    checked = []
    for kind, value in zip(kinds, args):
        # Exact types only: no silent str() of lists/dicts, no bool passing as int.
        if type(value) is not kind:
            raise ValueError("wrong argument type")
        checked.append(value)
    return checked


def snapshot(controller):
    return {
        "type": "snapshot",
        "state": controller.state, "muted": controller.muted, "busy": controller.busy,
        "reducedMotion": controller.reducedMotion, "status": controller.status,
        "title": controller.conversationTitle, "voiceTranscript": controller.voiceTranscript,
        "pendingApproval": dict(controller.pendingApproval or {}),
        "quality": controller.graphicsQuality, "activities": dict(controller.activities),
        "messages": list(controller.messages.items), "logs": list(controller.logs.items),
        "telemetry": list(controller.telemetry.items), "conversations": list(controller.conversations.items),
        "memories": list(controller.memories.items),
    }


class Bridge(QObject):
    line = Signal(str)
    closed = Signal()

    def __init__(self, controller, out=None):
        super().__init__()
        self.controller = controller
        self.out = out or _PROTOCOL or sys.stdout
        self._dirty = QTimer(self); self._dirty.setSingleShot(True); self._dirty.setInterval(40)
        self._dirty.timeout.connect(self.send_snapshot)
        self._last_audio = None
        for name in ("stateChanged", "mutedChanged", "voiceTranscriptChanged", "reducedMotionChanged", "busyChanged",
                     "statusChanged", "titleChanged", "pendingApprovalChanged", "graphicsQualityChanged", "activitiesChanged"):
            getattr(controller, name).connect(self.schedule)
        for model in (controller.messages, controller.logs, controller.telemetry, controller.conversations, controller.memories):
            for signal in (model.modelReset, model.rowsInserted, model.rowsRemoved, model.dataChanged):
                signal.connect(self.schedule)
        controller.speechActivityChanged.connect(self.send_audio)
        self.line.connect(self.dispatch)

    def emit(self, payload):
        self.out.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self.out.flush()

    def schedule(self, *_):
        if not self._dirty.isActive():
            self._dirty.start()

    def send_snapshot(self):
        self.emit(snapshot(self.controller))

    def send_audio(self):
        level = round(float(self.controller.speechActivity), 3)
        key = (level, bool(self.controller.speechActivityAvailable))
        if key != self._last_audio:
            self._last_audio = key
            self.emit({"type": "audio", "level": level, "available": key[1]})

    def dispatch(self, text):
        try:
            message = json.loads(text)
            command = message["cmd"]
            if command not in COMMANDS:
                raise KeyError(command)
            getattr(self.controller, command)(*coerce(command, message.get("args", [])))
        except (ValueError, KeyError, TypeError):
            self.emit({"type": "error", "message": "Rejected command"})
        except Exception as error:  # a failing command must not take the bridge down
            print(f"web bridge: command failed: {type(error).__name__}", file=sys.stderr)
            self.emit({"type": "error", "message": "Rejected command"})


def main():
    global _PROTOCOL
    # Keep the real stdout for JSON; stray prints and library logs go to stderr.
    _PROTOCOL = os.fdopen(os.dup(1), "w", encoding="utf-8", buffering=1)
    os.dup2(2, 1)
    app = QCoreApplication(sys.argv)
    app.setApplicationName("ULTRON Command Interface")
    app.setOrganizationName("Project ULTRON")
    controller = DashboardController()
    bridge = Bridge(controller)
    bridge.send_snapshot()

    def read_stdin():
        for raw in sys.stdin:
            if raw.strip():
                bridge.line.emit(raw)
        bridge.closed.emit()  # front end closed the pipe

    threading.Thread(target=read_stdin, daemon=True).start()
    bridge.closed.connect(app.quit)
    app.aboutToQuit.connect(controller.close)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
