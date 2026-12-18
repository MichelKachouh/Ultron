"""Exact-request approval state machine and CLI adapter."""

import hashlib
import json
import time
import uuid
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock

from tools.permissions import describe_permission


TERMINAL_OUTCOMES = frozenset({"approved", "denied", "cancelled", "expired"})


@dataclass(frozen=True)
class ApprovalRequest:
    request_id: str
    tool_name: str
    permission: str
    arguments: dict
    arguments_digest: str
    created_at: str
    expires_at: str


@dataclass(frozen=True)
class ApprovalDecision:
    request_id: str
    outcome: str
    decided_at: str


@dataclass(frozen=True)
class DecisionResult:
    accepted: bool
    code: str
    decision: ApprovalDecision = None


def _utc_iso(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat().replace("+00:00", "Z")


def _arguments_digest(arguments):
    canonical = json.dumps(arguments, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ApprovalManager:
    def __init__(self, clock=None, wall_clock=None, id_factory=None):
        self._clock = clock or time.monotonic
        self._wall_clock = wall_clock or time.time
        self._id_factory = id_factory or (lambda: str(uuid.uuid4()))
        self._pending = {}
        self._terminal = {}
        self._lock = Lock()

    def create_request(self, tool_name, arguments, permission, timeout_seconds):
        now = self._clock()
        wall_now = self._wall_clock()
        request = ApprovalRequest(
            request_id=self._id_factory(),
            tool_name=tool_name,
            permission=permission,
            arguments=deepcopy(arguments),
            arguments_digest=_arguments_digest(arguments),
            created_at=_utc_iso(wall_now),
            expires_at=_utc_iso(wall_now + max(0.0, timeout_seconds)),
        )
        with self._lock:
            self._pending[request.request_id] = (request, now + max(0.0, timeout_seconds))
        return request

    def submit_decision(self, request_id, outcome):
        normalized = str(outcome).lower()
        if normalized not in {"approve", "deny", "cancel"}:
            return DecisionResult(False, "invalid_outcome")
        with self._lock:
            pending = self._pending.get(request_id)
            if pending is None:
                code = "replayed_decision" if request_id in self._terminal else "unknown_request"
                return DecisionResult(False, code)
            request, deadline = pending
            if self._clock() >= deadline:
                decision = self._finish(request, "expired")
                return DecisionResult(False, "expired_request", decision)
            outcome_map = {"approve": "approved", "deny": "denied", "cancel": "cancelled"}
            decision = self._finish(request, outcome_map[normalized])
            return DecisionResult(True, decision.outcome, decision)

    def expire(self, request_id):
        with self._lock:
            pending = self._pending.get(request_id)
            if pending is None:
                return DecisionResult(False, "unknown_request")
            decision = self._finish(pending[0], "expired")
            return DecisionResult(True, "expired", decision)

    def _finish(self, request, outcome):
        self._pending.pop(request.request_id, None)
        decision = ApprovalDecision(request.request_id, outcome, _utc_iso(self._wall_clock()))
        self._terminal[request.request_id] = decision
        return decision


class CLIApprovalAdapter:
    def __init__(self, input_func=None, output_func=None):
        self._input = input_func or input
        self._output = output_func or print

    def resolve(self, request, manager, cancellation_token=None):
        if cancellation_token and cancellation_token.cancelled:
            return manager.submit_decision(request.request_id, "cancel")
        self._output(f"\n[Approval request: {request.request_id}]")
        self._output(f"[Tool: {request.tool_name}]")
        self._output(f"[Permission: {request.permission} - {describe_permission(request.permission)}]")
        self._output(f"[Arguments: {request.arguments}]")
        try:
            answer = self._input("Allow this tool once? (y/N/cancel): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = "cancel"
        if answer in {"y", "yes"}:
            outcome = "approve"
        elif answer in {"cancel", "c"}:
            outcome = "cancel"
        else:
            outcome = "deny"
        return manager.submit_decision(request.request_id, outcome)


class CallbackApprovalAdapter:
    """Compatibility adapter; callback output becomes a bound decision."""

    def __init__(self, callback):
        self._callback = callback

    def resolve(self, request, manager, cancellation_token=None):
        if cancellation_token and cancellation_token.cancelled:
            return manager.submit_decision(request.request_id, "cancel")
        try:
            approved = bool(self._callback(request.tool_name, request.arguments, request.permission))
        except Exception:
            approved = False
        return manager.submit_decision(request.request_id, "approve" if approved else "deny")
