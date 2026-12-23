"""Steam reduction of the oven (digital_in[20] asks for it, digital_out[7] is inverted for 3 s) in the background.

A thread checks the request all the time. The DAS is one socket with one request at a time, so every DAS request
goes through DAS_LOCK; the test and the thread never mix their requests.

STEAM_LOCK is held by whoever makes the steam reduction or needs the DAS without the thread (`steam_pause()`):
a power cycle of the oven, a restart of the DAS service. The thread does nothing while the lock is taken.
Lock order: STEAM_LOCK first, DAS_LOCK second.
"""
import threading
from contextlib import contextmanager
from functools import wraps
from time import sleep, time

from tester._clients.das import DAS

REQUEST_INPUT = 20  # digital_in: the oven asks for the steam reduction
REDUCTION_OUTPUT = 7  # digital_out: inverted for PULSE_SECONDS
PULSE_SECONDS = 3
CHECK_INTERVAL = 5.0
COOLDOWN = 10.0  # no new reduction for this long after one

DAS_LOCK = threading.RLock()
STEAM_LOCK = threading.RLock()
_state = {"last_pulse": 0.0, "armed": True}  # armed: the request was seen off after the last reduction
_watcher = None


def install_das_lock():
    """Every DAS request, connect and disconnect under DAS_LOCK; install it after the DAS takeover patch."""
    for name in ("_request", "connect", "disconnect", "_reconnect_client"):
        original = getattr(DAS, name)
        if getattr(original, "_das_lock", False):
            continue

        def make(function):
            @wraps(function)
            def locked(self, *args, **kwargs):
                with DAS_LOCK:
                    return function(self, *args, **kwargs)

            locked._das_lock = True
            return locked

        setattr(DAS, name, make(original))


@contextmanager
def steam_pause():
    """The steam reduction thread waits while the lock is held; the same thread may take it again."""
    with STEAM_LOCK:
        yield


def steam_signal_seen(das, attempts=2):
    """digital_in[20] is read badly now and then (empty/odd answer) and it flickers, so more reads decide."""
    for _ in range(attempts):
        try:
            if bool(das.digital_in[REQUEST_INPUT]):
                return True
        except Exception as ex:
            print(f"[STEAM] digital_in[{REQUEST_INPUT}] read failed: {ex}")
        sleep(0.1)
    return False


def steam_pulse(das):
    """Invert digital_out[7] for 3 s and put it back."""
    try:
        state = bool(das.digital_out[REDUCTION_OUTPUT])
    except Exception as ex:
        print(f"[STEAM] digital_out[{REDUCTION_OUTPUT}] read failed, taken as OFF: {ex}")
        state = False
    das.digital_out[REDUCTION_OUTPUT] = 0 if state else 1
    sleep(PULSE_SECONDS)
    das.digital_out[REDUCTION_OUTPUT] = 1 if state else 0
    _state["last_pulse"] = time()
    _state["armed"] = False


class SteamReductionWatcher(threading.Thread):
    def __init__(self, tester):
        super().__init__(daemon=True, name="steam-reduction")
        self._tester = tester
        self._stop_event = threading.Event()
        self._last_error = None

    def run(self):
        while not self._stop_event.wait(CHECK_INTERVAL):
            if not STEAM_LOCK.acquire(blocking=False):
                continue  # the test makes the reduction itself or needs the DAS alone
            try:
                self._check()
                self._last_error = None
            except Exception as ex:
                if str(ex) != self._last_error:  # the DAS is down between the tests, say it once
                    self._last_error = str(ex)
                    print(f"[STEAM] watcher: {ex}")
            finally:
                STEAM_LOCK.release()

    def _check(self):
        das = self._tester.das
        if not steam_signal_seen(das):
            _state["armed"] = True
            return
        if not _state["armed"] or time() - _state["last_pulse"] < COOLDOWN:
            return
        print("[STEAM] watcher: steam reduction requested")
        steam_pulse(das)

    def stop(self):
        self._stop_event.set()


def start_steam_watcher(tester):
    global _watcher
    stop_steam_watcher()
    _watcher = SteamReductionWatcher(tester)
    _watcher.start()
    print("[STEAM] watcher started")


def stop_steam_watcher():
    global _watcher
    if _watcher is not None:
        _watcher.stop()
        _watcher.join(timeout=10)
        _watcher = None
