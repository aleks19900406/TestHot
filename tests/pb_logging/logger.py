"""Power board (PB) logger. Runs as a thread inside the test process and polls the PB over the tester's own
connection (DUT service -> RPi -> PB); writes an xlsx next to the HTML test reports.

Settings: settings.json (this folder). Configs: config/ (this folder; copied from the share when it is reachable,
otherwise the local copy is used, so no VPN is needed).
"""
import atexit
import json
import math
import os
import re
import shutil
import threading
import time
import weakref
from datetime import datetime
from typing import Dict, List, Optional

from . import hisense_oven as ho

SETTINGS_FILE = os.path.join(ho.PACKAGE_DIR, "settings.json")
DEFAULTS = {
    "platforms": ["bio24"],
    "interval_s": 1.0,
    "idle_s": 1.0,
    "autosave_s": 300,
    "board": "",
    "config_file": "",
    "sync_from_share": True,
    "config_share": r"\\rndapp.ad.gorenje.si\OvenLogJSONs",
    "dial_vpn": False,
    "copy_to_onedrive": True,
}
REPLY_WAIT_S = 0.2
READ_TIMEOUT_S = 2.5
LOCK_WAIT_S = 5
ERROR_BACKOFF_S = 10
BANNER_TRIES = 3
ENV_DIR = "PB_LOGGING_DIR"
ENV_ONEDRIVE = "PB_LOGGING_ONEDRIVE"
ENV_RUN_ID = "PB_LOGGING_RUN_ID"
XLSX_TIME_FORMAT = "dd.mm.yyyy hh:mm:ss.000"
MAX_ROWS = 1_000_000


_ERROR_TEXT = re.compile(r"err(or)?\b|fail|fault", re.I)


def log(msg: str) -> None:
    print(f"[pb_logging] {msg}", flush=True)


def _error(msg: str) -> None:
    """Log and record in the `Errors` sheet of the current session (if any)."""
    log(msg)
    session = _session
    if session is not None:
        session.store.add_error(time.time(), msg)


def load_settings() -> dict:
    settings = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            settings.update(json.load(f))
    except (OSError, ValueError) as e:
        log(f"settings.json not readable ({e}), using defaults")
    return settings


