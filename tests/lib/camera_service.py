"""RPI_web_camera is restarted only when the display does not answer.

Tester._set_up_device restarts dut_service and RPI_web_camera on every test class and on every hard reconnect. The
restart of the camera service closes every connection to it, so the live view of the camera shows 'Connection lost'.
`patch_camera_restart` leaves the camera service alone; `wait_display_ready` restarts it once, when the display
does not give a picture.
"""
from time import sleep

from tester import Tester

CAMERA_SERVICE = "RPI_web_camera"


def patch_camera_restart():
    """Tester._reset_supervisor_with_retry skips RPI_web_camera (every other service is reset as before)."""
    original = Tester._reset_supervisor_with_retry
    if getattr(original, "_camera_patch", False):
        return

    def _reset_supervisor_with_retry(self, program_name, attempts=3, delay=5.0):
        if program_name == CAMERA_SERVICE:
            return False
        return original(self, program_name, attempts, delay)

    _reset_supervisor_with_retry._camera_patch = True
    Tester._reset_supervisor_with_retry = _reset_supervisor_with_retry


def restart_camera_service(tester):
    print(f"[CAMERA] restarting {CAMERA_SERVICE}")
    try:
        # the original, not the patched _reset_supervisor_with_retry
        return tester.reset_service_supervisor(tester._testing_device, program_name=CAMERA_SERVICE)
    except Exception as ex:
        print(f"[CAMERA] restart of {CAMERA_SERVICE} failed: {ex}")
        return False


def grab_display_image(tester, exposure, attempts=3):
    """Grab a frame, reconnecting on failure and restarting the camera service only as a last resort."""
    display = tester.device.display[0]
    last_error = None
    for round_index in range(2):
        for attempt in range(attempts):
            try:
                if round_index or attempt:
                    try:
                        display.disconnect()
                    except Exception as ex:
                        print(f"[CAMERA] display disconnect failed: {ex}")
                    sleep(1)
                    display.connect()
                image = display.grab(exposure)
                if image is not None:
                    return image
                last_error = RuntimeError("display returned no image")
            except Exception as ex:
                last_error = ex
            print(f"[CAMERA] grab failed {attempt + 1}/{attempts} "
                  f"(round {round_index + 1}/2): {last_error}")
        if round_index == 0:
            if not restart_camera_service(tester):
                raise RuntimeError("Camera service restart failed after display capture failures") from last_error
            sleep(5)
    raise RuntimeError(f"Display capture failed after reconnect and camera service restart: {last_error}") from last_error


def wait_display_ready(tester, attempts=10, delay=2):
    """Connect the display and wait for the first picture; the camera service is restarted once if there is none."""
    display = tester.device.display[0]
    for round_index in range(2):
        for attempt in range(attempts):
            try:
                display.connect()
                if display.grab(-5) is not None:
                    return True
            except Exception as ex:
                print(f"⚠ display not ready {attempt + 1}/{attempts}: {ex}")
            try:
                display.disconnect()
            except Exception:
                pass
            sleep(delay)
        if round_index == 0:
            restart_camera_service(tester)
            sleep(5)  # the camera service needs a few seconds before it serves pictures
    print("⚠ display not ready after retries")
    return False
