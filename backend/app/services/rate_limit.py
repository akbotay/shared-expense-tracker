import time
from threading import Lock

from fastapi import HTTPException

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

failures = {}
lock = Lock()


def recent(key):
    cutoff = time.monotonic() - WINDOW_SECONDS
    times = [t for t in failures.get(key, []) if t > cutoff]
    if times:
        failures[key] = times
    else:
        failures.pop(key, None)
    return times


def check(key):
    with lock:
        times = recent(key)
        if len(times) >= MAX_FAILURES:
            wait = int(times[0] + WINDOW_SECONDS - time.monotonic()) + 1
            raise HTTPException(429, "Too many failed attempts. Try again later.", headers={"Retry-After": str(wait)})


def fail(key):
    with lock:
        failures[key] = recent(key) + [time.monotonic()]


def clear(key):
    with lock:
        failures.pop(key, None)