class Store:
    """Collected samples and the xlsx writer."""

    def __init__(self, local_dir: str, onedrive_dir: Optional[str], run_id: str, settings: dict) -> None:
        self.local_path = os.path.join(local_dir, f"pb_log_{run_id}.xlsx")
        self.onedrive_dir = onedrive_dir if settings["copy_to_onedrive"] else None
        self.autosave_s = float(settings["autosave_s"])
        self.columns: List[str] = []
        self.lut_columns: List[str] = []
        self.t: List[float] = []
        self.rows: List[list] = []
        self.logs: List[tuple] = []
        self.errors: List[tuple] = []
        self.header = ""
        self.config_name = ""
        self.board = ""
        self._dirty = False
        self._last_save = time.monotonic()
        self._lock = threading.Lock()
        self._save_lock = threading.Lock()

    def set_decoder(self, decoder: ho.CommandDecoder, config_name: str, board: str) -> None:
        if not self.columns:
            self.columns = list(decoder.plot_names)
            self.lut_columns = list(decoder.lut_names)
        self.config_name, self.board = config_name, board

    def add_sample(self, ts: float, values: Dict[str, float], labels: Dict[str, str], header: str) -> None:
        if len(self.t) >= MAX_ROWS:
            return
        row = [values.get(c) for c in self.columns] + [labels.get(c) for c in self.lut_columns]
        with self._lock:
            self.header = header
            self.t.append(ts)
            self.rows.append(row)
            self._dirty = True

    def add_log(self, ts: float, text: str) -> None:
        with self._lock:
            self.logs.append((ts, text))
            if _ERROR_TEXT.search(text):
                self.errors.append((ts, "PB", text))
            self._dirty = True

    def add_error(self, ts: float, text: str) -> None:
        with self._lock:
            self.errors.append((ts, "logger", text))
            self._dirty = True

    def autosave(self) -> None:
        if self._dirty and time.monotonic() - self._last_save >= self.autosave_s:
            self.save(copy=False)

    def save(self, copy: bool = True) -> None:
        with self._save_lock:
            self._save(copy)

    def _save(self, copy: bool) -> None:
        self._last_save = time.monotonic()
        with self._lock:
            times, rows, logs_snapshot = list(self.t), list(self.rows), list(self.logs)
            errors_snapshot = list(self.errors)
            self._dirty = False
        if not times and not logs_snapshot and not errors_snapshot:
            return
        try:
            from openpyxl import Workbook

            wb = Workbook()
            ws = wb.active
            ws.title = "Data"
            ws.append(["Time"] + self.columns + [f"{c} (text)" for c in self.lut_columns])
            for ts, row in zip(times, rows):
                ws.append([datetime.fromtimestamp(ts)] + [_num(v) for v in row])
            logs = wb.create_sheet("Log")
            logs.append(["Time", "Text"])
            for ts, text in logs_snapshot:
                logs.append([datetime.fromtimestamp(ts), text])
            sheets = [ws, logs]
            if errors_snapshot:
                errs = wb.create_sheet("Errors")
                errs.append(["Time", "Source", "Text"])
                for ts, source, text in errors_snapshot:
                    errs.append([datetime.fromtimestamp(ts), source, text])
                sheets.append(errs)
            info = wb.create_sheet("Info")
            info.append(["Config", self.config_name])
            info.append(["Header", self.header])
            info.append(["Board", self.board])
            for sheet in sheets:
                sheet.column_dimensions["A"].width = 24
                for cell in sheet["A"][1:]:
                    cell.number_format = XLSX_TIME_FORMAT
            os.makedirs(os.path.dirname(self.local_path), exist_ok=True)
            tmp = self.local_path + ".tmp"
            wb.save(tmp)
            os.replace(tmp, self.local_path)
        except Exception as e:  # never let saving problems stop the logger
            self._dirty = True
            log(f"save failed: {e}")
            with self._lock:
                self.errors.append((time.time(), "logger", f"save failed: {e}"))
            return
        if copy and self.onedrive_dir:
            try:
                os.makedirs(self.onedrive_dir, exist_ok=True)
                shutil.copy2(self.local_path, os.path.join(self.onedrive_dir, os.path.basename(self.local_path)))
            except OSError as e:
                log(f"OneDrive copy failed: {e}")
                self.add_error(time.time(), f"OneDrive copy failed: {e}")
        log(f"saved {self.local_path} ({len(times)} samples)")


def _num(v):
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, float) and math.isnan(v):
        return None
    return int(v) if float(v).is_integer() else v


def _prepare_configs(settings: dict) -> None:
    """Update the local config folder from the share when it is reachable; otherwise keep the local copy."""
    share = settings["config_share"]
    if not settings["sync_from_share"] or not share:
        return
    try:
        if not os.path.isdir(share) and settings["dial_vpn"]:
            err = ho.connect_vpn()
            if err:
                _error(f"VPN failed: {err}")
        if os.path.isdir(share):
            log(f"configs updated from share ({ho.sync_configs(share)} files copied)")
        else:
            log("config share unreachable, using local config folder")
    except Exception as e:
        _error(f"config sync failed ({e}), using local config folder")


# Shared by the wrappers installed on the pb stream: the logger only talks to the PB while the tests are idle.
_PB_LOCK = threading.RLock()
_last_test_io = [0.0]


def _guard(fn):
    def wrapper(*args, **kwargs):
        got = _PB_LOCK.acquire(timeout=LOCK_WAIT_S)  # a stuck logger must never block the tests
        try:
            _last_test_io[0] = time.monotonic()
            return fn(*args, **kwargs)
        finally:
            _last_test_io[0] = time.monotonic()
            if got:
                _PB_LOCK.release()

    return wrapper


def _patch_stream(conn) -> dict:
    """Serialise the tests' own pb access with the logger; returns the original (unguarded) methods."""
    orig = getattr(conn, "_pb_log_orig", None)
    if orig is None:
        ref = weakref.ref(conn)  # no reference cycle: the stream must still close when it is dropped
        orig = {}
        for name in ("write", "read", "discard"):
            orig[name] = lambda *a, _fn=getattr(type(conn), name), **k: _fn(ref(), *a, **k)
            setattr(conn, name, _guard(orig[name]))
        conn._pb_log_orig = orig
    return orig


def _paused(fn):
    def wrapper(self, *args, **kwargs):
        got = _PB_LOCK.acquire(timeout=LOCK_WAIT_S)
        try:
            _last_test_io[0] = time.monotonic()
            return fn(self, *args, **kwargs)
        finally:
            _last_test_io[0] = time.monotonic()
            if got:
                _PB_LOCK.release()

    wrapper._pb_log_paused = True
    return wrapper


