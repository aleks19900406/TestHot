import logging
import os
import sys
import xmlrpc.client
from time import sleep, time

import yaml
from tester import Tester
from tester._clients.das import DAS
from tester._clients.dut import DUTServiceError
from tester._clients.request_response_client import RequestResponseClient
from tester.helpers.fileio import file_by_tag_and_extension
from lib.camera_service import wait_display_ready
from lib.steam_reduction import DAS_LOCK, steam_pause

DAS_PORT = 50002
SUPERVISOR_PORT = 9001
PROBE_TIMEOUT = 3.0
TAKEOVER_ROUNDS = 5


class _TimeoutTransport(xmlrpc.client.Transport):
    def make_connection(self, host):
        connection = super().make_connection(host)
        connection.timeout = 5
        return connection


def _supervisor(ip):
    return xmlrpc.client.ServerProxy(
        f"http://user:pass@{ip}:{SUPERVISOR_PORT}/RPC2", transport=_TimeoutTransport()
    )


def ensure_dut_service(ip):
    """Start dut_service if stopped/FATAL; Tester.set_up restarts it only when it is RUNNING."""
    print(f"[DUT] ensure dut_service on {ip}", flush=True)
    server = _supervisor(ip)
    try:
        state = server.supervisor.getProcessInfo("dut_service")["statename"]
        print(f"[DUT] dut_service state: {state}", flush=True)
        if state in ("RUNNING", "STARTING"):
            return
        print(f"[DUT] dut_service is {state} -> starting")
        server.supervisor.startProcess("dut_service")
    except Exception as ex:
        print(f"[DUT] ensure dut_service: {ex}")


def _new_client(das, connect_timeout):
    das.disconnect()
    das._client = RequestResponseClient(
        das._ip, das._port, connect_timeout=connect_timeout, auto_reconnect_once=False
    )
    return das._client


def _das_answers(das):
    # a single-client das_service accepts a second connection but never replies
    client = das._client
    sock = getattr(client, "_client", None)
    if sock is None:
        return False
    try:
        sock.settimeout(PROBE_TIMEOUT)
        res = client.request({"group": "main", "mode": "get"})
        return isinstance(res, dict) and res.get("status") == "OK"
    except Exception:
        return False
    finally:
        try:
            sock.settimeout(client._io_timeout)
        except Exception:
            pass


def _connect_das(das, connect_timeout, quiet=False):
    try:
        _new_client(das, connect_timeout).connect()
    except Exception as ex:
        if not quiet:
            print(f"[DAS] connect: {ex}")
        return False
    return _das_answers(das)


def _restart_das(ip):
    server = _supervisor(ip)
    try:
        print(f"[DAS] stopProcess('das_service') -> {server.supervisor.stopProcess('das_service')}")
    except Exception as ex:
        print(f"[DAS] stopProcess: {ex}")
    try:
        # wait=False: startProcess blocks until RUNNING and the other client would grab the port meanwhile
        print(f"[DAS] startProcess('das_service') -> {server.supervisor.startProcess('das_service', False)}")
    except Exception as ex:
        print(f"[DAS] startProcess: {ex}")


def _spin_connect(das, seconds):
    """Connect the moment the port opens. True = answered; False = refused all the time or someone else holds the slot."""
    deadline = time() + seconds
    while time() < deadline:
        if _connect_das(das, PROBE_TIMEOUT, quiet=True):
            return True
        if getattr(das._client, "_client", None) is not None:
            return False  # accepted but silent: the other client won this round
        sleep(0.02)
    return False


def _ensure_das(das, origin=""):
    """Connect and verify DAS; if it does not answer restart das_service until this client wins the slot."""
    print(f"[DAS] takeover start ({origin}) {das._ip}:{das._port}")
    started = time()
    ready = _das_answers(das) or _connect_das(das, PROBE_TIMEOUT)
    if ready:
        print(f"[DAS] takeover: DAS answered without restart ({time() - started:.1f}s)")
    else:
        for attempt in range(1, TAKEOVER_ROUNDS + 1):
            print(f"[DAS] no answer, another client is probably connected -> restart {attempt}/{TAKEOVER_ROUNDS}")
            _restart_das(das._ip)
            ready = _spin_connect(das, 15.0)
            print(f"[DAS] restart {attempt}: {'won the slot' if ready else 'lost the slot'} ({time() - started:.1f}s)")
            if ready:
                break
    if not ready:
        das.disconnect()
        return False
    das._client._connect_timeout = RequestResponseClient.CONNECT_TIMEOUT
    das._down_until = 0.0
    return True


def _das_connect(self):
    # replaces DAS.connect: a plain disconnect/connect lets the other client take the single slot
    if getattr(self._client, "_client", None) is not None:
        raise RuntimeError("client is already connected")
    if not _ensure_das(self, "DAS.connect"):
        raise RuntimeError(f"DAS takeover failed: das_service on {self._ip} does not answer")


