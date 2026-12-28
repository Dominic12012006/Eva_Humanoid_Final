"""Event trace. mono_ns is CLOCK_MONOTONIC (latency); utc is wall clock (correlation)."""
import threading, time
from datetime import datetime, timezone

def utc():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

class Trace:
    def __init__(self):
        self._lock = threading.Condition()
        self.events = []
    def reset(self):
        with self._lock:
            self.events = []
    def emit(self, name, **data):
        e = {"event": name, "mono_ns": time.monotonic_ns(), "utc": utc(),
             "thread": threading.current_thread().name, **data}
        with self._lock:
            self.events.append(e)
            self._lock.notify_all()
        return e
    def find(self, name, last=False):
        with self._lock:
            m = [e for e in self.events if e["event"] == name]
        return (m[-1] if last else m[0]) if m else None
    def all(self, name):
        with self._lock:
            return [e for e in self.events if e["event"] == name]
    def wait(self, names, timeout, count=1):
        """Wait until any event in names has occurred `count` times. None on timeout."""
        names = {names} if isinstance(names, str) else set(names)
        end = time.monotonic() + timeout
        with self._lock:
            while True:
                m = [e for e in self.events if e["event"] in names]
                if len(m) >= count:
                    return m[count - 1]
                left = end - time.monotonic()
                if left <= 0:
                    return None
                self._lock.wait(left)

TRACE = Trace()