_DEVICE_PB_ACTIONS = ("_set_model", "_set_brand", "_reset", "manualSetModel", "pb_healthcheck", "info")


def _wrap_method(cls, name: str) -> None:
    attr = getattr(cls, name, None)
    if isinstance(attr, property):
        if attr.fget is not None and not getattr(attr.fget, "_pb_log_paused", False):
            setattr(cls, name, property(_paused(attr.fget), attr.fset, attr.fdel, attr.__doc__))
    elif callable(attr) and not getattr(attr, "_pb_log_paused", False):
        setattr(cls, name, _paused(attr))


def _pause_during_pb_actions(device) -> None:
    """Hold the pb lock only in `button_running` and in the device's own pb actions (set model/brand, reset, info)."""
    _wrap_method(type(device), "button_running")
    for name in _DEVICE_PB_ACTIONS:
        _wrap_method(type(device), name)
    try:
        _wrap_method(type(device.button[0]), "button_running")
    except Exception:
        pass  # device without buttons


def _pending_writes(conn) -> int:
    try:
        return len(conn._entry._internals["r_w"].write_buffer)
    except Exception:
        return 0


def _payloads(frames):
    for frame in frames or []:
        try:
            yield bytes(frame[2])
        except Exception:
            continue


class _Session:
    """Polls the tester's pb stream from a daemon thread and keeps the samples in a Store."""

    def __init__(self, tester, name: str, store: Store, settings: dict) -> None:
        self.tester = tester
        self.name = name
        self.store = store
        self.settings = settings
        self.decoder: Optional[ho.CommandDecoder] = None
        self.banner_tries = 0
        self.stop = threading.Event()
        self.last_error = ""
        self.thread = threading.Thread(target=self._run, name="pb_logging", daemon=True)

    @property
    def device(self):
        return getattr(self.tester, "device", None)

    def _report(self, msg: str) -> None:
        if msg != self.last_error:
            self.last_error = msg
            log(msg)
            self.store.add_error(time.time(), msg)

    def _pb_conn(self):
        conn = getattr(self.device, "_conns", {}).get("pb")
        return conn if conn is not None and getattr(conn, "is_opened", False) else None

    def _query(self, conn, orig: dict, address: int):
        """One request/reply over the stream, same pattern as the device's own `info` property."""
        number = int(getattr(self.device, "DEVICE_NUMBER", 1))
        header = bytearray(getattr(self.device, "FRAME_HEADER", bytearray([105, 0, 0])))
        entry = getattr(conn, "_entry", None)
        # Test code (device.info, healthchecks) sets N_TRIES=1 and restores the value it read
        # outside our lock. Never restore a value read from the instance: use the class default
        # and keep the override only until the worker has picked up our request.
        default = getattr(type(entry), "N_TRIES", None) if entry is not None else None
        try:
            if default is not None and entry.N_TRIES != default:
                entry.N_TRIES = default  # stale value left behind by a race
            orig["discard"]()
            if default is not None:
                entry.N_TRIES = 1
            orig["write"]([(number, header, bytearray(address.to_bytes(2, "little")))])
            deadline = time.monotonic() + 0.2
            while _pending_writes(conn) and time.monotonic() < deadline:
                time.sleep(0.005)
            time.sleep(0.02)
            if default is not None:
                entry.N_TRIES = default
            time.sleep(REPLY_WAIT_S)
            return orig["read"](timeout=READ_TIMEOUT_S)
        finally:
            if default is not None:
                entry.N_TRIES = default
            try:
                conn.clear_exceptions()
            except Exception:
                pass

    def _pick_decoder(self, conn, orig: dict) -> bool:
        forced = self.settings["config_file"]
        board = self.settings["board"]
        path = None
        if forced:
            path = forced if os.path.isabs(forced) else os.path.join(ho.CONFIG_DIR, forced)
        else:
            if not board and self.banner_tries < BANNER_TRIES:
                self.banner_tries += 1
                board = ho.parse_banner(b"".join(_payloads(self._query(conn, orig, ho.INFO_ADDRESS))))
                if not board:
                    return False
            path = ho.find_config_for(board) if board else None
            if path is None:
                path = ho.find_config()
                _error(f"{board or 'no banner'}: no matching config, using newest local config" if path else
                       f"{board or 'no banner'}: no config in {ho.CONFIG_DIR}")
        if path is None:
            return False
        self.decoder = ho.CommandDecoder(path)
        self.store.set_decoder(self.decoder, os.path.basename(path), board or "")
        log(f"logging pb of {self.name} with {os.path.basename(path)}")
        return True

    def _handle(self, frames) -> bool:
        got_sample = False
        for payload in _payloads(frames):
            if len(payload) < 3:
                continue
            if int.from_bytes(payload[1:3], "little") == self.decoder.address:
                decoded = self.decoder.decode(payload[3:])
                if decoded is not None:
                    self.store.add_sample(time.time(), *decoded)
                    got_sample = True
            else:
                text = payload[3:].rstrip(b"\x00").decode("ascii", "replace")
                if len(text) >= 3 and all(c.isprintable() for c in text):
                    self.store.add_log(time.time(), "Log>" + text)
        if not got_sample:
            self._report("pb reply without usable data" + (f": {frames[0]!r:.120}" if frames else ""))
        else:
            self.last_error = ""
        return got_sample

    def _poll_once(self, conn) -> bool:
        """False when the pb did not answer (caller backs off so the tests are not slowed down)."""
        orig = _patch_stream(conn)
        if not _PB_LOCK.acquire(timeout=0.5):
            return True
        try:
            idle = time.monotonic() - _last_test_io[0] >= float(self.settings["idle_s"])
            if not idle or _pending_writes(conn) or not conn.is_opened:
                return True
            if self.decoder is None:
                return self._pick_decoder(conn, orig)
            return self._handle(self._query(conn, orig, self.decoder.address))
        finally:
            _PB_LOCK.release()

    def _run(self) -> None:
        _prepare_configs(self.settings)
        interval = float(self.settings["interval_s"])
        next_poll = 0.0
        while not self.stop.wait(0.1):
            if time.monotonic() < next_poll:
                continue
            next_poll = time.monotonic() + interval
            try:
                conn = self._pb_conn()
                if conn is not None and not self._poll_once(conn):
                    next_poll = time.monotonic() + ERROR_BACKOFF_S
            except (AttributeError, TypeError) as e:  # stream cannot be wrapped: do not risk the tests
                _error(f"pb stream not supported, logging stopped: {e}")
                return
            except Exception as e:  # pb busy / reconnecting: try again later
                self._report(f"{type(e).__name__}: {e}")
                next_poll = time.monotonic() + ERROR_BACKOFF_S
            self.store.autosave()

    def close(self) -> None:
        self.stop.set()
        self.store.save(copy=True)