def _set_up_das(self, config_root_path):
    """Replacement for Tester._set_up_das."""
    config_dir = os.path.join(config_root_path, "das_config")
    file = file_by_tag_and_extension(config_dir, self.device.type_str, "yml")
    logging.info("DAS CONFIG FILE: %s", file)
    with open(file, "r") as f:
        config = yaml.load(f, Loader=yaml.Loader)

    das = self.das
    if not _ensure_das(das, "Tester._set_up_das"):
        raise RuntimeError(f"DAS takeover failed: das_service on {self._testing_device} does not answer")
    try:
        das.configure(config)
    except Exception as ex:
        das.disconnect()
        raise RuntimeError("Error during DAS configuration") from ex


def traced_set_up(set_up, dump_after=60):
    print("[SETUP] Tester.set_up start", flush=True)
    try:
        set_up()
    finally:
        print("[SETUP] Tester.set_up end", flush=True)


def _restart_dut_service(ip):
    server = _supervisor(ip)
    print(f"[DUT] restarting dut_service on {ip}", flush=True)
    try:
        server.supervisor.stopProcess("dut_service")
    except xmlrpc.client.Fault as ex:
        if ex.faultCode != 70:  # Supervisor NOT_RUNNING: still try to start the service.
            raise
        print(f"[DUT] dut_service already stopped: {ex}", flush=True)
    server.supervisor.startProcess("dut_service")


def is_dut_response_timeout(error):
    return isinstance(error, DUTServiceError) and "Timed out while waiting for response" in str(error)


def rebind_recovered_device(owner):
    tester = owner.tester
    owners = (owner,) if isinstance(owner, type) else (owner.__class__, owner)
    for target in owners:
        target.t = tester
        target.device = tester.device
        target.w = tester.walker
        target.executor = tester.executor
    if not wait_display_ready(tester):
        raise RuntimeError("Display not ready after DUT reconnection")


def recover_dut_after_reset(owner, error):
    """Rebuild the device after a DUT timeout during power-cycle recovery."""
    print(f"[DUT] reconnect after digital-box reset timed out: {error}; rebuilding device once", flush=True)
    config_root = os.environ.get("TEST_CONF_DIR")
    if not config_root:
        raise RuntimeError("Missing TEST_CONF_DIR") from error
    tester = owner.tester
    tester.device._dut.disconnect()
    ensure_dut_service(tester._testing_device)
    tester._set_up_device(config_root)
    tester._set_up_walker()
    rebind_recovered_device(owner)


def reset_das_and_dut_services(owner):
    """Restart das_service and dut_service on the RPi and connect to both again, e.g. after an oven error.

    The DAS settings (digital pots, outputs) are lost with the restart; the power cycle that follows sets them.
    """
    config_root = os.environ.get("TEST_CONF_DIR")
    if not config_root:
        raise RuntimeError("Missing TEST_CONF_DIR")
    tester = owner.tester
    ip = tester._testing_device
    print(f"[RESET] restarting das_service and dut_service on {ip}", flush=True)
    with steam_pause(), DAS_LOCK:  # the steam reduction thread must not use the DAS meanwhile
        for client in (tester.device._dut, tester.das):
            try:
                client.disconnect()
            except Exception as ex:
                print(f"[RESET] disconnect failed: {ex}", flush=True)
        _restart_das(ip)
        sleep(3)
        tester._set_up_das(config_root)  # connects to the restarted das_service and configures it
        ensure_dut_service(ip)
        tester._set_up_device(config_root)  # restarts dut_service and creates the device again
        tester._set_up_walker()
        rebind_recovered_device(owner)
    print("[RESET] das_service and dut_service restarted", flush=True)


def _patch_dut_setup_recovery():
    """Retry device setup once after a DUT response timeout, rebuilding all streams."""
    original = Tester._set_up_device
    if getattr(original, "_dut_setup_recovery", False):
        return

    def _set_up_device(self, config_root_path):
        for attempt in range(2):
            try:
                return original(self, config_root_path)
            except DUTServiceError as ex:
                if "Timed out while waiting for response" not in str(ex):
                    raise
                # configure() may fail before device.disconnect() is allowed.
                self.device._dut.disconnect()
                if attempt == 1:
                    raise
                print(f"[DUT] device setup timed out: {ex}; retrying the same model once", flush=True)
                _restart_dut_service(self._testing_device)

    _set_up_device._dut_setup_recovery = True
    Tester._set_up_device = _set_up_device


def patch_tester():
    Tester._set_up_das = _set_up_das
    DAS.connect = _das_connect
    _patch_dut_setup_recovery()
    print("[DAS] takeover patch active (Tester._set_up_das, DAS.connect)")
