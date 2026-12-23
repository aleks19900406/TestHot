"""PaddleOCR reader running in a separate process.

A native crash in the OCR library then kills only the worker; the calling test
gets a normal Python exception and the next call starts a fresh worker.

One worker serves all languages: starting a process, importing Paddle and loading the models takes 10-20 s,
so a worker per language made every language switch of the menu tests that slow. The readers of the
languages share their models per script group inside the worker.
"""
import importlib.util
import os
import gc
import pickle
import subprocess
import sys
import threading

_WORKER_PATH = os.path.abspath(__file__)
# the OCR runtime keeps growing; a fresh worker frees it all (the models are loaded again on demand)
# TESTER_OCR_RAM_MB / TESTER_OCR_MAX_CALLS lower the limits on machines that run several tests at once
WORKER_MAX_CALLS = int(os.environ.get("TESTER_OCR_MAX_CALLS", "1000"))
WORKER_RSS_LIMIT_MB = int(os.environ.get("TESTER_OCR_RAM_MB", "2500"))
# a hung worker is killed after this many seconds (a call after a restart also loads the models, hence the generous limits)
WORKER_CALL_TIMEOUT = float(os.environ.get("TESTER_OCR_TIMEOUT_S", "300"))
WORKER_INIT_TIMEOUT = max(WORKER_CALL_TIMEOUT, 900.0)


class OcrWorkerError(RuntimeError):
    pass


class _ParentGone(Exception):
    """The test process closed the pipe: the worker has nothing left to do."""

class _Worker:
    """The shared OCR process and the protocol with it."""

    def __init__(self):
        self._proc = None
        self._calls = 0
        self._lock = threading.RLock()

    def _too_big(self):
        if self._proc is None or self._proc.poll() is not None:
            return False
        if self._calls >= WORKER_MAX_CALLS:
            return True
        try:
            import psutil

            worker_mb = psutil.Process(self._proc.pid).memory_info().rss / 1024 ** 2
            return worker_mb > WORKER_RSS_LIMIT_MB
        except Exception:
            return False

    def _start(self):
        self._calls = 0
        # The worker gets its own valid stderr. When the test process has none (no console, redirected pipe), the
        # worker inherited a broken handle and every write failed with "[WinError 1] Incorrect function" -
        # model downloads (progress bars, logging) then failed on every source and reported "No model source".
        log = self._stderr_log()
        try:
            self._proc = subprocess.Popen(
                [sys.executable, _WORKER_PATH],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=log if log is not None else subprocess.DEVNULL,
            )
        finally:
            if log is not None:
                log.close()
        try:
            self._send(("ping",))
            self._recv(120)
        except OcrWorkerError:
            self.close()
            raise

    @staticmethod
    def _stderr_log():
        """Append-mode log of the worker (~/.tester/ocr_worker.log), None when it can not be opened."""
        try:
            folder = os.path.join(os.path.expanduser("~"), ".tester")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, "ocr_worker.log")
            if os.path.exists(path) and os.path.getsize(path) > 5 * 1024 * 1024:
                os.replace(path, path + ".old")
            return open(path, "ab")
        except OSError:
            return None

    def _send(self, message):
        pickle.dump(message, self._proc.stdin, protocol=pickle.HIGHEST_PROTOCOL)
        self._proc.stdin.flush()

    def _recv(self, timeout=None):
        """Answer of the worker. A hung worker (e.g. stuck in a native call when the machine is out of memory) would
        block the test for ever, so after `timeout` seconds it is killed and the call fails; the next call starts a new one."""
        box = {}
        proc = self._proc

        def read():
            try:
                box["value"] = pickle.load(proc.stdout)
            except BaseException as ex:  # noqa: BLE001 - handed over to the calling thread
                box["error"] = ex

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        reader.join(timeout)
        if reader.is_alive():
            try:
                proc.kill()
            except Exception:
                pass
            raise OcrWorkerError(f"OCR worker did not answer in {timeout:.0f} s and was killed")
        if "error" in box:
            raise box["error"]
        status, payload = box["value"]
        if status != "ok":
            raise OcrWorkerError(payload)
        return payload

    def request(self, message, langs=""):
        with self._lock:
            try:
                if self._too_big():
                    self.close()
                if self._proc is None or self._proc.poll() is not None:
                    self._start()
                self._calls += 1
                self._send(message)
                # the first use of a language loads (and maybe downloads) its models
                return self._recv(WORKER_INIT_TIMEOUT if message[0] in ("init", "attr") else WORKER_CALL_TIMEOUT)
            except OcrWorkerError:
                raise
            except Exception as ex:
                code = self._proc.poll() if self._proc is not None else None
                self.close()
                raise OcrWorkerError(
                    f"OCR worker crashed for {langs} (exit code {code}): {ex!r}"
                ) from ex

    def close(self):
        with self._lock:
            proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        try:
            proc.stdout.close()
        except Exception:
            pass


