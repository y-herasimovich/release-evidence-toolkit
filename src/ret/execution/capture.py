"""One thread-safe retention budget shared across a sequential workflow."""

import threading

from ret.domain.limits import MAX_RUN_CAPTURE_BYTES


class CaptureBudget:
    def __init__(self, capacity: int = MAX_RUN_CAPTURE_BYTES) -> None:
        if capacity < 0:
            raise ValueError("Capture capacity must be nonnegative.")
        self._remaining = capacity
        self._lock = threading.Lock()

    def take(self, data: bytes) -> bytes:
        with self._lock:
            retained = data[: self._remaining]
            self._remaining -= len(retained)
            return retained
