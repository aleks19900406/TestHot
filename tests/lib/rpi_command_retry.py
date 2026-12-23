"""Retry of the RPi commands of the Elements display (touch, button, slide, language) that got no valid answer.

The command is sent again after a short pause; from the second retry the connection to the RPi is opened again first.
A command without an answer may have been executed, so a retry can press the key twice; a test that fails with
'no valid response' is worse than that.
"""
from time import sleep

from tester._device._bio25._device import Bio25Elements

RETRIES = 3
RETRY_DELAY = 3.0


def install_rpi_command_retry():
    original = Bio25Elements._send_checked
    if getattr(original, "_rpi_retry", False):
        return

    def _send_checked(self, action, **params):
        for attempt in range(RETRIES + 1):
            try:
                return original(self, action, **params)
            except RuntimeError as ex:
                if "no valid response" not in str(ex) or attempt == RETRIES:
                    raise
                print(f"[RPI] '{action}' got no valid response, retry {attempt + 1}/{RETRIES}", flush=True)
                sleep(RETRY_DELAY * (attempt + 1))
                if attempt >= 1:
                    try:
                        self.device_connect()
                    except Exception as connect_ex:
                        print(f"[RPI] connect before the retry failed: {connect_ex}", flush=True)

    _send_checked._rpi_retry = True
    Bio25Elements._send_checked = _send_checked