_session: Optional[_Session] = None
_session_lock = threading.Lock()


def enable_for_run(local_dir: str, onedrive_dir: Optional[str], run_id: str) -> None:
    """Called by the GUI before the module processes start; they inherit the environment."""
    os.environ[ENV_DIR] = local_dir
    os.environ[ENV_ONEDRIVE] = onedrive_dir or ""
    os.environ[ENV_RUN_ID] = run_id


def disable_for_run() -> None:
    for key in (ENV_DIR, ENV_ONEDRIVE, ENV_RUN_ID):
        os.environ.pop(key, None)


def attach(tester, name: str) -> None:
    """Start logging over the tester's pb stream (once the DUT service connection exists). Never raises."""
    global _session
    local_dir = os.environ.get(ENV_DIR)
    if not local_dir:
        return
    try:
        _pause_during_pb_actions(tester.device)
    except Exception as e:  # logging still works without the pause
        _error(f"pb pause not installed: {e}")
    try:
        with _session_lock:
            if _session is not None and _session.name == name and _session.thread.is_alive():
                _session.tester = tester
                return
            if _session is not None:
                _session.close()
            settings = load_settings()
            run_id = os.environ.get(ENV_RUN_ID) or datetime.now().strftime("%Y%m%d_%H%M%S")
            store = Store(local_dir, os.environ.get(ENV_ONEDRIVE) or None, f"{run_id}_{name}", settings)
            _session = _Session(tester, name, store, settings)
            _session.thread.start()
    except Exception as e:
        _error(f"attach failed: {e}")


def flush() -> None:
    """Write the xlsx now (module processes may be killed after the run). Never raises."""
    try:
        if _session is not None:
            _session.store.save(copy=True)
    except Exception as e:
        _error(f"flush failed: {e}")


atexit.register(flush)
