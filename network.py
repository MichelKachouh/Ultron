"""Bounded retry policy for idempotent Gemini request setup."""

import random
import time

import httpx
from google.genai import errors


def is_transient_error(error):
    if isinstance(error, httpx.RequestError):
        return True
    if isinstance(error, errors.APIError):
        return getattr(error, "code", None) in {408, 429, 500, 502, 503, 504}
    return False


class NetworkRetryPolicy:
    def __init__(self, attempts=3, initial_delay=0.25, max_delay=2.0, jitter=0.1, sleep=None, random_func=None):
        self.attempts = max(1, int(attempts))
        self.initial_delay = max(0.0, float(initial_delay))
        self.max_delay = max(0.0, float(max_delay))
        self.jitter = max(0.0, float(jitter))
        self._sleep = sleep or time.sleep
        self._random = random_func or random.random

    def run(self, operation, audit_logger, correlation_id):
        for attempt in range(1, self.attempts + 1):
            try:
                return operation()
            except Exception as error:
                if not is_transient_error(error) or attempt >= self.attempts:
                    audit_logger.emit("network.request_failed", correlation_id=correlation_id, attempt=attempt, error_code="transient_exhausted" if is_transient_error(error) else "non_transient")
                    raise
                audit_logger.emit("network.request_retried", correlation_id=correlation_id, attempt=attempt, error_code="transient")
                base = min(self.max_delay, self.initial_delay * (2 ** (attempt - 1)))
                self._sleep(base + (self._random() * self.jitter))

    def stream(self, operation, audit_logger, correlation_id):
        """Retry only before the first streamed item to prevent duplicate output."""
        for attempt in range(1, self.attempts + 1):
            emitted = False
            try:
                for item in operation():
                    emitted = True
                    yield item
                return
            except Exception as error:
                transient = is_transient_error(error)
                if emitted or not transient or attempt >= self.attempts:
                    code = "stream_interrupted" if emitted else ("transient_exhausted" if transient else "non_transient")
                    audit_logger.emit("network.request_failed", correlation_id=correlation_id, attempt=attempt, error_code=code)
                    raise
                audit_logger.emit("network.request_retried", correlation_id=correlation_id, attempt=attempt, error_code="transient")
                base = min(self.max_delay, self.initial_delay * (2 ** (attempt - 1)))
                self._sleep(base + (self._random() * self.jitter))