_WORKER = _Worker()


class RemoteOcr:
    """Proxy with the PaddleReader interface (any method call is forwarded to the worker)."""

    def __init__(self, language):
        self._langs = str(language)

    @property
    def has_fast(self):
        """PaddleReader.has_fast of the worker: True when a quick reading with light models is possible."""
        return bool(_WORKER.request(("attr", self._langs, "has_fast"), self._langs))

    def close(self):
        """Nothing to free: the worker is shared by all languages (see close_all_readers)."""

    def warm_up(self):
        """Create the reader now so a failure is reported at language selection."""
        _WORKER.request(("init", self._langs), self._langs)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        def call(*args, **kwargs):
            return _WORKER.request(("call", self._langs, name, args, kwargs), self._langs)

        return call


_READERS = {}


def close_all_readers():
    """Stop the OCR worker process so its RAM is returned to the OS."""
    _WORKER.close()
    _READERS.clear()


def set_language_remote(test, language):
    """Shared TestCase.set_language body: one worker for all languages, failures stay local to the test."""
    langs = str(language).strip().upper()
    key = langs
    failed = test.__dict__.setdefault("_ocr_failed", set())
    if key in failed:
        test.readerEasyOcr = None
        return False
    reader = _READERS.get(key)
    if reader is None:
        reader = RemoteOcr(langs)
        try:
            reader.warm_up()
        except Exception as ex:
            failed.add(key)
            test.readerEasyOcr = None
            print(f"[OCR] set_language failed for '{langs}': {ex}")
            return False
        _READERS[key] = reader
    test.readerEasyOcr = reader
    test.default_lang = key
    return True


def _worker_main():
    # keep the protocol stream clean: library prints go to stderr
    protocol_in = sys.stdin.buffer
    protocol_out = os.fdopen(os.dup(1), "wb")
    try:
        os.dup2(2, 1)
    except OSError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
    sys.stdout = sys.stderr
    # script dir (lib/) must not shadow modules imported by the OCR libraries
    sys.path[:] = [p for p in sys.path if os.path.abspath(p) != os.path.dirname(_WORKER_PATH)]

    # paddle_reader has no package dependencies, so it is loaded by path to avoid importing the whole tester package
    tester_dir = importlib.util.find_spec("tester").submodule_search_locations[0]
    spec = importlib.util.spec_from_file_location(
        "paddle_reader", os.path.join(tester_dir, "helpers", "unittest_addons", "paddle_reader.py")
    )
    paddle_reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(paddle_reader)

    readers = {}  # language -> reader; the models are shared per script group inside paddle_reader
    handled = 0

    def reader_for(language):
        reader = readers.get(language)
        if reader is None:
            reader = readers[language] = paddle_reader.get_reader(language)
        return reader

    def reply(status, payload):
        try:
            pickle.dump((status, payload), protocol_out, protocol=pickle.HIGHEST_PROTOCOL)
            protocol_out.flush()
        except (OSError, ValueError) as ex:
            # the test process is gone (e.g. the tests were stopped): nobody waits for the answer
            raise _ParentGone() from ex

    while True:
        try:
            message = pickle.load(protocol_in)
        except (EOFError, OSError, pickle.UnpicklingError):
            return
        try:
            kind = message[0]
            if kind == "ping":
                reply("ok", None)
            elif kind == "init":
                reader_for(message[1])
                reply("ok", None)
            elif kind == "attr":
                reply("ok", getattr(reader_for(message[1]), message[2]))
            else:
                _, language, name, args, kwargs = message
                reply("ok", getattr(reader_for(language), name)(*args, **kwargs))
                handled += 1
                if handled % 20 == 0:
                    gc.collect()
        except _ParentGone:
            return
        except Exception as ex:
            try:
                reply("err", f"{type(ex).__name__}: {ex}")
            except _ParentGone:
                return
            if "PDX has already been initialized" in str(ex):
                # the first import of paddlex failed half way (usually out of memory); every later attempt in
                # this process fails the same way, so exit and let the next call start a clean worker
                return


if __name__ == "__main__":
    try:
        import faulthandler

        faulthandler.enable()
    except Exception:
        pass
    _worker_main()
