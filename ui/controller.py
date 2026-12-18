"""Shared application controller for the dashboard and floating orb."""

import copy
import math
import threading
import time
from datetime import datetime

import psutil
from PySide6.QtCore import QObject, Property, QRunnable, QThreadPool, QTimer, QSettings, Signal, Slot

from approval import DecisionResult
from audit import AuditLogger
from config import APPROVAL_TIMEOUT_SECONDS
from control import CancellationToken
from intelligence import UltronIntelligence
from memory import MemoryLoadError, load_memory, save_memory
from ui.models import DictListModel
from ui.storage import ConversationStore, utc_now
from ui.voice_bridge import VoiceBridge


def short_time():
    return datetime.now().strftime("%H:%M:%S")


class ApprovalBridge(QObject):
    requestRaised = Signal(dict)
    requestCleared = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._condition = threading.Condition()
        self._pending_id = None
        self._outcome = None

    def resolve(self, request, manager, cancellation_token=None):
        safe_arguments = {key: value for key, value in request.arguments.items() if key in {"metrics"}}
        payload = {
            "requestId": request.request_id,
            "tool": request.tool_name,
            "permission": request.permission,
            "summary": f"Execute registered read-only tool: {request.tool_name}",
            "target": str(safe_arguments) if safe_arguments else "Local system (non-sensitive)",
            "expiresAt": request.expires_at,
        }
        with self._condition:
            self._pending_id = request.request_id
            self._outcome = None
        self.requestRaised.emit(payload)
        deadline = time.monotonic() + APPROVAL_TIMEOUT_SECONDS
        with self._condition:
            while self._outcome is None and time.monotonic() < deadline:
                if cancellation_token and cancellation_token.cancelled:
                    self._outcome = "cancel"
                    break
                self._condition.wait(timeout=0.1)
            outcome = self._outcome or "deny"
            if self._pending_id != request.request_id:
                return DecisionResult(False, "unknown_request")
            self._pending_id = None
            self._outcome = None
        result = manager.submit_decision(request.request_id, outcome)
        self.requestCleared.emit()
        return result

    @Slot(str, str)
    def decide(self, request_id, outcome):
        with self._condition:
            if request_id != self._pending_id or self._outcome is not None:
                return
            self._outcome = outcome if outcome in {"approve", "deny", "cancel"} else "deny"
            self._condition.notify_all()

    def cancel_pending(self):
        with self._condition:
            if self._pending_id and self._outcome is None:
                self._outcome = "cancel"
                self._condition.notify_all()


class WorkerSignals(QObject):
    delta = Signal(str)
    finished = Signal(object)
    failed = Signal(str)


class ChatWorker(QRunnable):
    def __init__(self, prompt, history, approval_bridge, audit_logger, cancellation_token):
        super().__init__()
        self.prompt = prompt
        self.history = history
        self.approval_bridge = approval_bridge
        self.audit_logger = audit_logger
        self.token = cancellation_token
        self.signals = WorkerSignals()

    def run(self):
        client = None
        try:
            client = UltronIntelligence(audit_logger=self.audit_logger)
            answer = client.respond(
                self.prompt,
                self.history,
                approval_adapter=self.approval_bridge,
                cancellation_token=self.token,
                stream_callback=self.signals.delta.emit,
            )
            self.signals.finished.emit(answer)
        except Exception:
            self.signals.failed.emit("The request could not be completed safely.")
        finally:
            if client:
                client.close()


