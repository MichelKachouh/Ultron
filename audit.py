"""Privacy-safe, configurable security audit events."""

from datetime import datetime, timezone
from threading import Lock


ALLOWED_FIELDS = frozenset({
    "correlation_id", "request_id", "tool", "permission", "outcome",
    "error_code", "duration_ms", "attempt",
})


class AuditLogger:
    def __init__(self, sink=None, enabled=False, clock=None):
        self._sink = sink
        self.enabled = enabled
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def emit(self, event, **fields):
        if not self.enabled or self._sink is None:
            return
        record = {
            "event": str(event),
            "timestamp": self._clock().isoformat().replace("+00:00", "Z"),
        }
        record.update({key: value for key, value in fields.items() if key in ALLOWED_FIELDS})
        try:
            self._sink(record)
        except Exception:
            # Audit availability must never change an authorization outcome.
            return


class InMemoryAuditSink:
    def __init__(self):
        self.events = []
        self._lock = Lock()

    def __call__(self, record):
        with self._lock:
            self.events.append(dict(record))


NULL_AUDIT_LOGGER = AuditLogger()
