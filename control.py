"""Cooperative cancellation and deadline primitives."""

import time
from threading import Event


class OperationCancelled(Exception):
    pass


class OperationTimedOut(Exception):
    pass


class CancellationToken:
    def __init__(self):
        self._event = Event()

    def cancel(self):
        self._event.set()

    @property
    def cancelled(self):
        return self._event.is_set()


class ExecutionContext:
    def __init__(self, timeout_seconds, cancellation_token=None, clock=None):
        self.cancellation_token = cancellation_token or CancellationToken()
        self._clock = clock or time.monotonic
        self.deadline = self._clock() + max(0.0, timeout_seconds)

    def check(self):
        if self.cancellation_token.cancelled:
            raise OperationCancelled()
        if self._clock() >= self.deadline:
            raise OperationTimedOut()