class DashboardController(QObject):
    stateChanged = Signal()
    mutedChanged = Signal()
    voiceTranscriptChanged = Signal()
    reducedMotionChanged = Signal()
    busyChanged = Signal()
    statusChanged = Signal()
    titleChanged = Signal()
    pendingApprovalChanged = Signal()
    graphicsQualityChanged = Signal()
    graphicsRendererChanged = Signal()
    speechActivityChanged = Signal()
    activitiesChanged = Signal()
    floatingOrbRequested = Signal()
    auditRecord = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._messages_model = DictListModel(["role", "text", "timestamp", "kind"])
        self._logs_model = DictListModel(["timestamp", "category", "severity", "message"])
        self._telemetry_model = DictListModel(["label", "value", "percent", "accent", "samples"])
        self._conversations_model = DictListModel(["conversationId", "title", "timestamp", "preview"])
        self._memories_model = DictListModel(["index", "role", "text"])
        self.approval = ApprovalBridge(self)
        self.approval.requestRaised.connect(self._approval_raised)
        self.approval.requestCleared.connect(self._approval_cleared)
        self._state = "idle"
        self._muted = True
        self._reduced_motion = False
        self._busy = False
        self._status = "SYSTEM READY"
        self._title = "New conversation"
        self._pending_approval = {}
        self._graphics_quality = "Balanced"
        self._settings = QSettings("Project ULTRON", "ULTRON Command Interface")
        self._graphics_renderer = self._settings.value("graphics/renderer", "Live 3D")
        if self._graphics_renderer not in {"Live 3D", "V3.1"}:
            self._graphics_renderer = "Live 3D"
        self._speech_activity = 0.0
        self._speech_activity_available = False
        self._activities = {name: False for name in ("files", "folders", "domains", "applications", "tools", "databases", "memory", "gemini")}
        self._metric_history = {name: [] for name in ("CPU", "GPU", "RAM", "DISK", "NETWORK", "UPTIME")}
        self._voice = VoiceBridge(self)
        self._voice.event.connect(self._voice_event)
        self._voice_turn = False
        self._voice_snapshot = None
        self._voice_transcript = ""
        self._voice_cancelled = False
        self._closed = False
        self._token = None
        self._assistant_buffer = ""
        self._pool = QThreadPool.globalInstance()
        self.auditRecord.connect(self._audit_event)
        self._audit = AuditLogger(sink=self.auditRecord.emit, enabled=True)
        self._last_net = psutil.net_io_counters()
        self._last_disk = psutil.disk_io_counters()
        self._last_poll = time.monotonic()
        self.store = None
        try:
            self.store = ConversationStore()
        except (OSError, ValueError, TypeError):
            self._append_log("Security", "ERROR", "Conversation store could not be loaded; persistent chats disabled")
        self._current_id = None
        self._ensure_conversation()
        self.refreshConversations()
        self.refreshMemory()
        self._telemetry_timer = QTimer(self)
        self._telemetry_timer.timeout.connect(self._poll_telemetry)
        self._telemetry_timer.start(1500)
        self._poll_telemetry()
        self._append_log("System", "INFO", "ULTRON command interface initialized")

    @Property(str, notify=stateChanged)
    def state(self): return "muted" if self._muted and self._state == "idle" else self._state

    @Property(str, notify=voiceTranscriptChanged)
    def voiceTranscript(self): return self._voice_transcript

    @Property(bool, notify=mutedChanged)
    def muted(self): return self._muted

    @Property(bool, notify=reducedMotionChanged)
    def reducedMotion(self): return self._reduced_motion

    @Property(bool, notify=busyChanged)
    def busy(self): return self._busy

    @Property(str, notify=statusChanged)
    def status(self): return self._status

    @Property(str, notify=titleChanged)
    def conversationTitle(self): return self._title

    @Property("QVariantMap", notify=pendingApprovalChanged)
    def pendingApproval(self): return self._pending_approval

    @Property(str, notify=graphicsQualityChanged)
    def graphicsQuality(self): return self._graphics_quality

    @Property(str, notify=graphicsRendererChanged)
    def graphicsRenderer(self): return self._graphics_renderer

    @Property(float, notify=speechActivityChanged)
    def speechActivity(self): return self._speech_activity

    @Property(bool, notify=speechActivityChanged)
    def speechActivityAvailable(self): return self._speech_activity_available

    def _clear_speech_activity(self):
        self._speech_activity = 0.0
        self._speech_activity_available = False
        self.speechActivityChanged.emit()

    @Property("QVariantMap", notify=activitiesChanged)
    def activities(self): return self._activities

    @Property(QObject, constant=True)
    def messages(self): return self._messages_model

    @Property(QObject, constant=True)
    def logs(self): return self._logs_model

    @Property(QObject, constant=True)
    def telemetry(self): return self._telemetry_model

    @Property(QObject, constant=True)
    def conversations(self): return self._conversations_model

    @Property(QObject, constant=True)
    def memories(self): return self._memories_model

    @Slot(str)
    def sendMessage(self, text):
        prompt = text.strip()
        if not prompt or self._busy or self._closed:
            return
        conversation = self._current()
        if not conversation:
            return
        history = [{"role": item["role"], "parts": [{"text": item["text"]}]} for item in conversation["messages"][-10:]]
        now = short_time()
        conversation["messages"].append({"role": "user", "text": prompt, "timestamp": utc_now()})
        conversation["updated_at"] = utc_now()
        if len(conversation["messages"]) == 1:
            conversation["title"] = prompt[:42]
            self._title = conversation["title"]
            self.titleChanged.emit()
        self._messages_model.append({"role": "user", "text": prompt, "timestamp": now, "kind": "message"})
        self._messages_model.append({"role": "model", "text": "", "timestamp": now, "kind": "stream"})
        self._assistant_buffer = ""
        self._set_busy(True, "thinking", "PROCESSING REQUEST")
        self._token = CancellationToken()
        self._append_log("Network", "INFO", "Gemini request started")
        self._pulse_activity("gemini")
        worker = ChatWorker(prompt, history, self.approval, self._audit, self._token)
        worker.signals.delta.connect(self._on_delta)
        worker.signals.finished.connect(self._on_finished)
        worker.signals.failed.connect(self._on_failed)
        self._pool.start(worker)

    @Slot()
    def interrupt(self):
        if not self._busy:
            return
        self._voice_cancelled = True
        self._clear_speech_activity()
        self._voice.interrupt()
        self._status = "CANCELLATION REQUESTED"
        self.statusChanged.emit()
        if self._token:
            self._token.cancel()
        self.approval.cancel_pending()
        self._append_log("Security", "WARN", "Cancellation requested; awaiting backend confirmation")

    @Slot()
    def toggleMute(self):
        self._muted = not self._muted
        self.mutedChanged.emit()
        self.stateChanged.emit()
        self._voice.mute(self._muted)
        if self._muted and self._voice_turn:
            self.interrupt()
        if self._muted:
            self._clear_speech_activity()
        self._append_log("System", "INFO", "Microphone muted" if self._muted else "Microphone armed; press LISTEN for one utterance")

    @Slot()
    def startListening(self):
        if self._busy or self._muted or self._closed or not self._current():
            return
        self._voice_turn = True
        self._voice_cancelled = False
        self._voice_snapshot = copy.deepcopy(self._current())
        self._voice_transcript = ""
        self.voiceTranscriptChanged.emit()
        self._set_busy(True, "listening", "PREPARING LOCAL MICROPHONE")
        if not self._voice.listen():
            self._voice_turn = False
            self._voice_snapshot = None
            self._set_busy(False, "idle", "MICROPHONE NOT AVAILABLE")

    @Slot(dict)
    def _voice_event(self, event):
        if self._closed:
            return
        kind = event["kind"]
        if kind == "speech_activity":
            if self._state == "speaking" and not self._voice_cancelled and not self._muted:
                level = event.get("level", 0)
                if isinstance(level, (int, float)) and math.isfinite(level):
                    self._speech_activity = max(0.0, min(1.0, level))
                    self._speech_activity_available = True
                    self.speechActivityChanged.emit()
            return
        if kind == "partial":
            if not self._voice_cancelled:
                self._voice_transcript = event["text"]
                self.voiceTranscriptChanged.emit()
            return
        if kind == "listening":
            if not self._voice_cancelled:
                self._set_busy(True, "listening", "LISTENING - SPEAK NOW")
            return
        cancelled = event.get("cancelled") or self._voice_cancelled
        if event.get("error") and not cancelled:
            self._append_log("Errors", "ERROR", "Local audio failed: " + event["error"])
        if kind == "capture_done" and event.get("text") and not cancelled and not event.get("error"):
            self._voice_transcript = event["text"]
            self.voiceTranscriptChanged.emit()
            self._set_busy(False, "idle", "TRANSCRIPT READY")
            self.sendMessage(event["text"])
            return
        self._voice_turn = False
        self._voice_snapshot = None
        self._clear_speech_activity()
        status = "VOICE CANCELLED" if cancelled else "AUDIO ERROR - CHECK MODEL / DEVICE" if event.get("error") else "SYSTEM READY" if kind == "speech_done" else "NO SPEECH DETECTED"
        self._set_busy(False, "error" if event.get("error") and not cancelled else "idle", status)

    def _rollback_voice(self):
        item = self._current()
        if self._voice_snapshot and item:
            item.clear()
            item.update(self._voice_snapshot)
            self._title = item["title"]
            self.titleChanged.emit()
        self._voice_snapshot = None

    def close(self):
        self._closed = True
        self.interrupt()
        self._telemetry_timer.stop()
        self._voice.close()

    @Slot()
    def toggleReducedMotion(self):
        self._reduced_motion = not self._reduced_motion
        self.reducedMotionChanged.emit()

    @Slot(str)
    def setGraphicsQuality(self, quality):
        if quality not in {"Low", "Balanced", "High"} or quality == self._graphics_quality:
            return
        self._graphics_quality = quality
        self.graphicsQualityChanged.emit()
        self._append_log("System", "INFO", f"Graphics quality set to {quality}")

    @Slot(str)
    def setGraphicsRenderer(self, renderer):
        if renderer not in {"Live 3D", "V3.1"} or renderer == self._graphics_renderer:
            return
        self._graphics_renderer = renderer
        self._settings.setValue("graphics/renderer", renderer)
        self.graphicsRendererChanged.emit()
        self._append_log("System", "INFO", f"Core renderer set to {renderer}")

    @Slot(str, str)
    def decideApproval(self, request_id, outcome):
        self.approval.decide(request_id, outcome)

    @Slot()
    def newConversation(self):
        if self._busy:
            return
        if self.store:
            conversation = self.store.create()
            self._current_id = conversation["id"]
        self._load_current()
        self.refreshConversations()

    @Slot(str)
    def selectConversation(self, conversation_id):
        if self._busy or not self.store or not self.store.get(conversation_id):
            return
        self._current_id = conversation_id
        self._load_current()

    @Slot(str, str)
    def renameConversation(self, conversation_id, title):
        if not self.store or not title.strip():
            return
        item = self.store.get(conversation_id)
        if item:
            item["title"] = title.strip()[:80]
            item["updated_at"] = utc_now()
            self.store.save()
            if conversation_id == self._current_id:
                self._title = item["title"]
                self.titleChanged.emit()
            self.refreshConversations()

    @Slot(str)
    def deleteConversation(self, conversation_id):
        if self._busy or not self.store:
            return
        if self.store.delete(conversation_id):
            if conversation_id == self._current_id:
                self._current_id = None
                self._ensure_conversation()
                self._load_current()
            self.refreshConversations()

    @Slot()
    def clearChats(self):
        if self._busy or not self.store:
            return
        self.store.clear()
        self._current_id = None
        self._ensure_conversation()
        self._load_current()
        self.refreshConversations()
        self._append_log("Memory", "WARN", "Conversation history cleared by user")

    @Slot()
    def refreshConversations(self):
        items = []
        if self.store:
            for item in self.store.conversations:
                preview = item["messages"][-1]["text"][:60] if item["messages"] else "No messages"
                items.append({"conversationId": item["id"], "title": item["title"], "timestamp": item["updated_at"][:16].replace("T", " "), "preview": preview})
        self._conversations_model.reset_items(items)

    @Slot()
    def refreshMemory(self):
        try:
            history = load_memory()
            self._memories_model.reset_items([{"index": index, "role": item["role"], "text": item["parts"][0]["text"]} for index, item in enumerate(history)])
            self._append_log("Memory", "INFO", f"Legacy memory loaded: {len(history)} entries")
            self._pulse_activity("memory")
        except MemoryLoadError:
            self._memories_model.reset_items([])
            self._append_log("Memory", "ERROR", "Legacy memory validation failed; file preserved")

    @Slot(int, str)
    def editMemory(self, index, text):
        try:
            history = load_memory()
            if 0 <= index < len(history) and text.strip():
                history[index]["parts"][0]["text"] = text.strip()
                save_memory(history)
                self.refreshMemory()
        except (MemoryLoadError, OSError):
            self._append_log("Memory", "ERROR", "Memory edit failed safely")

    @Slot(int)
    def deleteMemory(self, index):
        try:
            history = load_memory()
            if 0 <= index < len(history):
                history.pop(index)
                save_memory(history)
                self.refreshMemory()
        except (MemoryLoadError, OSError):
            self._append_log("Memory", "ERROR", "Memory deletion failed safely")

    @Slot()
    def clearMemory(self):
        try:
            save_memory([])
            self.refreshMemory()
            self._append_log("Memory", "WARN", "Legacy memory cleared by user")
        except OSError:
            self._append_log("Memory", "ERROR", "Memory clear failed safely")

    @Slot()
    def clearVisibleLogs(self):
        self._logs_model.reset_items([])

    @Slot()
    def summonFloatingOrb(self):
        self.floatingOrbRequested.emit()

    def _current(self):
        return self.store.get(self._current_id) if self.store else None

    def _ensure_conversation(self):
        if self.store:
            if not self.store.conversations:
                self._current_id = self.store.create()["id"]
            elif not self._current_id:
                self._current_id = self.store.conversations[0]["id"]
            self._load_current()

    def _load_current(self):
        item = self._current()
        if not item:
            self._messages_model.reset_items([])
            return
        self._title = item["title"]
        self.titleChanged.emit()
        self._messages_model.reset_items([{"role": message["role"], "text": message["text"], "timestamp": message.get("timestamp", "")[11:19], "kind": "message"} for message in item["messages"]])

    @Slot(str)
    def _on_delta(self, text):
        if self._closed or (self._token and self._token.cancelled):
            return
        self._assistant_buffer += text
        self._messages_model.update_last(text=self._assistant_buffer)
        self._append_log("Network", "TRACE", "Gemini response streaming")

    @Slot(object)
    def _on_finished(self, answer):
        if self._closed:
            return
        if self._token and self._token.cancelled:
            self._rollback_voice()
            self._messages_model.update_last(text="Operation cancelled.", kind="status")
            self._append_log("Security", "INFO", "Operation cancellation confirmed")
        elif answer:
            self._messages_model.update_last(text=answer, kind="message")
            item = self._current()
            if item:
                item["messages"].append({"role": "model", "text": answer, "timestamp": utc_now()})
                item["updated_at"] = utc_now()
                try:
                    self.store.save()
                except (OSError, ValueError):
                    self._rollback_voice()
                    self._on_failed("Conversation could not be saved; existing file preserved.")
                    return
            self._voice_snapshot = None
            self._append_log("Network", "INFO", "Gemini response completed")
        else:
            self._rollback_voice()
            self._messages_model.update_last(text="No response was generated.", kind="error")
            self._append_log("Errors", "ERROR", "Gemini response failed")
        if self._voice_turn and answer and not self._voice_cancelled and not self._muted:
            self._set_busy(True, "speaking", "SPEAKING - INTERRUPT TO STOP")
            if self._voice.speak(answer):
                self.refreshConversations()
                return
        self._voice_turn = False
        self._set_busy(False, "idle", "SYSTEM READY")
        self.refreshConversations()

    @Slot(str)
    def _on_failed(self, message):
        if self._closed:
            return
        self._rollback_voice()
        self._voice_turn = False
        self._messages_model.update_last(text=message, kind="error")
        self._set_busy(False, "error", "REQUEST FAILED")
        self._append_log("Errors", "ERROR", message)

    @Slot(dict)
    def _approval_raised(self, payload):
        self._pending_approval = payload
        self.pendingApprovalChanged.emit()
        self._state = "approval"
        self.stateChanged.emit()
        self._status = "APPROVAL REQUIRED"
        self.statusChanged.emit()

    @Slot()
    def _approval_cleared(self):
        self._pending_approval = {}
        self.pendingApprovalChanged.emit()
        if self._busy:
            self._state = "thinking"
            self.stateChanged.emit()

    @Slot(dict)
    def _audit_event(self, record):
        event = record.get("event", "event")
        # Only dispatcher execution events mean a tool is actually running.
        # Clearing an approval (including denial) must not imply execution.
        if self._busy and event == "tool.execution_started":
            self._state = "tool"
            self.stateChanged.emit()
        elif self._busy and self._state == "tool" and event in {
                "tool.execution_completed", "tool.execution_failed", "tool.execution_cancelled", "tool.execution_timed_out"}:
            self._state = "thinking"
            self.stateChanged.emit()
        if event.startswith("tool"):
            category = "Tools"
            self._pulse_activity("tools")
        elif event.startswith("network"):
            category = "Network"
            self._pulse_activity("gemini")
        elif event.startswith("approval"):
            category = "Security"
            self._pulse_activity("tools")
        else:
            category = "System"
        severity = "ERROR" if "failed" in event or "timeout" in event else ("WARN" if "denied" in event or "cancel" in event else "INFO")
        self._append_log(category, severity, event.replace(".", " / ").replace("_", " ").upper())

    def _pulse_activity(self, name):
        if name not in self._activities:
            return
        self._activities = dict(self._activities)
        self._activities[name] = True
        self.activitiesChanged.emit()

        def clear():
            self._activities = dict(self._activities)
            self._activities[name] = False
            self.activitiesChanged.emit()

        QTimer.singleShot(2500, clear)

    def _history(self, name, value):
        values = self._metric_history[name]
        values.append(round(float(value), 2))
        del values[:-32]
        return list(values)

    def _append_log(self, category, severity, message):
        self._logs_model.append({"timestamp": short_time(), "category": category, "severity": severity, "message": message})

    def _set_busy(self, busy, state, status):
        if state != "speaking":
            self._clear_speech_activity()
        self._busy = busy
        self.busyChanged.emit()
        self._state = state
        self.stateChanged.emit()
        self._status = status
        self.statusChanged.emit()

    def _poll_telemetry(self):
        now = time.monotonic()
        elapsed = max(0.1, now - self._last_poll)
        net = psutil.net_io_counters()
        disk_io = psutil.disk_io_counters()
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("C:\\")
        frequency = psutil.cpu_freq()
        uptime = max(0, int(time.time() - psutil.boot_time()))
        upload = (net.bytes_sent - self._last_net.bytes_sent) / elapsed / 1024
        download = (net.bytes_recv - self._last_net.bytes_recv) / elapsed / 1024
        read_rate = (disk_io.read_bytes - self._last_disk.read_bytes) / elapsed / 1024 / 1024
        write_rate = (disk_io.write_bytes - self._last_disk.write_bytes) / elapsed / 1024 / 1024
        cpu = psutil.cpu_percent(interval=None)
        rows = [
            {"label": "CPU", "value": f"{cpu:.0f}%  /  {frequency.current / 1000:.2f} GHz" if frequency else f"{cpu:.0f}%  /  Frequency unavailable", "percent": cpu, "accent": "#ffb52e", "samples": self._history("CPU", cpu)},
            {"label": "GPU", "value": "Unavailable", "percent": 0, "accent": "#626a73", "samples": self._history("GPU", 0)},
            {"label": "RAM", "value": f"{memory.percent:.0f}%  /  {memory.used / 1024**3:.1f}/{memory.total / 1024**3:.1f} GiB", "percent": memory.percent, "accent": "#d57a32", "samples": self._history("RAM", memory.percent)},
            {"label": "DISK", "value": f"{disk.percent:.0f}%  /  R {read_rate:.1f} / W {write_rate:.1f} MiB/s", "percent": disk.percent, "accent": "#b71532", "samples": self._history("DISK", min(100, read_rate+write_rate))},
            {"label": "NETWORK", "value": f"UP {upload:.1f} / DOWN {download:.1f} KiB/s", "percent": min(100, (upload + download) / 10), "accent": "#2ab9d2", "samples": self._history("NETWORK", min(100, (upload+download)/10))},
            {"label": "UPTIME", "value": f"{uptime // 86400}d {(uptime % 86400) // 3600}h {(uptime % 3600) // 60}m", "percent": 100, "accent": "#77a875", "samples": self._history("UPTIME", 100)},
        ]
        self._telemetry_model.reset_items(rows)
        self._last_net, self._last_disk, self._last_poll = net, disk_io, now
