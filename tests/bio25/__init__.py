# -----------------------------
# Standard library imports
# -----------------------------
import operator
import os
import re
import sys
from datetime import datetime
from random import randint
from threading import Timer
from time import sleep, time
import faulthandler
import gc
from tester.helpers.unittest_addons import ocr_to_string
from tester._clients.send_command_RPI import send_command
# -----------------------------
# Third‑party imports
# -----------------------------
import cv2
import matplotlib.pyplot as plt
import numpy as np
import unicodedata
import xlrd
from lxml import etree
from PIL import Image
from lib.stitcher import stitch_image_arrays
from lib.remote_ocr import set_language_remote, close_all_readers
from lib.stall_guard import StallGuardMixin
from lib.camera_service import wait_display_ready, patch_camera_restart
from lib.das_takeover import ensure_dut_service, is_dut_response_timeout, patch_tester, recover_dut_after_reset, reset_das_and_dut_services, traced_set_up
from lib.rpi_command_retry import install_rpi_command_retry
from lib.heater_wait import display_html, wait_for_heaters
from lib.exposure_retry import read_right_with_other_exposure
from lib.steam_reduction import install_das_lock, start_steam_watcher, steam_pause, steam_pulse, steam_signal_seen, stop_steam_watcher
from tester._clients.dut import DUTServiceError

patch_tester()
install_das_lock()
install_rpi_command_retry()
patch_camera_restart()
# -----------------------------
# Tester framework imports
# -----------------------------
from tester import DEVICE_CLASS_COLLECTION, DeviceFamily, Executor, Tester
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from tester.helpers.reader import Engine
from tester.helpers.reader.engine import TesseractReader
from tester.helpers.reader.led_reader import ReaderError
from tester.helpers.reader.text_comparator import TextComparator
from tester.helpers.unittest_addons import (
    DeviceTestCase,
    LedDisplayBase,
    MatrixDisplay,
    numpy_array2html_image,
)

# -----------------------------
# Project‑specific imports
# -----------------------------
from bio25.data import (
    DATA_ROOT,
    SELECT_EXECUTOR,
    CAMERA_ENABLE,
    SPECIAL_CASES,
    SPECIAL_CASES_ELEMENTS,
    INFO_NODE_LENGHT,
    TEMP_RANGE,
)

# Native crash (0xC0000005) prints the faulting stack to stderr instead of dying silently
try:
    faulthandler.enable()
except Exception:
    pass

# Process-wide OCR engines; unittest builds a new TestCase per test, so per-instance caches never reuse them
_TESSERACT_READER = None

def _get_tesseract_reader():
    global _TESSERACT_READER
    if _TESSERACT_READER is None:
        _TESSERACT_READER = TesseractReader(preprocessing=True)
    return _TESSERACT_READER

# digital box switch table per device type (read from excel only once)
_DIGITAL_BOX_OUTPUT = {}
# -----------------------------
# Logging
# -----------------------------
import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    force=True  # <-- reconfigures even if logging was already set
)
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")
DISPLAY = [320,124]
df = DeviceFamily.BIO25
dc = DEVICE_CLASS_COLLECTION[df]
DEFAULT_TEXT_COMPARATOR = TextComparator(replacements=
            {
                "\n": {
                    " ",
                },
                "l": {
                    "I",
                },
                "o": {
                    "O",
                },
                "0": {
                    "O",
                },
                "I": {
                    "l",
                },
                " ":{
                    ""
                },
                "-":{
                    "–"
                }
            },
            removals=
            {"-\n", "—\n"},
        )
image_counter = 0
image_check = 0
FIRST_RELAY = 0
LAST_RELAY  = 24
POWER_OFF_TIME = 15  # s the electronics stays off in a power cycle (DAS main 0 -> 1)
LONG_POWER_OFF_TIME = 20  # CraftF and Elements (same PB board): the capacitors must discharge completely, else the electronics does not start again
LONG_POWER_OFF_TYPES = ('CraftF', 'Elements')
MANUAL_LANG =["en","nl","de","fr","it","es","da","no","fi","sv","sl","sr","ru","zh-CN","zh-TW","cs","sk","pt","lv","lt","pl","hr","et","uk"]

class DishesColsDuration:
    COL_CODE = 0
    COL_NAME = 1
    COL_PREPARATION = 2
    COL_MODEL = 3
    COL_CAVITY = 4
    COL_SHELF = 5
    COL_CONTAINER = 6
    COL_BROWNING = 7
    COL_TYPE = 8
    COL_STEP = 9
    COL_LEVEL_TYPE = 10
    COL_DURATION_1 = 11
    COL_STEAM_1 = 12
    COL_STEAM_2 = 13
    COL_LEVEL = 14
    COL_QTY = 15
    COL_TYPE_SETTINGS = 16
    COL_DURATION = 17
    COL_HEATING = 18
    COL_TEMP = 19

def test_base_factory(
    type: dc.Type,
    model: dc.ModelG,
    brand: dc.Brand,
):
    TestCaseBase = DeviceTestCase[df, (type, model, brand)]
    class TestBaseBio25(StallGuardMixin, TestCaseBase):
        tester: Tester
        _setup_error = None

        @classmethod  
        def setUpClass(cls):
            cls._setup_error = None

            try:
                ensure_dut_service(os.environ.get("TEST_DEV", "127.0.0.1"))
                traced_set_up(super().setUpClass)
                # ✅ vzemi poti iz GUI
                config_root = os.environ.get("TEST_CONF_DIR")
                data_root = os.environ.get("TEST_DATA_DIR")
                
                if not config_root or not data_root:
                    raise RuntimeError("Missing TEST_CONF_DIR or TEST_DATA_DIR")


                cls.t = cls.tester
                cls.w = getattr(cls.tester, "walker", None)
                cls.device = cls.tester.device
                cls.executor = cls.tester.executor

                cls.rpi_services_watchdog()

                if cls.tester.doc.type_str in ('Elements', 'CraftF'):
                    start_steam_watcher(cls.tester)

                if hasattr(cls.tester.device, "display"):
                    cls._wait_display_ready()

                if hasattr(cls.tester.doc, "start_background_parsing"):
                    cls.tester.doc.start_background_parsing()
                else:
                    print("ℹ doc has no start_background_parsing → skipping")


            except Exception as e:
                import traceback

                cls._setup_error = e

                print("\n" + "=" * 80)
                print("[SETUP ERROR]")
                traceback.print_exc()
                print("=" * 80 + "\n")
        @classmethod
        def _wait_display_ready(cls, attempts=10, delay=2):
            # RPI_web_camera is restarted only when the display does not give a picture (see lib/camera_service.py)
            wait_display_ready(cls.tester, attempts, delay)

        @classmethod
        def recover_dut_services(cls):
            print("[WARNING] restarting RPi services…")

            # 1) Reset RPi power via DAS
            #das = cls.tester.das
            #das.main = 0
            #sleep(3)
            #das.main = 1

            # Wait for Linux + services to boot
            #sleep(10)

            # 2) Reset tester side sockets
            try:
                cls.tester.device.disconnect()
            except Exception as e:
                print("[WARNING] device_disconnect failed:", e)

            sleep(1)

            # 3) Try reconnect multiple times
            for i in range(3):
                try:
                    cls.tester.device.connect()
                    print("[INFO] RPi services recovered successfully.")
                    return
                except Exception as e:
                    print(f"[ERROR] Reconnect attempt {i+1}/3 failed:", e)
                    sleep(2)

            print("[CRITICAL] Could not recover RPi services after 3 retries!")
        @classmethod
        def recover_das_service(cls):
            print("[WARNING] Restarting DAS service…")

            # 1) Disconnect DAS API
            try:
                cls.tester.das.disconnect()
            except Exception as e:
                print("[WARNING] das_disconnect failed:", e)

            sleep(1)

            # 2) Try reconnect multiple times
            for i in range(3):
                try:
                    cls.tester.das.connect()
                    print("[INFO] DAS service recovered successfully.")
                    return
                except Exception as e:
                    print(f"[ERROR] DAS reconnect attempt {i+1}/3 failed:", e)
                    sleep(2)

            print("[CRITICAL] Could not recover DAS service after 3 retries!")
        @classmethod
        def rpi_services_watchdog(cls):
            # ker je to classmethod, vedno uporabljamo cls.tester in cls.recover_xxx
            lb_ok = True
            pb_ok = True
            if cls.tester.doc.type_str != 'Elements':
                lb_ok  = cls.tester.device.lb_healthcheck()
                pb_ok  = cls.tester.device.pb_healthcheck()
            das_ok = cls.tester.das.das_healthcheck()

            # Debug izpis (vedno varno)
            print(f"[WATCHDOG] LB={lb_ok}, PB={pb_ok}, DAS={das_ok}")

            # 1) PB / LB servis ne odgovarjata → reset device services
            if not lb_ok or not pb_ok:
                print("[ERROR] Device services are not responsive. Restarting device services...")
                cls.recover_dut_services()

            # 2) DAS ne odgovarja → reset DAS servisa
            if not das_ok:
                print("[ERROR] DAS service is unresponsive! Attempting DAS recovery...")
                cls.recover_das_service()
               
        def set_language(self, language: str) -> bool:
            # reader lives in its own process; a native crash there only fails the current test
            return set_language_remote(self, language)

        def run(self, result=None):
            try:
                super().run(result)
            except Exception as e:
                print("[UNIVERSAL ERROR CATCHER]", e)

                # ❌ odstranimo watchdog tukaj

                if result is not None:
                    result.addError(self, sys.exc_info())

        def _ensure_das_ready(self, timeout=20):
            from time import sleep, time
            import os

            config_root = os.environ.get("TEST_CONF_DIR")

            if not config_root:
                raise RuntimeError("Missing TEST_CONF_DIR")

            start = time()
            last_error = None

            while time() - start < timeout:
                try:
                    if self.tester.das.das_healthcheck():
                        return True
                except Exception as ex:
                    last_error = ex
                    print(f"⚠ DAS healthcheck failed: {ex}")

                try:
                    print("🔁 Reinitializing DAS...")
                    try:
                        self.tester.das.disconnect()
                    except Exception:
                        pass

                    self.tester._set_up_das(config_root)

                    if self.tester.das.das_healthcheck():
                        print("✅ DAS recovered")
                        return True

                except Exception as ex:
                    last_error = ex
                    print(f"⚠ DAS reinit failed: {ex}")

                sleep(2)

            raise RuntimeError(f"DAS not ready: {last_error}")
        
        def _elements_grill_on(self):
            # Elements: GRILL must stay at 1 all the time, otherwise the oven reports error 20
            if self.tester.doc.type_str == 'Elements':
                self.tester.das.digital_out[self.switch('GRILL')] = 1

        def _elements_steam_switch_on(self):
            # Elements: digital_out[7] is 1 before the electronics is switched on
            if self.tester.doc.type_str == 'Elements':
                self.tester.das.digital_out[7] = 1

        def _reconnect_device(self):
            self._ensure_das_ready(timeout=20)

            config_root = os.environ.get("TEST_CONF_DIR")

            if not config_root:
                raise RuntimeError("Missing TEST_CONF_DIR")

            for _ in range(3):
                try:
                    try:
                        self.tester.device.disconnect()
                    except Exception:
                        pass

                    self.tester._create_new_device()
                    self.tester._set_up_device(config_root)

                    self.tester._set_up_walker()

                    self.t = self.tester
                    self.w = self.tester.walker
                    self.device = self.tester.device
                    self.executor = self.tester.executor

                    self.tester.device.display[0].connect()

                    sleep(1)

                    return

                except Exception as ex:
                    print(f"retry fail: {ex}")
                    sleep(2)

            raise RuntimeError("Device reconnect failed")
        
        def _device_healthcheck(self):
            try:
                device = self.tester.device

                # Elements nima LB/PB
                if self.tester.doc.type_str == "Elements":
                    return True

                ok = True

                if "lb" in device._conns:
                    ok &= device.lb_healthcheck()

                if "pb" in device._conns:
                    ok &= device.pb_healthcheck()

                return ok

            except Exception as ex:
                print(f"[ERROR] Device healthcheck exception: {ex}")
                return False

        def tearDown(self):
            # test results keep references to images; free what is unreachable after every test
            try:
                super().tearDown()
            finally:
                gc.collect()

        @classmethod
        def tearDownClass(cls):
            stop_steam_watcher()
            close_all_readers()
            super().tearDownClass()

        def setUp(self):
            if getattr(self.__class__, "_setup_error", None):
                err = self.__class__._setup_error
                print(f"[SKIP] SetupClass failed: {err}")
                self.skipTest(f"SetupClass failed: {err}")
 
           
            self._ensure_das_ready(timeout=20)
            self._elements_grill_on()

            if (
                self.tester.doc.type_str != "Elements"
                and not self._device_healthcheck()
            ):
                self._reconnect_device()
            else:
                if hasattr(self.tester.device, "display"):
                    try:
                        self.tester.device.display[0].connect()
                    except Exception as ex:
                        print("⚠ display connect skipped/failed:", ex)

            # once per test class; needs an instance, so it cannot run in setUpClass
            klass = self.__class__
            if not klass.__dict__.get("_begin_done"):
                klass._begin_done = True
                try:
                    self.device_off_begin()
                except Exception as e:
                    import traceback
                    klass._setup_error = e
                    print("[SETUP ERROR]")
                    traceback.print_exc()
                    self.skipTest(f"device_off_begin failed: {e}")
            """
            from time import sleep
            import os
            # ✅ pomembneje: zagotovi DAS pred testom
            self._ensure_das_ready(timeout=20)
            
            if self.tester.doc.type_str == "Elements":
                print("ℹ Elements → skip device reconnect")
                return

            config_root = os.environ.get("TEST_CONF_DIR")

            if not config_root:
                raise RuntimeError("Missing TEST_CONF_DIR")

            for i in range(3):
                try:
                    print(f"🔌 HARD reconnect attempt {i + 1}")

                    try:
                        self.tester.device.disconnect()
                    except Exception:
                        pass

                    self.tester._create_new_device()
                    self.tester._set_up_device(config_root)

                    self.tester._set_up_walker()
                    self.t = self.tester
                    self.w = self.tester.walker
                    self.device = self.tester.device
                    self.executor = self.tester.executor
                    print("✅ walker rebound")

                    self.tester.device.display[0].connect()
                    print("✅ display connected")

                    # ✅ mali stabilizacijski delay
                    sleep(1)

                    print("✅ device reconnected")
                    return

                except Exception as e:
                    print(f"retry fail: {e}")
                    sleep(2)

            raise RuntimeError("Device reconnect failed")
            """
        
        def _steam_reduction_pulse(self, timeout=60):
            """Invert digital_out[7] for 3 s and put it back, as soon as the oven asks for the steam reduction.

            Without the request (digital_in[20]) within the timeout nothing is switched. The background watcher
            does not touch the DAS meanwhile (lib/steam_reduction.py).
            """
            das = self.tester.das
            with steam_pause():
                end = time() + timeout
                while time() < end:
                    if steam_signal_seen(das, attempts=3):
                        steam_pulse(das)
                        return
                    sleep(0.4)
            print(f"[STEAM] digital_in[20] not seen in {timeout}s -> no steam reduction")

        def steam_reduction_begin(self):
            if self.tester.doc.type_str in ["CraftF", "Elements"]:
                self._steam_reduction_pulse()

        def elements_begin_once(self):
            # Runs elements_begin() only in the first test of a run; modules are separate processes, so the run (parent PID) is kept in a file
            run_key = os.environ.get("PB_LOGGING_RUN_ID") or f"ppid_{os.getppid()}"
            state_file = os.path.join(os.path.expanduser("~"), ".tester", "bio25_elements_begin.txt")
            try:
                with open(state_file, "r", encoding="utf-8") as f:
                    last_key = f.read().strip()
            except OSError:
                last_key = None
            if last_key == run_key:
                print("[INFO] elements_begin already done in this run -> skipping")
                return
            self.elements_begin()
            os.makedirs(os.path.dirname(state_file), exist_ok=True)
            with open(state_file, "w", encoding="utf-8") as f:
                f.write(run_key)
        
        def apply_model_settings_if_changed(self):
            # Model swap resets the UI settings; the last model is kept in a file because each module runs in its own process
            if self.tester.doc.type_str == 'Elements':
                self.elements_begin_once()
                return False
            model_id = f"{self.tester.doc.type_str}_{self.tester.doc.model.name}"
            state_file = os.path.join(os.path.expanduser("~"), ".tester", "bio25_last_model.txt")
            try:
                with open(state_file, "r", encoding="utf-8") as f:
                    last_model = f.read().strip()
            except OSError:
                last_model = None
            if last_model == model_id:
                print(f"[INFO] Model {model_id} unchanged -> skipping UI settings setup")
                return False
            print(f"[INFO] Model changed ({last_model} -> {model_id}) -> UI settings setup")
            ui_settings_done = self.__dict__.pop('_ui_settings_done', False)  # finish_start_up_screen did it after this reset
            self.start_up_screen_begin()
            if not ui_settings_done:
                self._ui_settings_setup()
            os.makedirs(os.path.dirname(state_file), exist_ok=True)
            with open(state_file, "w", encoding="utf-8") as f:
                f.write(model_id)
            return True
        
        def power_off_time(self):
            return LONG_POWER_OFF_TIME if self.tester.doc.type_str in LONG_POWER_OFF_TYPES else POWER_OFF_TIME

        def _power_cycle_off(self, *args, **kwargs):
            # the steam reduction thread stays away from the DAS during the whole power cycle
            with steam_pause():
                return self._power_cycle_off_unlocked(*args, **kwargs)

        def _power_cycle_off_unlocked(self, lang='en', steam_reduction=None, apply_settings=False, on_error=None, check_steam_error=False):
            # single power-off/on routine shared by device_off and device_off_begin
            das = self.tester.das
            device_type = self.tester.doc.type_str

            def settle():
                self.finish_start_up_screen()  # the start up screen comes back after every reset until it is finished
                if device_type not in ('CraftF', 'Elements'):
                    steam_reduction()
                if device_type == 'Elements':
                    if check_steam_error:
                        try:
                            self._check_steam_reduction_error()
                        except RuntimeError as ex:
                            print(f"[WARNING] Steam reduction error check failed: {ex}")
                            print("[WARNING] Continuing despite image capture failure...")
                    sleep(15)
                if apply_settings:
                    if device_type == 'Elements':
                        self.ensure_elements_model()
                    model_changed = self.apply_model_settings_if_changed()
                    if model_changed and device_type in ('CraftF', 'CraftG'):
                        # after a model swap CraftF/CraftG need the electronics switched off a second time
                        self.tester.das.main = 0
                        sleep(self.power_off_time())
                        self.tester.das.main = 1
                        if device_type == 'CraftF':
                            steam_reduction()
                        sleep(20)
                        self.finish_start_up_screen()
                if device_type == 'Elements':
                    model = self.tester.device.ModelE(self.tester.device.info.model).name
                else:
                    model = self.tester.device.Model(self.tester.device.info.model).name
                self._set_language(lang)
                self.pyro_lock(model)

            try:
                das.set_digital_pot([1,0],83) # 27C # pt1000
                das.set_digital_pot([1,1,2,3],0)
                das.set_digital_pot([2,1],200) # steam
                das.set_digital_pot([2,0,2,3],0)
                das.set_digital_pot([3,0],83) # 27C # pt1000 grill
                das.set_digital_pot([3,1,2,3],0)
                self._elements_grill_on()
                das.main = 0
                sleep(self.power_off_time()) # device must stay off long enough
                self._elements_steam_switch_on()
                das.main = 1
                self._elements_grill_on()
                if device_type == 'CraftF':
                    steam_reduction()
                elif device_type == 'Elements':
                    self.steam_reduction_begin()
                das.digital_out[self.switch('TANK')] = 1 # tank read
                das.digital_out[self.switch('DOOR')] = 0 # door
                das.digital_out[self.switch('DOOR_LOCK')] = 0 # lock
                das.digital_out[self.switch('W_OPEN')] = 0 # w/open
                das.digital_out[self.switch('W_CLOSE')] = 1 # w/close
                sleep(20) # wait for communication to be established
                settle()
            except Exception as ex:
                if on_error is not None and not isinstance(ex, RuntimeError):
                    on_error(ex)
                self.tester.device.disconnect()
                self.tester.das.disconnect()
                sleep(1)
                self.tester.das.connect()
                sleep(1)
                das = self.tester.das
                self._elements_grill_on()
                das.main = 0
                sleep(self.power_off_time())
                self._elements_steam_switch_on()
                das.main = 1
                self._elements_grill_on()
                if device_type == 'CraftF':
                    steam_reduction()
                elif device_type == 'Elements':
                    self.steam_reduction_begin()
                sleep(20)
                try:
                    self.tester.device.connect()
                except DUTServiceError as ex:
                    if not is_dut_response_timeout(ex):
                        raise
                    recover_dut_after_reset(self, ex)
                settle()
                sleep(1)

        def ensure_elements_model(self, attempts=3):
            """Elements: the oven must have the model of the test class (set at configure, but never verified).

            Sets the model again while the oven reports another one, so the menus of the tests match the oven.
            """
            if self.tester.doc.type_str != 'Elements':
                return True
            device = self.tester.device
            wanted = self.tester.doc.model.value
            for attempt in range(attempts):
                current = device.manualGetModel()
                if current == wanted:
                    return True
                print(f"[WARNING] the oven reports model M{current:02d}, the test model is "
                      f"{self.tester.doc.model.name} (M{wanted:02d}) -> set_model ({attempt + 1}/{attempts})")
                send_command(device.device_address, device.TOKEN, "set_model", model=wanted, device_host=device.device_ip)
                sleep(3)
            current = device.manualGetModel()
            if current != wanted:
                print(f"[WARNING] the oven still reports model M{current:02d} instead of M{wanted:02d}")
            return current == wanted

        def device_off_begin(self):
            # the oven takes over the model with the following power cycle, it is verified again after it
            self.ensure_elements_model()
            self._power_cycle_off('en', self.steam_reduction_begin, apply_settings=True)

        def elements_begin(self):
            # Elements-only settings, run once per run (see elements_begin_once)
            img = self.grab_image(set_exposure=-5)
            color = self.detect_display_color(self.crop_image(img, ["display", "all"]))
            print(f"[INFO] Display color: {color}")
            return color

        @staticmethod
        def detect_display_color(img, min_value=60, min_saturation=60):
            """Detect if display shows yellow (ON) or gray/off (not yellow)"""
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
            lit = v > min_value
            
            if not lit.any():
                return "gray"  # Too dark
            
            colored = lit & (s > min_saturation)
            if not colored.any():
                return "gray"  # Lit but unsaturated
            hue = int(np.median(h[colored]))
            print(f"Median hue: {hue}")
            # Yellow range: 20-40 (adjust as needed for your display)
            if 15 <= hue <= 40:
                return "yellow"
            else:
                return "gray"

        def _set_language(self, lang):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang or 'en'))

        def _start_up_screen_visible(self):
            """True when the display shows the 'LET'S GET STARTED' screen (the OCR may read the apostrophe differently)."""
            img = self.tester.device.display[0].grab(-9)
            text = self.image_to_text_begin(img[60:124, 290:520])
            return 'GETSTARTED' in re.sub(r'[^A-Z]', '', str(text).upper())

        def _start_up_screen_steps(self):
            ## start up screen
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].push(3)
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push(5)
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            self.tester.device.button[1].push(3)
            # bug ?
            sleep(1)
            self.tester.das.main = 0
            sleep(self.power_off_time())
            self._elements_steam_switch_on()
            self.tester.das.main = 1
            if self.tester.doc.type_str == 'CraftF':
                self.steam_reduction_begin()
            sleep(15)

        def _ui_settings_setup(self):
            # the settings of the UI that the tests expect (the same as after a model swap)
            self.set_brightness_low()
            self.set_clock_visibility_begin()
            self.reminder_off()

        def finish_start_up_screen(self, attempts=3):
            """Call after every reset (das.main = 1): while the start up screen is shown, go through it.

            The screen comes back after every reset when an earlier run did not finish it, so all tests would fail.
            The UI settings that were not set because of it are set afterwards, as after a model swap.
            """
            if self.tester.doc.type_str not in ('CraftF', 'CraftG'):
                return False
            done = False
            for attempt in range(attempts):
                try:
                    visible = self._start_up_screen_visible()
                except Exception as ex:
                    print(f"[WARNING] start up screen check failed: {ex}")
                    return done
                if not visible:
                    break
                print(f"[INFO] start up screen is shown after the reset -> setup ({attempt + 1}/{attempts})")
                self._start_up_screen_steps()
                done = True
            else:
                print("[WARNING] start up screen is still shown after the setup")
                return done
            if done:
                self._ui_settings_setup()
                self._ui_settings_done = True  # apply_model_settings_if_changed must not repeat it
            return done

        def start_up_screen_begin(self):
            lang_index =self.tester.doc.languages.index('en')
            self.tester.device.setLanguages(lang_index)    
            sleep(3)
            if self._start_up_screen_visible():
                self._start_up_screen_steps()
            else:
                self.tester.device.button[1].push(3)
        
        def set_brightness_low(self):
            # go to settings and set ui brightness to 10% and set screen time
            # enter settings
            sleep(2)
            self.tester.device.button[2].push()
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(4)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotateFast(-80)
            self.tester.device.button[3].push()
            self.tester.device.button[1].push(2)
        
        def set_clock_visibility_begin(self):
            # set clock visability to always
            # enter settings
            self.tester.device.button[2].push()
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(3)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(3)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(6)
            self.tester.device.encoder[0].push()
            sleep(5)
            self.tester.device.button[1].push(2)
        
        def image_to_text_begin(self,image_arr,lang ='EN'):
            reader = _get_tesseract_reader()
            text_proc = reader.get_text(image_arr,lang)
            return text_proc
        
        def reminder_off(self) -> None:
            # go to settings
            sleep(2)
            self.tester.device.button[2].push()
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            
            # turn off reminders
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(2)
            self.tester.device.encoder[0].push()
            # reminder
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            # almost finished reminder off
            self.tester.device.encoder[0].push(2)
            self.tester.device.button[1].push(2)
            
        def set_clock_visibility(self):
            # set clock visibility to always
            # enter settings
            self.tester.device.button[2].push()
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()

            self.tester.device.encoder[0].rotate(3)
            self.tester.device.encoder[0].push()

            self.tester.device.encoder[0].rotate(3)
            self.tester.device.encoder[0].push()

            self.tester.device.encoder[0].rotate(6)
            self.tester.device.encoder[0].push()

            sleep(5)
            self.tester.device.button[1].push(2)
        
        def normalize_mode(self,name: str) -> str:
            # Najprej preveri posebne primere   
            

            special_cases = (
                    SPECIAL_CASES_ELEMENTS
                    if self.tester.doc.type_str == "Elements"
                    else SPECIAL_CASES
                )

            if name in special_cases:
                return special_cases[name]

            # Add _ before uppercase letter (if followed by lowercase)
            name = re.sub(r'(?<!^)(?=[A-Z][a-z])', '_', name)
            name = name.replace('(', '_').replace(')', '').replace('%', '')
            name = re.sub(r'[+ ]+', '_', name)
            name = re.sub(r'__+', '_', name)

            return name.upper()
        
        def info_merging_image(self,lang,repeat_index,image_area = ['display','all']):
            image_array = []
            for repeat in range(repeat_index):
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                img = self.tester.device.display[0].grab(-5)
                img_crop = self.crop_image(img, image_area)
                image_array.append(img_crop)
                self.tester.device.encoder[0].rotateFast(6)
    
            result = stitch_image_arrays(image_array,duplicate_similarity_threshold=0.65)
            return result
        
        def check_info_text(self,node_name,lang):
            sleep(1)
            if node_name[0] == 'N':
                INGREDIENTS =  f'AUTO_PROGRAM_{node_name}_INGREDIENTS'
                DESCRIPTION =f'AUTO_PROGRAM_{node_name}_DESCRIPTION'
            else:
                INGREDIENTS =  f'SYSTEM_DESCRIPTION_{node_name}'
                DESCRIPTION =f'SYSTEM_RECOMMENDATION_{node_name}'
                
            if len(self.tester.doc.translation_table[INGREDIENTS][lang]) < INFO_NODE_LENGHT:
                img = self.grab_image(-5)
                self.grab_and_compare_image(img,['info','text0'],f'Programs {node_name} info ingredients',INGREDIENTS,lang,image_threshold=0.70)
            else:
                text_length = len(self.tester.doc.translation_table[INGREDIENTS][lang])
                repeat_index = ((text_length - INFO_NODE_LENGHT) // 80) + 3
                result = self.info_merging_image(lang,repeat_index,image_area=['info','text0'])
                self.compare_text(f'Programs {node_name} info large ingredients',result,self.tester.doc.translation_table[INGREDIENTS][lang],threshold=0.70,show_text=False,language=lang)
            
            self.tester.device.encoder[0].push(1)
            
            if len(self.tester.doc.translation_table[DESCRIPTION][lang]) < INFO_NODE_LENGHT:
                img = self.grab_image(-5)
                self.grab_and_compare_image(img,['info','text1'],f'Programs {node_name} info description',DESCRIPTION,lang,image_threshold=0.70)
            else:
                text_length = len(self.tester.doc.translation_table[DESCRIPTION][lang])
                repeat_index = ((text_length - INFO_NODE_LENGHT) // 80) + 3
                result = self.info_merging_image(lang,repeat_index,image_area=['info','text1'])
                self.compare_text(f'Programs {node_name} info large description',result,self.tester.doc.translation_table[DESCRIPTION][lang],threshold=0.70,show_text=False,language=lang)
        
        def grab_display_begin(self):
            img = self.grab_image(set_exposure=-5)
            print(self.image_to_text(self.crop_image(img, ["idle_menu", "oven"])))
            if self.image_to_text(self.crop_image(img, ["idle_menu", "oven"])) != 'OVEN':
                self.compare_text(
                f"Standby screen",
                self.crop_image(img, ["display", "all"]),
                'standby display',
                language='en',
                )
        
        def start_up_screen(self):
            sleep(3)
            ## start up screen
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].push(3)
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push(5)
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            #
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            self.tester.device.button[1].push(3)
            sleep(1)
            
        def clean_string(self,s):
            # Ensure string type
            s = str(s)

            # 1) Normalize to NFKC to unify compatibility forms and combining marks
            s = unicodedata.normalize("NFKC", s)

            # 2) Standardize whitespace:
            #    - Convert various Unicode spaces to a simple ASCII space
            s = re.sub(r'[\u00A0\u2000-\u200B\u202F\u205F\u3000]', ' ', s)
            #    - Convert newlines and tabs to spaces
            s = re.sub(r'[\n\r\t]', ' ', s)

            # Normalize separators
            s = s.replace('█', ' ')

            # Normalize temperature formatting
            s = s.replace('°', '')
            
            # Remove punctuation that causes noise
            s = re.sub(r'[.,()]+', '', s)

            # Normalize spaces
            s = re.sub(r'\s+', ' ', s)

            # Remove leading/trailing spaces
            return s.strip()
        
        def compare_text(
            self,
            text_name,
            im_read,
            documentation_read="",
            program_name="",
            report_create=0,
            language='EN',
            threshold=0.99,
            compare_number=False,
            scale_image=1,
            node_name='test',
            show_text=True,
        ):
            SYMBOL = report_create * "-"

            # ✅ ALWAYS initialize
            self.image_correct = True
            read_failed = False
            read_detail = ""

            if show_text:
                read_doc_clear = self.clean_string(documentation_read)
                if program_name is None:
                    text_EN = ""
                else:
                    text_EN = program_name.replace('\n', ' ')
            else:
                read_doc_clear = ""
                text_EN = ""

            with self.subTest(
                msg=f"{SYMBOL} {text_name} {read_doc_clear} {text_EN} {SYMBOL}"
            ):
                def compare(image):
                    self.hibrid_easyOcr_display_text(
                        image,
                        documentation_read,
                        DEFAULT_TEXT_COMPARATOR,
                        language.upper(),
                        threshold=threshold,
                        compare_number=compare_number,
                        scale=scale_image,
                    )
                try:
                    try:
                        compare(im_read)
                    except Exception:
                        # a text too bright or too dark: other exposures first, an error only when none reads it right
                        if not read_right_with_other_exposure(self, im_read, compare):
                            raise
                except Exception as e:
                    # ✅ OCR fail → test continues, but mark as failed
                    self.image_correct = False
                    read_failed = True
                    read_detail = str(e)
                    #print(f"OCR ERROR: {e}")
                    raise   # 🔥 CRITICAL
            # outside subTest, it would swallow the exception
            self._count_ocr_read(read_failed, f"{text_name} {read_doc_clear}", read_detail, im_read)

            return self.image_state()
        
        def image_to_text(self,image_arr,lang ='EN'):
            reader = _get_tesseract_reader()
            text_proc = reader.get_text(image_arr,lang)
            return text_proc

        def saveImage_and_createExcel(self,im,file,excel_file_name,image_name='image',description='',):
            from openpyxl import load_workbook, Workbook
            from openpyxl.worksheet.table import Table, TableStyleInfo
            import shutil
            import os
            global image_counter
            # --- 1) Če Excel ne obstaja, ga ustvarimo ---
            if os.path.exists(excel_file_name) and image_counter == 0:
                os.remove(excel_file_name)
            # Če Excel ne obstaja, ga ustvarimo z glavami
            if not os.path.exists(excel_file_name):
                wb = Workbook()
                ws = wb.active
                ws.title = "ImageDescriptions"
                ws["A1"] = "Image Name"
                ws["B1"] = "Image Description"
                ws["C1"] = "Read text image"
                ws["D1"] = "Matching imageToText"
                wb.save(excel_file_name)
                print("Ustvarjen nov Excel:", excel_file_name)
            # Odpri obstoječi Excel
            wb = load_workbook(excel_file_name)
            ws = wb.active

            # Poišči prvo prazno vrstico
            next_row = image_counter + 2
            # Zapiši podatke
            ws.cell(row=next_row, column=1, value=f"{image_name}_{image_counter}")
            ws.cell(row=next_row, column=2, value=f"{description}")
            
            
            # -----------------------------
            # FIX: remove all existing tables
            # -----------------------------
            for t in list(ws._tables):
                ws._tables.remove(t)

            
            # -----------------------------
            # 4) Ustvari Excel tabelo (ListObject)
            # -----------------------------
            # Območje tabele od A1 do zadnje vrstice v stolpcu B
            table_ref = f"A1:D{ws.max_row}"

            # Če tabela z istim imenom že obstaja, jo odstranimo, da preprečimo podvajanje
            existing_names = {t.displayName for t in ws._tables}
            display_name = "ImageTable"
            i = 1
            while display_name in existing_names:
                i += 1
                display_name = f"ImageTable_{i}"

            table = Table(displayName=display_name, ref=table_ref)

            # Dodelimo stil tabele
            style = TableStyleInfo(
                name="TableStyleMedium9",   # lahko zamenjaš z npr. TableStyleLight9, Medium2, Dark1 ...
                showFirstColumn=False,
                showLastColumn=False,
                showRowStripes=True,
                showColumnStripes=False
            )
            table.tableStyleInfo = style

            # Dodamo tabelo na list
            ws.add_table(table)

            # -----------------------------
            # 5) Samodejno širjenje stolpcev (auto-fit približek)
            # -----------------------------
            # Opomba: Excelov pravi auto-fit izvede odjemalec; openpyxl samo približa širino glede na dolžino besedila.
            for column in ws.columns:
                max_length = 0
                first_cell = column[0]
                column_letter = first_cell.column_letter  # npr. 'A', 'B', ...

                for cell in column:
                    # upoštevamo tudi glave tabele
                    value = cell.value
                    if value is None:
                        continue
                    # izračun maximuma dolžine
                    length = len(str(value))
                    if length > max_length:
                        max_length = length

                # rahla rezerva za berljivost (2–3 znaki); lahko povečaš, če imaš širšo pisavo
                ws.column_dimensions[column_letter].width = max_length + 2
            # Shrani
            wb.save(excel_file_name)
            wb.close()
            ############## save image ##############
            min_w, min_h = 100, 100  # minimalna velikost
            img = Image.fromarray(im)
            if os.path.exists(file) and image_counter == 0:
                shutil.rmtree(file)  # izbriše VSE v mapi
            os.makedirs(file, exist_ok=True)
            # ---- resize image ----
            w, h = img.width, img.height

            if w >= min_w and h >= min_h:
                # slika je dovolj velika → NE spreminjamo
                final_img = img
            else:
                # ustvari črno ozadje minimalne velikosti ali večje od originala
                new_w = max(w, min_w)
                new_h = max(h, min_h)

                background = Image.new("RGB", (new_w, new_h), (0, 0, 0))

                # centriramo originalno sliko
                x = (new_w - w) // 2
                y = (new_h - h) // 2

                background.paste(img, (x, y))
                final_img = background
            final_img.save(f'{file}/{image_name}_{image_counter}.jpg')
            image_counter += 1
        
        def saveImage(self,im,file ='image_test',text_name='test_001'):
            if text_name =="":
                rand_int = randint(1,100)
                text_name = f"image_{rand_int}"
            if not os.path.exists(file):
                os.makedirs(file)
            img = Image.fromarray(im)
            print("file",file,text_name)
            img.save(f'{file}/{text_name}.jpg')
        
        def saveImage_BBT(self,im,text_name):
            img = Image.fromarray(im)
            img.save(f'images_BBT/{text_name}.jpg')   
        
        def image_calibration(self,im,text_name='calibration'):
            
            img = Image.fromarray(im)
            img.save(f'image_calibration/{text_name}.jpg')   
        
        def compare_list_icon(
            self,
            text_name,
            icon_read,
            documentation_read,
            program_name=None,
            report_create=0,
        ):
            SYMBOL = report_create * "-"
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {program_name}{SYMBOL}"
            ):  # check text
                self.assertListEqual(
                    icon_read,
                    documentation_read,
                )
                
        def compare_string(
            self,
            text_name,
            icon_read,
            documentation_read,
            program_name=None,
            report_create=0,
        ):
            SYMBOL = report_create * "-"
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {program_name}{SYMBOL}"
            ):  # check text
                self.assertEqual(
                    icon_read,
                    documentation_read,
                )

        def true_icon(
            self, text_name, icon_read, documentation_read="", report_create=0
        ):
            SYMBOL = report_create * "-"

            with self.subTest(
                msg=f"{SYMBOL}{text_name} {documentation_read} {SYMBOL}"
            ):  # check text
                self.assertTrue(
                    icon_read,
                )

        def false_icon(
            self, text_name, icon_read, documentation_read="", report_create=0
        ):
            SYMBOL = report_create * "-"

            with self.subTest(
                msg=f"{SYMBOL}{text_name} {documentation_read} {SYMBOL}"
            ):  # check text
                self.assertFalse(
                    icon_read,
                )

        def compare_system_heater(
            self,
            text_name,
            digital_in,
            documentation_state,
            heater_state=None,
            report_create=0,
            image_html="",
        ):
            SYMBOL = report_create * "-"
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {heater_state}{SYMBOL}"
            ):  # check text
                self.assertEqual(
                    digital_in,
                    documentation_state,
                    image_html or None,
                )
            return digital_in == documentation_state
        
        def text_name(self, text_name, report_create=0):
            SYMBOL = report_create * "-"

            with self.subTest(msg=f"{SYMBOL}{text_name} {SYMBOL}"):  # check text
                self.assertTrue(
                    "ON",
                )

        def get_text(self,im,lang='EN')-> str:
            
            return Engine().get_text(im,lang)
        
        def set_temp_PT1000(self, temp: int):
            chipSelect = 1
            file_path = file_by_tag_and_extension(
            DIGITAL_BOX_PATH, "PT1000_new_box", "txt"
            )
            PT1000_file = open(file_path)
            dict_temp = {}
            for line in PT1000_file:
                key,value  = line.split()
                dict_temp[float(key)] = value
            tableMaxMin = [int(min(dict_temp.items(), key=operator.itemgetter(0))[1]),int(max(dict_temp.items(), key=operator.itemgetter(0))[1])]
            if tableMaxMin[0] > tableMaxMin[1]:
                tableMaxSlider = tableMaxMin[0]
            else:
                tableMaxSlider =tableMaxMin[1]
            res = int((dict_temp.get(temp)or dict_temp[min(dict_temp.keys(), key=lambda key: abs(key - temp))]))
            #print('res',res)
            
            if tableMaxSlider <= 255:
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
            ############################################################   
            elif (tableMaxSlider > 255 and tableMaxSlider <= 255*2):
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
                    self.tester.das.set_digital_pot([chipSelect,1],0)
                elif res > 255 and res <= 255*2:
                    self.tester.das.set_digital_pot([chipSelect,0],255)
                    self.tester.das.set_digital_pot([chipSelect,1],res-255)
            #################################################################
            elif (tableMaxSlider > 255*2 and tableMaxSlider <= 255*3):
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
                    self.tester.das.set_digital_pot([chipSelect,1,2],0)
                elif res > 255 and res <= 255*2:
                    self.tester.das.set_digital_pot([chipSelect,0],255)
                    self.tester.das.set_digital_pot([chipSelect,1],res-255)
                    self.tester.das.set_digital_pot([chipSelect,2],0)
                elif res > 255*2 and res <= 255*3:
                    self.tester.das.set_digital_pot([chipSelect,0,1],255)
                    self.tester.das.set_digital_pot([chipSelect,2],res-255*2)
            
            elif tableMaxSlider > 255*3:
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
                    self.tester.das.set_digital_pot([chipSelect,1,2,3],0)
                elif res > 255 and res <= 255*2:
                    self.tester.das.set_digital_pot([chipSelect,0],255)
                    self.tester.das.set_digital_pot([chipSelect,1],res-255)
                    self.tester.das.set_digital_pot([chipSelect,2],0)
                elif res > 255*2 and res <= 255*3:
                    self.tester.das.set_digital_pot([chipSelect,0,1],255)
                    self.tester.das.set_digital_pot([chipSelect,2],res-255*2)
                    self.tester.das.set_digital_pot([chipSelect,3],0)
                elif res > 255*3:
                    self.tester.das.set_digital_pot([chipSelect,0,1,2],255)
                    self.tester.das.set_digital_pot([chipSelect,3],res-255*3)
        
        def set_temp_meat_probe(self, temp: int):
            chipSelect = 2
            file_path = file_by_tag_and_extension(
            DIGITAL_BOX_PATH, "Meat_probe_table", "txt"
            )
            PT1000_file = open(file_path)
            dict_temp = {}
            for line in PT1000_file:
                key,value  = line.split()
                dict_temp[float(key)] = value
            tableMaxMin = [int(min(dict_temp.items(), key=operator.itemgetter(0))[1]),int(max(dict_temp.items(), key=operator.itemgetter(0))[1])]
            if tableMaxMin[0] > tableMaxMin[1]:
                tableMaxSlider = tableMaxMin[0]
            else:
                tableMaxSlider =tableMaxMin[1]
            res = int((dict_temp.get(temp)or dict_temp[min(dict_temp.keys(), key=lambda key: abs(key - temp))]))
            #print('res',res)
            
            if tableMaxSlider <= 255:
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
            ############################################################   
            elif (tableMaxSlider > 255 and tableMaxSlider <= 255*2):
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
                    self.tester.das.set_digital_pot([chipSelect,1],0)
                elif res > 255 and res <= 255*2:
                    self.tester.das.set_digital_pot([chipSelect,0],255)
                    self.tester.das.set_digital_pot([chipSelect,1],res-255)
            #################################################################
            elif (tableMaxSlider > 255*2 and tableMaxSlider <= 255*3):
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
                    self.tester.das.set_digital_pot([chipSelect,1,2],0)
                elif res > 255 and res <= 255*2:
                    self.tester.das.set_digital_pot([chipSelect,0],255)
                    self.tester.das.set_digital_pot([chipSelect,1],res-255)
                    self.tester.das.set_digital_pot([chipSelect,2],0)
                elif res > 255*2 and res <= 255*3:
                    self.tester.das.set_digital_pot([chipSelect,0,1],255)
                    self.tester.das.set_digital_pot([chipSelect,2],res-255*2)
            
            elif tableMaxSlider > 255*3:
                if res <= 255:
                    self.tester.das.set_digital_pot([chipSelect,0],res)
                    self.tester.das.set_digital_pot([chipSelect,1,2,3],0)
                elif res > 255 and res <= 255*2:
                    self.tester.das.set_digital_pot([chipSelect,0],255)
                    self.tester.das.set_digital_pot([chipSelect,1],res-255)
                    self.tester.das.set_digital_pot([chipSelect,2],0)
                elif res > 255*2 and res <= 255*3:
                    self.tester.das.set_digital_pot([chipSelect,0,1],255)
                    self.tester.das.set_digital_pot([chipSelect,2],res-255*2)
                    self.tester.das.set_digital_pot([chipSelect,3],0)
                elif res > 255*3:
                    self.tester.das.set_digital_pot([chipSelect,0,1,2],255)
                    self.tester.das.set_digital_pot([chipSelect,3],res-255*3)
                    
        def set_temp_steam(self, temp: int):
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "Steam_table", "txt"
            )
            Meat_probe_file = open(file_path)
            dict_temp = {}
            for line in Meat_probe_file:
                value, key = line.split()
                dict_temp[float(key)] = value
            res = (
                dict_temp.get(temp)
                or dict_temp[min(dict_temp.keys(), key=lambda key: abs(key - temp))]
            )
            #self.tester.das.digital_pot[1:6] = int(res)
            self.tester.das.digital_pot[[2,1]] =  int(res)
            
        def open_door(self):
            self.tester.das.digital_out[self.switch('DOOR')] = 1
            sleep(4)
            self.tester.das.digital_out[self.switch('DOOR')] = 0
            sleep(3)

        def close_door(self):
            self.tester.das.digital_out[self.switch('DOOR')] = 0
            sleep(4)
            self.tester.das.digital_out[self.switch('DOOR')] = 1
            sleep(3)

        def pyro_lock(self,model='UNKNOWN'):
            if 'PY' in self.tester.doc.model.name:
                if self.tester.doc.type_str =='CraftG':
                    self.tester.das.digital_out[self.switch('DOOR')] = 1
                    sleep(2)
                    self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 1
                    sleep(2)
                    self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 0
                    sleep(2)
                else:
                    self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 0
                    sleep(2)
            else:
                self.tester.das.digital_out[self.switch('DOOR')] = 1
                
        def standby_mode(self,lang= None,steam_reduct=False):
            #self.grab_display_begin()
            self.tester.das.main = 1
            self.set_language_manual('en')
            img = self.grab_image(set_exposure=-5)
            #print('Check if error',self.image_to_text(self.crop_image(img, ["display", "error"])))
            error_text = self.image_to_text(self.crop_image(img, ["display", "error"])).strip().upper()
            if error_text.startswith('ERROR'):  # also 'ERROR 01', 'ERROR 23'
                self.compare_text(
                f"Standby screen",
                self.crop_image(img, ["display", "all"]),
                'Error',
                language='en',
                compare_number=True,
                )
                try:
                    reset_das_and_dut_services(self)
                except Exception as ex:
                    print(f"[ERROR] restart of das_service and dut_service failed: {ex}")
                self.device_off()
                steam_reduct = True
            self.set_language_manual(lang)
            self.tester.das.set_pwm1 = (0, 50)
            self.set_temp_PT1000(15)
            self.tester.das.set_digital_pot([2,1],200)
            self.tester.das.digital_out[self.switch('DOOR')] = 1
            if steam_reduct:
                self.steam_reduction()
            if self.tester.doc.type_str =='Elements':
                self.tester.device.button[0].push(1)     
            else:    
                #self.set_clock_visibility()
                self.tester.device.button[1].push(3)
                self.tester.device.encoder[0].push()
                self.tester.device.button[1].push(3)
                
                self.tester.device.encoder[0].rotate(-15)
                self.tester.device.encoder[0].push(1)
                self.tester.device.button[3].push(1)
                self.tester.device.button[0].push()
                sleep(1)
                self.set_language_manual('en')
                if not self.confirm_standby_clock():
                    raise RuntimeError("standby_mode() failed: button 0 did not actually leave the menu state and return the display to standby/clock.")
                sleep(2)
                    
        def compare_string_ocr(self,text, search_text):
            """
            Check if search_text exists in text.
            """
            return search_text.upper() in text.upper()

        def confirm_button0_from_standby(self, target_menu=None, max_attempts=3):
            """
            Verify that button 0 really exits standby and reaches the idle menu.
            If DEFROST is seen, immediately return the display to the standby/clock state.
            If DEFROST is not visible, retry up to 2 more times before failing.
            """
            for _ in range(max_attempts):
                self.tester.device.button[0].push()
                sleep(1)
                for ex in range(1, 8):
                    img = self.grab_image(set_exposure=-ex)
                    text = ocr_to_string(img)
                    if self.compare_string_ocr(text, 'DEFROST'):
                        self.tester.device.button[0].push()
                        sleep(1)
                        return True
            return False

        def confirm_standby_clock(self, max_attempts=3):
            """
            Verify that the UI is actually back in standby/clock state.
            Some firmware builds ignore the first button 0 press, so we retry until the
            defrost/menu label disappears and the display stays in the clock state.
            """
            for _ in range(max_attempts):
                for ex in range(1, 8):
                    img = self.grab_image(set_exposure=-ex)
                    text = ocr_to_string(img)
                    if self.compare_string_ocr(text, 'DEFROST'):
                        self.tester.device.button[0].push()
                        sleep(1)
                        img_after = self.grab_image(set_exposure=-3)
                        text_after = ocr_to_string(img_after)
                        if not self.compare_string_ocr(text_after, 'DEFROST'):
                            return True
                        break
                self.tester.device.button[0].push()
                sleep(1)

                img_confirm = self.grab_image(set_exposure=-3)
                text_confirm = ocr_to_string(img_confirm)
                if not self.compare_string_ocr(text_confirm, 'DEFROST'):
                    return True
            return False
                    
        def set_language_manual(self,lang,manual_change=False):
            if manual_change:
                # works only for CraftF and CraftG
                self.tester.device.button[0].push()
                self.find_menu('SETTINGS_LANGUAGE-TIME_TITLE') # language menu
                set_lang =MANUAL_LANG.index(lang)
                self.tester.device.encoder[0].push(2)
                self.tester.device.encoder[0].rotate(set_lang)
                self.tester.device.encoder[0].push()
                self.tester.device.button[1].push(2)
                self.tester.device.button[0].push()
            else:
                if lang is None:
                    lang_index =self.tester.doc.languages.index('en')
                else:
                    lang_index =self.tester.doc.languages.index(lang)
                self.tester.device.setLanguages(lang_index)  
   
        def steam_reduction(self):
            device_type = self.tester.doc.type_str
            if device_type in ["CraftF", "Elements"]:
                self._steam_reduction_pulse()
                if device_type == "Elements":
                    self._check_steam_reduction_error()

                return

        def _check_steam_reduction_error(self):
            sleep(5)

            img = self.grab_image(set_exposure=-5)

            if self.image_to_text(self.crop_image(img, ["display", "error"])) == "ERROR":
                self.compare_text(
                    "Standby screen",
                    self.crop_image(img, ["display", "all"]),
                    "Error",
                    language="en",
                    compare_number=True,
                )

                self.device_off()
                self.tester.device.button[0].push(1)


        def steam_open_door(self):
            #self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
            self.tester.das.digital_out[self.switch('TANK')] = 1 
            self.tester.das.digital_out[self.switch('W_OPEN')] = 0 
            self.tester.das.digital_out[self.switch('W_CLOSE')] = 1 
            self.set_language_manual('en')
            img = self.grab_image(set_exposure=-3)

            if self.image_to_text(self.crop_image(img, ["display", "open_door_tank"])) == "OPEN":
                self.tester.device.touch[93].push()  # open/close
                for a in range(10):
                    print(
                        a,
                        self.tester.das.digital_in[16],
                        self.tester.das.digital_in[17]
                    )

                    if self.tester.das.digital_in[17] is True:
                        self.tester.das.digital_out[self.switch('W_OPEN')] = 1 
                        sleep(2)
                        self.tester.das.digital_out[self.switch('W_CLOSE')] = 0 
                        sleep(2)

                        self.tester.device.touch[93].push()  # open/close

                    if self.tester.das.digital_in[16] is True:
                        self.tester.das.digital_out[self.switch('W_OPEN')] = 0 
                        sleep(2)
                        self.tester.das.digital_out[self.switch('W_CLOSE')] = 1 
                        break
                    sleep(1)
            else:
                #print("Door tank#",self.image_to_text(self.crop_image(img, ["display", "open_door_tank"])),'#')
                self.tester.device.touch[92].push()  # open/close
                self.tester.device.button[1].push()
        
        def device_off(self,lang='en'):
            # turn off device
            # device stay in standby mode
            self.tester.das.main = 1
            if self.tester.doc.type_str in ['Elements']:
                self.tester.device.touch[20].push() # push stop
                sleep(2)
                self.tester.device.touch[90].push() # push stop program
                self.tester.device.button[0].push()
            else:
                self.tester.device.button[1].push(3)
                self.tester.device.button[0].push()
            self.set_language_manual('en')

            def report_error(ex):
                im = self.grab_image(-1)
                self.compare_text(f'Error detected Exception {ex}',im,'error')

            self._power_cycle_off(lang, self.steam_reduction, on_error=report_error, check_steam_error=True)
        
        def grab_and_compare_image(self,img,image_area: list,report_name:str,translation_node:str,lang:str='en',image_threshold=0.99):
            image_state = self.compare_text(
                report_name,
                self.crop_image(img, image_area),
                self.get_translation_string(translation_node,lang),
                self.get_translation_string(translation_node,'en'),
                language=lang,
                threshold=image_threshold,
                node_name=translation_node
            )
            return image_state
        
        def grab_display_and_compare(self,node,node_name,lang,img,node_text ='Auto recipes node',image_area = ['display','all'],compare_number=False,image_threshold=0.99):
            if node_name == None:
                node_name = 'TITLE'
            try:
                if node[0] == 'N':
                    get_string = self.get_string_auto_programs(node,lang,node_name)
                    get_string_en = self.get_string_auto_programs(node,'en',node_name)
                else:
                    get_string = self.get_translation_string(node,lang)
                    get_string_en = self.get_translation_string(node,'en') 
            except Exception:
                get_string = node
                get_string_en = node
            
            if image_area[1] == 'title':
                get_string = get_string.upper()
                get_string_en = get_string_en.upper()
                
            self.compare_text(
            f"{node_text} {node}",
            self.crop_image(img, image_area),
            str(get_string),
            str(get_string_en),
            language = lang,
            compare_number = compare_number,
            threshold=image_threshold,
            node_name=node,
            )
        
        def time_area(self,dish_node):
            count_none =self.tester.doc.dish_parameters(f"N{int(dish_node[1:]):03}")[7:10].count(None)
            if count_none == 0:
                time_set_area = ["pre_running_menu", "time2"]
            elif  count_none == 1:
                time_set_area = ["pre_running_menu", "time3"]
            elif count_none == 2:
                time_set_area = ["pre_running_menu", "time1"]
            else:
                time_set_area = ["pre_running_menu", "time0"]
            
            return time_set_area
        
        def intensity_area(self,dish_node):
            count_none =self.tester.doc.dish_parameters(f"N{int(dish_node[1:]):03}")[7:10].count(None)
            if count_none == 0:
                intensity_set_area = ["pre_running_menu", "intensity"]
            else:
                intensity_set_area = ["pre_running_menu", "intensity1"]
                
            return intensity_set_area
        """
        def crop_image(self,im,view_image:list,xdif1: int = 0,xdif2: int = 0, ydif1: int = 0,ydif2: int = 0):  
            # im --> image array
            # view_image --> check view file
            ROI = self.tester.doc.views.view[view_image[0]][view_image[1]]
            x1 =ROI.x[0]
            x2 =ROI.width
            y1 =ROI.y[0]
            y2 =ROI.height
            return im[abs(y1 + ydif1):abs(y2 - ydif2), abs(x1 + xdif1):abs(x2 - xdif2)]
        """
        def crop_image(
            self,
            im,
            view_image: list,
            xdif1: int = 0,
            xdif2: int = 0,
            ydif1: int = 0,
            ydif2: int = 0,
        ):
            if im is None:
                raise ValueError("Image is None")

            if not isinstance(view_image, (list, tuple)) or len(view_image) < 2:
                raise ValueError(f"Invalid view_image: {view_image}")

            try:
                roi = self.tester.doc.views.view[view_image[0]][view_image[1]]

                # Same calculation as old function
                x1 = abs(int(roi.x[0]) + int(xdif1))
                x2 = abs(int(roi.width) - int(xdif2))

                y1 = abs(int(roi.y[0]) + int(ydif1))
                y2 = abs(int(roi.height) - int(ydif2))
                h, w = im.shape[:2]

                if x1 >= x2 or y1 >= y2:
                    raise ValueError(
                        f"Invalid crop area: ({x1}, {y1}) -> ({x2}, {y2}), image size={w}x{h}"
                    )

                return im[y1:y2, x1:x2]

            except Exception as ex:
                raise RuntimeError(
                    f"crop_image failed for view_image={view_image}: {ex}"
                ) from ex
        
        def get_area_image(self, view_image: list, xdif: int = 100, ydif: int = 100):
            if len(view_image) < 2:
                raise ValueError("view_image must have at least 2 indices")
            
            ROI = self.tester.doc.views.view[view_image[0]][view_image[1]]
            
            try:
                x1, y1 = ROI.x[0], ROI.y[0]
            except (IndexError, AttributeError, TypeError):
                raise ValueError("ROI.x and ROI.y must be sequences with at least one element")
            
            return x1 + xdif, y1 + ydif
          
        def transform_image(self,img ,points,width_disp,hight_disp):
            imgMaster = img.copy()
            width, height = img.shape[1], img.shape[0]
            #trueWidth  = np.sqrt( np.abs(points[0][0] - points[1][0]) ** 2 + np.abs(points[0][1] - points[1][1]) ** 2).astype(int)
            #trueHeight = np.sqrt( np.abs(points[0][0] - points[3][0]) ** 2 + np.abs(points[0][1] - points[3][1]) ** 2).astype(int)

            srcPoints = np.float32(points)
            dstPoints = np.float32([[0, 0], [width, 0], [width, height], [0, height]])

            matrix = cv2.getPerspectiveTransform(srcPoints, dstPoints)

            keystoneImg = cv2.warpPerspective(imgMaster, matrix, (width, height))
            #keystoneImg = cv2.warpPerspective(imgMaster, matrix, (trueWidth, trueHeight))
            adjImg = cv2.resize(keystoneImg, (width_disp, hight_disp))
        
            return adjImg
        
        def retry_display_connection(self, max_retries=3, delay=1):
            """Helper method to safely reconnect display with retry logic"""
            if CAMERA_ENABLE == 1:
                return True  # Skip for local camera
            
            for attempt in range(max_retries):
                try:
                    print(f"[Display Reconnect {attempt + 1}/{max_retries}] Attempting...")
                    self.tester.device.display[0].disconnect()
                    sleep(delay)
                    self.tester.device.display[0].connect()
                    print("[Display Reconnect] Success!")
                    return True
                except Exception as ex:
                    print(f"[Display Reconnect {attempt + 1}/{max_retries}] Error: {ex}")
                    sleep(delay)
            
            print(f"[Display Reconnect] Failed after {max_retries} attempts")
            return False

        def camera_connect(self):
            self.camera = cv2.VideoCapture(self.cameraIndex,cv2.CAP_DSHOW)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
            self.camera.set(cv2.CAP_PROP_AUTOFOCUS,0)
            self.camera.set(cv2.CAP_PROP_BUFFERSIZE,1)
            #self.camera.set(cv2.CAP_PROP_EXPOSURE, -1.5)
            return self.camera
        
        def grab_image(self, set_exposure=-1, max_retries=5):
            """Grab image with robust retry logic and error handling"""
            im = None
            
            if CAMERA_ENABLE == 1:
                # Local USB camera
                for attempt in range(max_retries):
                    try:
                        if self.DEFAULT_EXPOSURE != set_exposure:
                            self.camera.set(cv2.CAP_PROP_EXPOSURE, set_exposure)
                            self.DEFAULT_EXPOSURE = set_exposure
                        
                        for _ in range(3):
                            response, im = self.camera.read()
                            if response and im is not None:
                                break
                        
                        if response and im is not None:
                            if type.name == 'CraftG':
                                display_config = [[587, 386], [1319, 379], [1322, 663], [584, 669]]
                                im = self.transform_image(im, display_config, 320, 124)
                            return im
                        else:
                            print(f"[Attempt {attempt + 1}/{max_retries}] Camera read failed, reconnecting...")
                            self.camera.release()
                            sleep(0.5)
                            self.camera = self.camera_connect()
                    except Exception as ex:
                        print(f"[Attempt {attempt + 1}/{max_retries}] Camera error: {ex}")
                        try:
                            self.camera.release()
                        except:
                            pass
                        sleep(0.5)
                        self.camera = self.camera_connect()
            else:
                # Network display (tester.device.display[0])
                for attempt in range(max_retries):
                    try:
                        im = self.tester.device.display[0].grab(set_exposure)
                        if im is not None:
                            return im
                        
                        print(f"[Attempt {attempt + 1}/{max_retries}] Display grab returned None, reconnecting...")
                        sleep(1)
                        self.tester.device.display[0].disconnect()
                        sleep(0.5)
                        self.tester.device.display[0].connect()
                        sleep(0.5)
                    except Exception as ex:
                        print(f"[Attempt {attempt + 1}/{max_retries}] Display error: {ex.__class__.__name__}: {ex}")
                        try:
                            self.tester.device.display[0].disconnect()
                        except:
                            pass
                        sleep(1)
                        try:
                            self.tester.device.display[0].connect()
                        except Exception as conn_ex:
                            print(f"[Attempt {attempt + 1}/{max_retries}] Display reconnect failed: {conn_ex}")
                        sleep(0.5)
            
            if im is None:
                raise RuntimeError(
                    f"Display image capture failed after {max_retries} attempts; "
                    "see preceding camera errors for details"
                )
            return im

        def get_string_auto_programs(self,node, lang,node_name='TITLE'):
            return self.tester.doc.translation_table[f'AUTO_PROGRAM_{node}_{node_name}'][lang]
        
        def get_translation_string(self,string_name:str ,lang:str):
            return self.tester.doc.translation_table[f'{string_name}'][lang]
        
        def get_intensity_text(self,text:str,node_name,lang='en')->str:    
            intensity_map = {
                "LIGHT BROWN": "LOW",
                "BROWN": "MEDIUM",
                "CRISPY": "HIGH"
            }          
            text_intensity = text.upper().replace(' ','-')
            intensity_text_translation = None
            intensity_text_0 = f'AUTO_PROGRAM_INTENSITY_{text_intensity}'
            intensity_text_1 = f'AUTO_PROGRAM_INTENSITY-VEGETABLES_{text_intensity}'
            intensity_text_2 = f'AUTO_PROGRAM_INTENSITY-EGGS_{text_intensity}'
            intensity_text_3 = f'AUTO_PROGRAM_INTENSITY-DONENESS_{text_intensity}'
            intensity_text_4 = f'AUTO_PROGRAM_INTENSITY-BROWNING_LEVEL2'
            intensity_text= [intensity_text_0,intensity_text_1,intensity_text_2,intensity_text_3,intensity_text_4]
            for intensity in intensity_text[0:4]:
                if self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[DishesColsDuration.COL_STEP].upper() in intensity:
                    intensity_text_translation=intensity
                    break
            else:
                for index in range(5):
                    try:
                        if intensity_map.get(text.upper()) == self.tester.doc.translation_table[f'AUTO_PROGRAM_INTENSITY-BROWNING_LEVEL{index}']['en']:
                            intensity_text_translation=f'AUTO_PROGRAM_INTENSITY-BROWNING_LEVEL{index}'
                    except KeyError:
                        continue
            return intensity_text_translation
        
        def check_prerunning_menu(self,node_name:str,lang:str='en',counter_prerunning = 0)->None:
            self.tester.device.encoder[0].push(1)
            if self.tester.doc.dish_parameters_probe(node_name):
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].push(1)
            
            # check default time and intensity
            img = self.grab_image(-5)
            try:
                default_time = self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[-3][1][0]
                default_time= ':'.join(part.zfill(2) for part in default_time.split(':'))
                intensity = True
                if len(set(self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[DishesColsDuration.COL_LEVEL])) == 1:
                    intensity = False
            except IndexError:
                default_time = self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[-3][0][0]
                default_time= ':'.join(part.zfill(2) for part in default_time.split(':'))
                intensity = False
            self.compare_text(f'Auto programs title {node_name}',self.crop_image(img,["pre_running_menu", "title"]),self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE'][lang].upper(),
                            self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'].upper(),language=lang)
            self.grab_display_and_compare(default_time,None,'en',img,f'Auto programs time default area={self.time_area(node_name)}',self.time_area(node_name),compare_number=True)
            try:
                self.grab_display_and_compare(self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[5],None,'en',img,'Auto programs level',["pre_running_menu", "level_number"],compare_number=True)
                self.tester.device.encoder[0].push()
                # check info
                self.check_info_text(node_name,lang)
                self.tester.device.button[3].push()
                sleep(2)
                if intensity:
                    img = self.grab_image(-3)
                    intensity_node = self.get_intensity_text(self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[DishesColsDuration.COL_LEVEL][1],node_name)
                    self.compare_text(f'Auto programs intensity default {node_name}',self.crop_image(img,self.intensity_area(node_name)),self.tester.doc.translation_table[intensity_node][lang],
                        self.tester.doc.translation_table[intensity_node]['en'],language=lang)    
                    # check all level intensity
                    self.tester.device.encoder[0].rotate(-3)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-3)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-1)
                    for index in range(0,len(self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[-3])):
                        if index != 0:
                            self.tester.device.encoder[0].rotate(1)
                            self.tester.device.encoder[0].push(1)
                            self.tester.device.encoder[0].rotate(1)
                            self.tester.device.encoder[0].push(1)
                            self.tester.device.encoder[0].rotate(-1)
                        img = self.grab_image(-3)
                        intensity_node = self.get_intensity_text(self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[DishesColsDuration.COL_LEVEL][index],node_name)
                        self.compare_text(f'Auto programs intensity level {index} {node_name}',self.crop_image(img,self.intensity_area(node_name)),self.tester.doc.translation_table[intensity_node][lang],
                            self.tester.doc.translation_table[intensity_node]['en'],language=lang)
                        time_doc = self.tester.doc.dish_parameters(f"N{int(node_name[1:]):03}")[-3][index][0]
                        time_doc_convert = ':'.join(part.zfill(2) for part in time_doc.split(':'))
                        self.grab_display_and_compare(time_doc_convert,None,'en',img,f'Auto programs time area={self.time_area(node_name)}',self.time_area(node_name),compare_number=True)
            except Exception as Ex:
                print(f'error-->{node_name}',Ex)
                pass
            self.tester.device.button[3].push()
            sleep(2)
            self.tester.device.encoder[0].rotate(counter_prerunning)
            #self.tester.device.encoder[0].rotate(-1)
            #self.tester.device.encoder[0].push(3)
        
        def find_node(self,node)-> bool:
            match = re.search(r'/N(\d+)', node)
            if match:
                return True
            else:
                return False
        
        def auto_recipes_running(self,auto_recipes_node):
            for index ,node in enumerate(auto_recipes_node):
                node_name = node.split('/')[-1]
                #if index == 25:
                #    break
                if index == 0:
                    counter_1 = 0
                indices = len(node.split('/'))
                if indices == 1:
                    counter_1 += 1
                    counter_node = 0
                    counter_2 = 0
                    counter_3 = 0
                elif indices == 2:
                    counter_3 = 0
                    if self.find_node(node):
                        #print(f'rotate_encoder_{counter_1}')
                        #print(f'push2_encoder and rotate_{counter_node}')
                        self.tester.device.encoder[0].rotate(counter_1)
                        self.tester.device.encoder[0].push()
                        sleep(1)
                        self.tester.device.encoder[0].rotate(counter_node)
                        self.check_running_heaters(node_name)
                        counter_node += 1
                    else: 
                        counter_2 += 1
                        counter_node = 0
                elif indices == 3:
                    if self.find_node(node):
                        #print(f'rotate_encoder_{counter_1}')
                        #print(f'push3_encoder_enco_rotate_{counter_2-1}_enco_push and rotate_{counter_node}')
                        self.tester.device.encoder[0].rotate(counter_1)
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(counter_2-1)
                        self.tester.device.encoder[0].push()
                        sleep(1)
                        self.tester.device.encoder[0].rotate(counter_node)
                        self.check_running_heaters(node_name)
                        counter_node += 1
                    else:
                        counter_3 += 1
                        counter_node = 0
                elif indices == 4:
                    if self.find_node(node):
                        #print(f'rotate_encoder_{counter_1}')
                        #print(f'push4_encoder_enco_rotate_{counter_2-1}_enco_push_enco_rotate_{counter_3-1}_enco_push and rotate_{counter_node}')
                        self.tester.device.encoder[0].rotate(counter_1)
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(counter_2-1)
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(counter_3-1)
                        self.tester.device.encoder[0].push()
                        sleep(1)
                        self.tester.device.encoder[0].rotate(counter_node)
                        self.check_running_heaters(node_name)
                        counter_node += 1
            
        def check_running_heaters(self,node_name):
            node = node_name[0] + node_name[1:].zfill(3) # convert node N9 to N009 3 decimal
            try:
                default_time = self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-3][1][0]
                default_temp = self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-1][1][0]
            except IndexError:
                default_time =self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-3][0][0]
                default_temp = self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-1][0][0]
            if isinstance(default_temp, str):
                default_temp = default_temp.replace("L", "").strip()
            sleep(1)
            self.tester.das.set_pwm1 = (100, 50)
            
            system_heaters = self.digital_box_heaters()
            self.tester.device.encoder[0].push(1)
            if self.tester.doc.dish_parameters_probe(node):
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].push(1)
            sleep(1)
            self.tester.device.encoder[0].rotate(-1)
            ### start the program
            self.tester.device.encoder[0].push(3)
            self.tester.das.digital_out[self.switch('TANK')] = 1
            sleep(3)
            self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
            sleep(3)
            self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
            sleep(3)
            string_node = self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en']
            self.text_name(f'Check running program {string_node} node {node_name}',report_create=30)
            img = self.grab_image(-6)
            if self.tester.doc.dish_parameters(node)[-2][0] in  ['CSL','CSM','CSH','ULH']:
                self.grab_display_and_compare(default_temp,None,'en',img,f'Auto programs running temp combo/steam {node}',['running_menu','temp_set_combo'],compare_number=True)
                sleep(30) # delay H_fan on
            elif self.tester.doc.dish_parameters(node)[-2][0] == 'MW':
                self.grab_display_and_compare(default_temp,None,'en',img,f'Auto programs running microwave {node_name}',['running_menu','mw_set'],compare_number=True)
            elif self.tester.doc.dish_parameters(node)[-2][0] == 'UI':
                self.grab_display_and_compare(default_temp,None,'en',img,f'Auto programs running temp grill {node_name}',['running_menu','temp_set_grill'],compare_number=True)
            else:
                self.grab_display_and_compare(default_temp,None,'en',img,f'Auto programs running temp {node_name}',['running_menu','temp_set'],compare_number=True)
            #self.grab_display_and_compare(default_time,None,'en',img,f'Auto programs running time false{node_name}',['running_menu','time'],compare_number=False)
            self.check_all_heaters(self.tester.doc.dish_parameters(node)[-2][0], system_heaters,node)  # check preheat heaters
            if self.tester.doc.dish_parameters(node)[-2][0] !='MW':
                if self.tester.doc.dish_parameters(node)[-4][0] == 'P':
                    img = self.grab_image(-4)
                    self.compare_text(f'Auto programs title running preheating  {node_name}',self.crop_image(img,["pre_running_menu", "title"]),
                            self.tester.doc.translation_table['SYSTEM_TITLE_PREHEATING']['en'],language='en')
                    self.raise_temperature_to_setpoint(self.setpoint_temp(node))
                    sleep(80)
                    self.open_door()
                    self.set_temp_PT1000(self.setpoint_temp(node)-80)
                    self.close_door()
                    if self.tester.doc.type_str =='CraftG':
                        sleep(15)
                    else:
                        sleep(5)
                    self.check_all_heaters(self.tester.doc.dish_parameters(node)[-2][0], system_heaters,node)  # check preheat heaters
                    #img = self.grab_image(-3)
                    #self.compare_text(f'Auto programs title running  {node_name}',self.crop_image(img,["pre_running_menu", "title"]),
                        #self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'].upper(),language='en')  
                self.raise_temperature_to_setpoint(self.setpoint_temp(node))
                sleep(70)
                self.check_all_heaters('OFF', system_heaters,node)  # check preheat heaters
            else:
                img = self.grab_image(-4)
                self.compare_text(f'Auto programs title running {node_name}',self.crop_image(img,["pre_running_menu", "title"]),
                        self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'].upper(),language='en')  
            self.tester.device.button[1].push()
            self.tester.device.encoder[0].push()
            self.tester.device.button[1].push(3)
            #self.tester.das.digital_out[self.switch('TANK')] = 0
            self.set_temp_PT1000(5)
            self.steam_reduction()
            self.steam_empty_tank()
            self.tester.das.set_digital_pot([2,1],200)
            self.tester.das.set_pwm1 = (0, 50)
            img = self.grab_image(set_exposure=-3)
            if self.image_to_text(self.crop_image(img, ["idle_menu", "programs"])) != self.tester.doc.translation_table['HOME_AUTOPROGRAMS']['en']:
                self.device_off()
                self.standby_mode()
                self.find_menu('HOME_AUTOPROGRAMS') 
            self.tester.device.encoder[0].push() # go to auto programs
        
        def grab_image_auto_recipes(self,structure:str,node_name:str,bake_method:str,lang:str,prerunning_menu: bool,check_main_menu: bool,running_menu:bool = False)->bool:
            
            if check_main_menu:
                if structure =='main':
                    self.counter_prerunning = 0
                    img = self.grab_image(set_exposure=-8)
                    self.grab_and_compare_image(img,['auto_menu',f'main{self.counter_1}'],f'Auto programs 1 {node_name}',f'AUTO_PROGRAM_{node_name}_TITLE',lang)
                elif structure =='child':
                    self.counter_prerunning = 0
                    img = self.grab_image(-4)
                    self.grab_and_compare_image(img,['auto_menu','child'],f'Auto programs 2 {node_name}',f'AUTO_PROGRAM_{node_name}_TITLE',lang)
                elif structure =='child/child':
                    self.counter_prerunning = 0
                    img = self.grab_image(-4)
                    self.grab_and_compare_image(img,['auto_menu','child_child'],f'Auto programs 3 {node_name}',f'AUTO_PROGRAM_{node_name}_TITLE',lang)
                elif structure == 'child node':
                    img = self.grab_image(set_exposure=-6)
                    image_state=self.grab_and_compare_image(img,['auto_menu','node'],f'Auto programs node {node_name}',f'AUTO_PROGRAM_{node_name}_TITLE',lang)
                    #img = self.grab_image(-1)
                    #self.grab_and_compare_image(img,['auto_menu','node_method'],f'Auto programs method node {node_name}, method {bake_method}',f'AUTO_PROGRAM_PREP_METHOD_{bake_method}',lang,image_threshold=0.7)
                    if prerunning_menu:
                        program_name = self.get_translation_string(f'AUTO_PROGRAM_{node_name}_TITLE','en') 
                        self.text_name(f'Check prerunning parameters program {program_name} node {node_name}',report_create=30)
                        self.check_prerunning_menu(node_name,lang, self.counter_prerunning)
                        self.counter_prerunning += 1
                    return image_state 
            else:
                if structure == 'child node':
                    if prerunning_menu:
                        sleep(2)
                        img = self.grab_image(-4)
                        image_state=self.grab_and_compare_image(img,['auto_menu','node'],f'Auto programs 3 {node_name}',f'AUTO_PROGRAM_{node_name}_TITLE',lang)
                        self.check_prerunning_menu(node_name,lang, self.counter_prerunning)
                        self.counter_prerunning += 1
                        return image_state
                else:
                    self.counter_prerunning = 0
        
        def check_auto_programs(self,auto_recipes_node: dict,auto_recipes_method: dict,lang:str,prerunning_menu: bool=False,check_main_menu:bool=True)->None:
            self.counter_prerunning = 0
            self.counter_1 = 0
            flag_3 = 0
            flag_4 = 0
            counter_2 = 0
            counter_3 = 0
            counter_4 = 0
            missing_string = []
            for index, (node, bake_method) in enumerate(zip(auto_recipes_node,auto_recipes_method)):
                try:
                    #if index == 20:
                    #    break 
                    indices = len(node.split('/'))
                    node_name = node.split('/')[-1]
                    if indices == 1: # check main screen 
                        counter_2 = 0
                        if flag_3 == 1:
                            self.counter_1 += 1
                            self.tester.device.button[3].push(2)
                            self.tester.device.encoder[0].rotate(1)
                            flag_3 = 0
                        if flag_4 == 1:
                            self.counter_1 += 1
                            # bug back problems wen fix push 3 is correct
                            self.tester.device.button[3].push(3)
                            #self.tester.device.button[3].push(2)
                            self.tester.device.encoder[0].rotate(1)
                            flag_4 = 0
                        self.grab_image_auto_recipes('main',node_name,bake_method,lang,prerunning_menu,check_main_menu)
                        #print(f'image grab 1 {node} image area main{counter_1}',self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'])
                        self.tester.device.encoder[0].push()
                        sleep(1)
                    
                    elif indices == 2:# check child screen 
                        counter_3 = 0
                        counter_4 = 0
                        if flag_3 == 1:
                            flag_3 = 0
                            self.tester.device.button[3].push()
                            ################################# go to the recipes bug
                            if flag_4 == 0:
                                self.tester.device.encoder[0].rotate(counter_2)
                            #################################
                        if flag_4 == 1:
                            flag_4 = 0
                            self.tester.device.button[3].push(1)
                            self.tester.device.button[3].push(1)
                            self.tester.device.encoder[0].rotate(counter_2)
                        if  node_name[0] != 'N':
                            self.grab_image_auto_recipes('child',node_name,bake_method,lang,prerunning_menu,check_main_menu)
                            #print(f'image grab 2 {node} area child',self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'])
                            self.tester.device.encoder[0].push(1)
                            sleep(1)
                        else:
                            self.grab_image_auto_recipes('child node',node_name,bake_method,lang,prerunning_menu,check_main_menu)
                            #print(f'image grab 2 {node} area child_child',self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'])
                            self.tester.device.encoder[0].rotate(1)
                        #sleep(1)
                        counter_2 += 1
                    
                    elif indices == 3: # check child/child screen 
                        flag_3 = 1
                        ################################# go to the recipes bug
                        if flag_4 == 1:
                            counter_4 += 1
                            self.tester.device.button[3].push()
                            #self.tester.device.encoder[0].rotate(counter_2-1)
                            #self.tester.device.encoder[0].push()
                            #sleep(1)
                            self.tester.device.encoder[0].rotate(counter_3) 
                        #####################################################
                        if node_name[0] == 'N':
                            self.grab_image_auto_recipes('child node',node_name,bake_method,lang,prerunning_menu,check_main_menu)
                            self.tester.device.encoder[0].rotate(1)
                            #print(f'image grab 3 {node} area child_child',self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'])
                        else:
                            self.grab_image_auto_recipes('child/child',node_name,bake_method,lang,prerunning_menu,check_main_menu)
                            self.tester.device.encoder[0].push(1)
                            sleep(1)
                            #print(f'image grab 3 {node} area child',self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'])
                        counter_3 += 1

                    elif indices == 4: # check child/child/child screen 
                        flag_3 = 0
                        flag_4 = 1
                        self.grab_image_auto_recipes('child node',node_name,bake_method,lang,prerunning_menu,check_main_menu)
                        #print(f'image grab 4 {node} area child_child',self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_TITLE']['en'])
                        self.tester.device.encoder[0].rotate(1)
                except KeyError:
                    missing_string.append(node_name)
                    self.tester.device.encoder[0].rotate(1)
                    print('missing string--->',node_name)
            self.tester.device.button[1].push(2)

        def check_all_heaters(self, program_doc, system_heaters, text=""):
            wait_for_heaters(self, system_heaters, program_doc)
            self.check_heaters_ON(system_heaters, program_doc, text)
            self.check_heaters_OFF(system_heaters, program_doc, text)

        def check_heaters_ON(self, system_heaters, main_auto,text=''):
            heaterNameOn =str(system_heaters[main_auto]["NameON"])
            heaterON = str(system_heaters[main_auto]["heatersON"])
            heaterON = heaterON.replace(".", ",")
            heaterON = list(heaterON.split(","))
            if heaterON != [""]:
                heaterON = list(map(int, heaterON))
                heaterON_doc = [True for i in range(len(heaterON))]
                heaterON_read = self.tester.das.digital_in[heaterON]
                if len(heaterON) == 1:
                    heaterON_read = [heaterON_read]
                # the picture of the display goes into the failed heaters check, so the report has one error
                image_html = "" if heaterON_read == heaterON_doc else display_html(self, -3)
                self.compare_system_heater(
                    f"test_heaters_ON {main_auto} {text}",
                    heaterON_read,
                    heaterON_doc,
                    heaterNameOn,
                    image_html=image_html,
                )

        def check_heaters_OFF(self, system_heaters, main_auto,text=''):
            heaterNameOff = str(system_heaters[main_auto]["NameOFF"])
            heaterOFF = str(system_heaters[main_auto]["heatersOFF"])
            heaterOFF = heaterOFF.replace(".", ",")
            heaterOFF = list(heaterOFF.split(","))
            if heaterOFF != [""]:
                heaterOFF = list(map(int, heaterOFF))
                heaterOFF_doc = [False for i in range(len(heaterOFF))]
                heaterOFF_read = self.tester.das.digital_in[heaterOFF]
                if len(heaterOFF) > 1:
                    self.compare_system_heater(
                    f"test_heaters_OFF {main_auto} {text}",
                    heaterOFF_read,
                    heaterOFF_doc,
                    heaterNameOff,
                )
                else:
                    self.compare_system_heater(
                        f"test_heaters_OFF {main_auto} {text}",
                        [heaterOFF_read],
                        heaterOFF_doc,
                        heaterNameOff,
                    )

        def meat_probe_activate(self):
            self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
            #self.tester.das.digital_out[self.switch('MEAT_PROBE')] = 0 # meat probe
            sleep(2)
            self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
            sleep(3)
            self.tester.das.digital_out[self.switch('MEAT_PROBE')] = 1 # meat probe 
            sleep(3)
            self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
        
        def meat_probe_deactivate(self):
            self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
            #self.tester.das.digital_out[self.switch('MEAT_PROBE')] = 0 # meat probe
            sleep(2)
            self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
            sleep(3)
            #self.tester.das.digital_out[self.switch('MEAT_PROBE')] = 0 # meat probe
            sleep(3)
            self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
        
        def set_temperature(self,set_value:str,node='empty'):
            im = self.grab_image(set_exposure=-3)
            temp_read = self.get_text(self.crop_image(im,['manual_menu','temp_begin']),'EN')
            try:
                if int(temp_read) > int(set_value):
                    self.tester.device.encoder[0].rotate(1) 
                    self.rotate_left(int(abs((int(temp_read)-int(set_value)) / 5)))
                else:
                    self.tester.device.encoder[0].rotate(1)
                    self.rotate_right(int(abs((int(temp_read)-int(set_value)) / 5)))
            except ValueError:
                print('!!! Not read temp correctly !!!',node)

        def set_up_demo_mode(self):
            self.tester.das.main = 0
            sleep(self.power_off_time())
            self._elements_steam_switch_on()
            self.tester.das.main = 1
            self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
            sleep(10)
            self.finish_start_up_screen()
            #t0 = time()
            #t1 = time()
            #print("time: ", t1-t0)
            self.tester.device.button[0].push()
            self.tester.device.button[1].push()
            self.tester.device.button[5].push()
            self.tester.device.button[9].push()  
            self.tester.device.button[0].push()
            self.pyro_lock()
        
        def find_menu_elements(self,target_menu: str,
            xml_file: str = 'Elements_menu_tree.xml',
            model_code: str = None,   # e.g., "M03"
            go_to_menu = True, # if false return list menu_tree children
        ) -> None:
            """
            Navigate to a target menu based on an XML menu tree and perform actions along the path.
            
            Parameters
            ----------
            target_menu : str
                Name of the <node name="..."> to reach within the selected <tree>.
            xml_file : str
                File path to the XML menu file (containing one or more <tree> blocks).
            model_code : str | None
                The value of <tree model="..."> used to select the correct model-specific tree.
                If None and XML contains multiple <tree>, function will raise to avoid ambiguity.
            brand : str | None
                Optional filter for <tree brand="...">. Set to None to ignore brand filtering.

            Execution
            ---------
            Uses the following device operations (as in your current environment):
            - tester.device.touch[i].push()
            - tester.device.button[i].push()
            - tester.device.touch[i].slide(scroll_rotate=..., scroll_direction=..., slide_speed=..., repeat=1)

            Notes
            -----
            - The function selects the correct <tree> by model (and optionally brand) first,
            then finds <node name="root"> within that tree, recursively collects <event> nodes
            on the path to `target_menu`, and executes them in order.
            - Supports groups: "touchPress", "button", "touchSlide".
            """
            logging.getLogger().setLevel(logging.WARNING)
            # --- 1) Parse the XML document once ---
            logging.info(f"Parsing XML file: {xml_file}")
            parser = etree.XMLParser(remove_blank_text=True)
            doc = etree.parse(xml_file, parser)
            root = doc.getroot()

            # --- 2) Select the correct <tree> based on model (and optionally brand) ---
            trees = root.findall(".//tree")
            if not trees:
                raise ValueError("XML does not contain any <tree> elements.")

            chosen_tree = None
            
            if model_code is not None:
                # Filter only by model
                candidates = [t for t in trees if t.get("model") == model_code]

                if not candidates:
                    available = [(t.get("model"), t.get("brand")) for t in trees]
                    raise ValueError(
                        f"No <tree> found for model={model_code!r}. "
                        f"Available models: {available}"
                    )
                chosen_tree = candidates[0]

            else:
                # If model_code is not provided, accept only if there is a single <tree>
                if len(trees) == 1:
                    chosen_tree = trees[0]
                    model_code = chosen_tree.get("model")
                    logging.warning(
                        f"Model code not provided; using the only <tree> in the XML (model={model_code})."
                    )
                else:
                    available = [(t.get("model"), t.get("brand")) for t in trees]
                    raise ValueError(
                        f"Multiple <tree> elements found in XML, but model_code was not provided. "
                        f"Available: {available}"
                    )

            model = chosen_tree.get("model")
            brand_val = chosen_tree.get("brand")
            logging.info(f"Selected <tree>: model={model}, brand={brand_val}")

            # --- 3) Find <node name="root"> within the chosen tree ---
            root_node = chosen_tree.find("./node[@name='root']")
            if root_node is None:
                raise ValueError("Selected <tree> does not contain <node name='root'>.")

            # --- 4) Recursively collect all <event> elements along the path to target_menu ---
            def recurse(node, path_events):
                """
                Depth-first search that accumulates event attributes along the path.
                Returns a list of event attribute dicts if target is found; otherwise None.
                """
                current_events = path_events + [dict(e.attrib) for e in node.findall("./event")]
                if node.get("name") == target_menu:
                    return current_events
                for child in node.findall("./node"):
                    result = recurse(child, current_events)
                    if result:
                        return result
                return None

            logging.info(f"Searching path to target menu: '{target_menu}'")
            events_path = recurse(root_node, [])
            if not events_path:
                raise ValueError(f"Menu '{target_menu}' not found in model {model}.")

            logging.info(f"Path to '{target_menu}' found. Executing {len(events_path)} event(s).")
            if go_to_menu:
                # --- 5) Execute events (touchPress, button, touchSlide) in order ---
                for idx_ev, ev in enumerate(events_path, start=1):
                    group = ev.get("group")
                    raw_delay = ev.get("delay", "0")

                    try:
                        delay = float(raw_delay)
                    except Exception:
                        logging.warning(f"[{idx_ev}] Invalid delay value: {raw_delay!r}. Using 0.0s.")
                        delay = 0.0

                    if group == "touchPress":
                        # prefer 'args', fallback to 'instance'
                        arg = ev.get("args") if ev.get("args") is not None else ev.get("instance")

                        if arg is None:
                            logging.warning(f"[{idx_ev}] touchPress without 'args'/'instance' – skipping.")
                        else:
                            # Try int conversion; if not possible, keep as string (if your API supports it)
                            try:
                                key = int(arg)
                            except Exception:
                                logging.warning(f"[{idx_ev}] touchPress 'args' is not an integer: {arg!r}. Attempting with string key.")
                                key = arg

                            logging.info(f"[{idx_ev}] TouchPress: {key} → delay {delay}s")
                            try:
                                # If key is int, index numerically; if string, use string index
                                self.tester.device.touch[int(key)].push() if isinstance(key, int) else self.tester.device.touch[key].push()
                            except Exception as ex:
                                # If your environment instead exposes a single method like tester.device.touchPress(key),
                                # replace the lines above accordingly.
                                logging.error(f"[{idx_ev}] TouchPress failed for key={key!r}: {ex}")
                                raise
                            sleep(delay)

                    elif group == "button":
                        arg = ev.get("args")
                        if arg is None:
                            logging.warning(f"[{idx_ev}] button without 'args' – skipping.")
                        else:
                            try:
                                key = int(arg)
                            except Exception:
                                raise ValueError(f"[{idx_ev}] button 'args' must be an integer, got: {arg!r}")

                            logging.info(f"[{idx_ev}] Button Press: {key} → delay {delay}s")
                            self.tester.device.button[key].push()
                            sleep(delay)

                    elif group == "touchSlide":
                        # Extract parameters: args, scroll_direction, scroll_rotate, speed, repeat
                        arg = ev.get("args")
                        try:
                            key = int(arg) if arg is not None else None
                        except Exception:
                            raise ValueError(f"[{idx_ev}] touchSlide 'args' must be an integer, got: {arg!r}")

                        try:
                            scroll_rotate = bool(int(ev.get("scroll_rotate", "0")))
                        except Exception:
                            logging.warning(f"[{idx_ev}] Invalid scroll_rotate value: {ev.get('scroll_rotate')!r}. Using False.")
                            scroll_rotate = False

                        try:
                            scroll_direction = bool(int(ev.get("scroll_direction", "0")))
                        except Exception:
                            logging.warning(f"[{idx_ev}] Invalid scroll_direction value: {ev.get('scroll_direction')!r}. Using False.")
                            scroll_direction = False

                        speed = ev.get("speed", "normal")
                        try:
                            repeat = int(ev.get("repeat", "1"))
                        except Exception:
                            logging.warning(f"[{idx_ev}] Invalid repeat value: {ev.get('repeat')!r}. Using 1.")
                            repeat = 1

                        logging.info(
                            f"[{idx_ev}] TouchSlide: idx={key}, dir={scroll_direction}, rot={scroll_rotate}, "
                            f"speed={speed}, repeat={repeat} → delay {delay}s"
                        )

                        for _ in range(max(repeat, 1)):
                            self.tester.device.touch[key].slide(
                                scroll_rotate=scroll_rotate,
                                scroll_direction=scroll_direction,
                                slide_speed=speed,
                                repeat=1  # we loop repeat times here explicitly
                            )
                            sleep(delay)

                    else:
                        logging.warning(f"[{idx_ev}] Unsupported event group: {group!r} – skipping.")
            else: 
                # Find the node
                extras_node = chosen_tree.find(f".//node[@name='{target_menu}']")

                # Get all child node names
                if extras_node is not None:
                    names = [child.attrib.get("name") for child in extras_node.findall("node")]
                    import string
                    remove_digits = str.maketrans('', '', string.digits)# remove digits in string name
                    cleaned = [s.translate(remove_digits) for s in names] 
                    return cleaned
                else:
                    print("EXTRAS node not found")
                    return None

        def elements_model_code(self):
            """Model code ('M03') of the menu tree: the model of the test class, which is the oven the run is meant for.

            The oven can report another model (get_model of the RPi service is not reliable), that is only logged once per class.
            """
            class_model = getattr(self.tester.doc.model, "value", None)
            if class_model is None:
                return f'M{self.tester.device.manualGetModel():02d}'
            klass = self.__class__
            if not klass.__dict__.get("_model_code_checked"):
                klass._model_code_checked = True
                device_model = self.tester.device.manualGetModel()
                if device_model and device_model != class_model:
                    print(f"[WARNING] the oven reports model M{device_model:02d}, the test model is "
                          f"{self.tester.doc.model.name} (M{class_model:02d}): the menu tree of the test model is used")
            return f'M{class_model:02d}'

        def find_menu(self, target_menu,xml_file: str = 'Elements_menu_tree.xml'):
            if self.tester.doc.type_str =='Elements':
                """
                Navigate to a target menu automatically using dev.touchPress().
                - target_menu: name of the menu node to reach
                - xml_file: path to XML menu file
                - dev: DeviceConnection object with touchPress([args]) method
                """
                menu_tree_path = os.path.join(DATA_ROOT, "function_description")
                file_path = file_by_tag_and_extension(
                menu_tree_path, "Elements_menu_tree", "xml")
                #print('read_model-->',self.tester.device.manualGetModel())
                self.find_menu_elements(target_menu,xml_file=file_path,model_code = self.elements_model_code())
            else:
                self.tester.walker.current = self.tester.doc.menu_tree[1]
                self.w = self.tester.walker
                if target_menu.split('_')[0] =='SETTINGS':
                    start_node = 0
                    for node in self.tester.doc.menu_tree["SETTINGS",0]:
                        try:
                            NodeName =node.name
                            #print(node.name,'##',target_menu)
                            prefix_node = '_'.join(NodeName.split('_')[1])
                            prefix_find = '_'.join(target_menu.split('_')[1])
                            if prefix_node == prefix_find:
                                start_node = 1  # or start_node = True
                        except Exception as e:
                            continue
                        if start_node == 1:
                            self.w.walk(node)
                        if node.name == target_menu:
                            break
                else:
                    start_node = 0
                    self.tester.walker.current = self.tester.doc.menu_tree[0]
                    self.w = self.tester.walker
                    #if not self.confirm_button0_from_standby(target_menu=target_menu):
                    #    raise RuntimeError(f"find_menu('{target_menu}') failed: button 0 did not activate the idle/defrost menu from standby.")
                    restore_t0 = self._verify_button0_push()
                    try:
                        for node in self.tester.doc.menu_tree["Standby",0]:
                            try:
                                NodeName =node.name
                                if NodeName == target_menu:
                                    start_node = 1  # or start_node = True
                            except Exception as e:
                                continue
                            if start_node == 1:
                                self.w.walk(node)
                                status = True   
                            if node.name == target_menu:
                                break
                    finally:
                        restore_t0()
        def _verify_button0_push(self, max_attempts=3, min_diff=3.0):
            # T0 goes over a fire-and-forget serial write, so a lost press is detected by the display not changing
            button = self.tester.device.button[0]
            original = button.push

            def frame():
                img = np.asarray(self.grab_image(set_exposure=-3))
                if img.ndim == 3:
                    img = img.mean(axis=2)
                return img.astype(np.int16)

            def push(count=1, hold=0):
                for _ in range(count):
                    before = frame()
                    for attempt in range(max_attempts):
                        original(1, hold)
                        sleep(0.5)
                        after = frame()
                        if before.shape != after.shape or np.abs(after - before).mean() >= min_diff:
                            break
                        print(f"[T0] display unchanged after press, retry {attempt + 1}/{max_attempts - 1}")

            button.push = push

            def restore():
                button.__dict__.pop("push", None)

            return restore
        def replace_on_index(self,text,index,replacement=''):
            return f'{text[:index]}{replacement}{text[index+1:]}'
        
        def find_all_indexes(self, s, ch):
            return [i for i, ltr in enumerate(s) if ltr == ch]
        
        def write_favorite_name(self, text):
            alphabet = {
                'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 
                'H': 7, 'I': 8, 'J': 9, 'K': 10, 'L': 11, 'M': 12, 
                'N': 13, 'O': 14, 'P': 15, 'R': 16, 'S': 17, 
                'T': 18, 'U': 19, 'V': 20, 'W': 21, 'X': 22, 'Y': 23, 'Z': 24,
                'a': 25, 'b': 26, 'c': 27, 'd': 28, 'e': 29, 'f': 30, 'g': 31, 
                'h': 32, 'i': 33, 'j': 34, 'k': 35, 'l': 36, 'm': 37, 
                'n': 38, 'o': 39, 'p': 40, 'r': 41, 's': 42, 
                't': 43, 'u': 44, 'v': 45, 'w': 46, 'x': 47, 'y': 48, 'z': 49,
                ' ':-1
            }

            pre = 0
            for char in text:
                step = pre - alphabet[char]
                if step == 0: # same char
                    self.tester.device.button[15].push(alphabet[char])
                elif step < 0: # go forward
                    self.tester.device.button[15].push(step * -1)
                elif step > 0: # go backward
                    self.tester.device.button[11].push(step)
                self.tester.device.button[16].push()
                pre = alphabet[char]

        def lock_display(self, state=True):
            if state:
                self.tester.device.button[4].push()
                self.tester.device.button[2].push()
                self.tester.device.button[16].push()
            else:
                self.tester.device.button[4].push()
                self.tester.device.button[16].push()

        def rotate_right(self,index=1):
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(index)
            self.tester.device.encoder[0].push()
            
        def rotate_left(self,index=1):
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(-index)
            self.tester.device.encoder[0].push()
        
        def delete_space_infornt_next_line(self, text):
            indexes = [i-1 for i, ltr in enumerate(text) if ltr == '\n'] #indekses of chars before \n
            if len(indexes) > 0:
                for i in indexes[::-1]:
                    if text[i] == ' ':
                        text = f'{text[:i]}{text[i+1:]}' #skips char on indeks
            return text

        def compare_heaters(self, main_auto, system_heaters, text=""): 
            read_relay = self.tester.das.digital_in[FIRST_RELAY:LAST_RELAY]

            # -------- Heaters TRUE
            heaterNameOn =str(system_heaters[main_auto]["NameON"])
            heaterON = str(system_heaters[main_auto]["heatersON"]).replace(".", ",").split(",")
            heaterON = list(map(int, heaterON)) # from 'string' to int list
            correct_relay = [True] * len(heaterON)
            true_relay = [True for x in heaterON if read_relay[x]]
            self.compare_list_icon(main_auto, true_relay, correct_relay, heaterNameOn +" == ON ; "+text)

            # -------- Heaters FALSE
            heaterNameOff =str(system_heaters[main_auto]["NameOFF"])
            heaterOFF = str(system_heaters[main_auto]["heatersOFF"]).replace(".", ",").split(",")
            heaterOFF = list(map(int, heaterOFF)) # from 'string' to int list
            correct_relay = [False] * len(heaterOFF)
            false_relay = [False for x in heaterOFF if not read_relay[x]]
            self.compare_list_icon(main_auto, false_relay, correct_relay, heaterNameOff +" == OFF ; "+text)

        def steam_empty_tank(self):
            if self.tester.doc.type_str =='CraftG':
                pump_out = 0
                for index in range(15):
                    if self.tester.das.digital_in[12] == True:# pump out
                        pump_out = 1
                        sleep(1)
                        break
                if pump_out == 1:
                    #print("Pump out activated")
                    for index in range(100):
                        if self.tester.das.digital_in[12] == False:
                            sleep(2)
                            self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                            sleep(3)
                            self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                            break
                        sleep(1)
            
        def digital_box_heaters(self):  # get the program temperature from excel
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
            )
            wb = xlrd.open_workbook(file_path)
            ws = wb.sheet_by_index(sheet_by_tag(wb, f"{self.tester.doc.type_str}"))
            get_parameters = tabular_sheet_to_dict(ws)
            return get_parameters
        
        def switch(self,name:str):
            return int(self.digital_box_output()[name]['Position'])
        
        def digital_box_output(self):  # get the program temperature from excel
            # switch() is called in loops, the workbook is read only once per device type
            tag = f"{self.tester.doc.type_str}_switch"
            if tag not in _DIGITAL_BOX_OUTPUT:
                file_path = file_by_tag_and_extension(
                    DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
                )
                wb = xlrd.open_workbook(file_path)
                ws = wb.sheet_by_index(sheet_by_tag(wb, tag))
                _DIGITAL_BOX_OUTPUT[tag] = tabular_sheet_to_dict(ws)
            return _DIGITAL_BOX_OUTPUT[tag]
        
        def setpoint_temp(self,node)->int:
            # grill levels (L1-L5) are not temperatures -> simulate 250, same as raise_temperature_to_setpoint
            value = self.tester.doc.dish_parameters(node)[-1][0][0]
            try:
                return int(value)
            except (TypeError, ValueError):
                return 250

        def raise_temperature_to_setpoint(self,setpoint:int):
            try:
                if isinstance(setpoint, str):
                    setpoint = 250
                if self.tester.doc.type_str =='CraftF':
                    temp_offset = 70
                elif self.tester.doc.type_str =='Elements':
                    temp_offset = 20
                else:
                    temp_offset = 70
                for temp in range(20,setpoint+temp_offset,5):
                    self.set_temp_PT1000(temp)
                    sleep(0.5)
                self.tester.das.set_digital_pot([2,1],50)
            except TypeError:
                print('error detected set PT1000 to 250!!!!')
                self.set_temp_PT1000(250)
                self.tester.das.set_digital_pot([2,1],50)
        
        def get_time_temp_default(self,node):
            try:
                default_time = self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-3][1][0]
                temp_len = len(str(self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-1][1][0]))
                default_temp = self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-1][1][0]
            except IndexError:
                default_time =self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-3][0][0]
                temp_len = len(str(self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-1][0][0]))
                default_temp = self.tester.doc.dish_parameters(f"N{int(node[1:]):03}")[-1][0][0]
            return default_time,default_temp,temp_len
        
        def set_time(self,number):
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(number)
            self.tester.device.encoder[0].push()
        ############### max, min and default time,temp,moisture ################
        def check_temp_min(self,system_program,image_area,rotate=70):
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(-rotate)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-2)
            temp_min = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['MIN']
            if  system_program == 'LargeGrill':
                    temp_min = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['MIN'].replace('L','')
            self.grab_display_and_compare(temp_min,None,'en',
                                        img,f'Temp min {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_temp_max(self,system_program,image_area,rotate=70):
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(rotate)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-2)
            MAX_TEMP = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['MAX']
            try:
                if float(MAX_TEMP) > float(self.tester.doc.model_temp_max()):
                    MAX_TEMP = self.tester.doc.model_temp_max()
            except ValueError:  # non numeric value (e.g. grill level L5)
                pass
            if  system_program == 'LargeGrill':
                    MAX_TEMP = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['MAX'].replace('L','')
            self.grab_display_and_compare(MAX_TEMP,None,'en',img,f'Temp max {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_power_min(self,system_program,image_area):
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(-10)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-1)
            self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['POWER']['MIN'],None,'en',
                                        img,f'Power min {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_power_max(self,system_program,image_area):
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(10)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-1)
            self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['POWER']['MAX'],None,'en',
                                            img,f'Power max {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_moisture_min(self,system_program,image_area):
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(-10)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-1)
            self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['MOISTURE']['MIN'],None,'en',
                                        img,f'Moisture min {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_moisture_max(self,system_program,image_area):
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(10)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-1)
            self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['MOISTURE']['MAX'],None,'en',
                                            img,f'Moisture max {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_time_min(self,system_program,image_area,convert_min=False,rotate=120):
            time = self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MIN']
            h, m, s = map(int, time.split(':'))  # Manual parsing to allow 24:00:00
            if convert_min:
                total_minutes = h * 60 + m
                short_time = f'{total_minutes:02d}:{s:02d}'
            elif self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MAXHIGH'][0:2] == '00':
                short_time = f'{m:02d}:{s:02d}'  # Use manually parsed minutes/seconds
            else:
                short_time = f'{h:02d}:{m:02d}'  # Use manually parsed hours/minutes
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(-rotate)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-3)
            self.grab_display_and_compare(short_time,None,'en',
                                        img,f'Time min {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_time_max_low(self,system_program,image_area,convert_min=False,rotate=150):
            time = self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MAXLOW']
            h, m, s = map(int, time.split(':'))  # Manual parsing to allow 24:00:00

            if convert_min:
                total_minutes = h * 60 + m
                short_time = f'{total_minutes:02d}:{s:02d}'
            elif self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MAXHIGH'][0:2] == '00':
                short_time = f'{m:02d}:{s:02d}'  # Use manually parsed minutes/seconds
            else:
                short_time = f'{h:02d}:{m:02d}'  # Use manually parsed hours/minutes
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(rotate)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-1)
            self.grab_display_and_compare(short_time,None,'en',
                                        img,f'Time max low {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)

        def check_time_max_high(self,system_program,image_area,convert_min=False,rotate=150):
            time = self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MAXHIGH']
            h, m, s = map(int, time.split(':'))  # Manual parsing to allow 24:00:00

            if convert_min:
                total_minutes = h * 60 + m
                short_time = f'{total_minutes:02d}:{s:02d}'
            elif self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MAXHIGH'][0:2] == '00':
                short_time = f'{m:02d}:{s:02d}'  # Use manually parsed minutes/seconds
            else:
                short_time = f'{h:02d}:{m:02d}'  # Use manually parsed hours/minutes
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotateFast(rotate)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(-1)
            self.grab_display_and_compare(short_time,None,'en',
                                        img,f'Time max high {system_program}',image_area,compare_number=True)
            self.tester.device.encoder[0].rotate(-1)
        
        ##################### test for in CraftG and CraftF #####################
        ###################### translation function #############################
        def auto_programs_translation(self,lang):
            self.standby_mode()
            self.set_language_manual(lang)
            self.find_menu('HOME_AUTOPROGRAMS')
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(1) # skip favorites
            # prerunning_menu=False, check_main_menu=True
            self.check_auto_programs(self.tester.doc.auto_recipes()[0],self.tester.doc.auto_recipes()[1],lang,prerunning_menu=False,check_main_menu=True)
        
        def standby_translation(self,lang):
            self.standby_mode()
            self.set_language_manual(lang)
            #self.tester.device.button[0].push()
            self.tester.walker.current = self.tester.doc.menu_tree[0]
            w = self.tester.walker
            for node in self.tester.doc.menu_tree['Standby',0].children:
                #print(node.name)
                w.walk(node)
                img = self.grab_image(set_exposure=-8)
                self.grab_display_and_compare(node.name,None,lang,img,f'Standby menu {node.name}',["idle_menu", "main"],image_threshold=0.8)
            # prerunning_menu=False, check_main_menu=True
        
        def auto_programs_defrost_translation(self,lang):
            self.standby_mode()
            self.set_language_manual(lang)
            self.find_menu('DEFROST_PROGRAMS')
            #self.tester.device.encoder[0].push()
            img = self.grab_image(set_exposure=-2)
            SYSTEM_TITLE ='SYSTEM_TITLE_DEFROST'
            DEFROST_PROGRAM = 'DEFROST_PROGRAMS'
            self.grab_display_and_compare(SYSTEM_TITLE,None,lang,img,'Defrost main node',["defrost", "title"])
            self.grab_display_and_compare(DEFROST_PROGRAM,None,lang,img,'Defrost text auto recipes node',["defrost", "text"])
            self.tester.device.encoder[0].push()
            sleep(2)
            img = self.grab_image(set_exposure=-3)
            self.grab_display_and_compare(DEFROST_PROGRAM,None,lang,img,'Defrost auto recipes title',["defrost", "title"])
            for index,node in enumerate(self.tester.doc.extra_auto_recipes()[0]['DEFROST']):
                program_name = self.get_translation_string(f'AUTO_PROGRAM_{node}_TITLE','en') 
                self.text_name(f'Check prerunning parameters program {program_name} node {node}',report_create=30)
                img = self.grab_image(set_exposure=-6)
                self.grab_display_and_compare(node,None,lang,img,'Defrost auto recipes node',["defrost", "recipes"])
                self.tester.device.encoder[0].push(1)
                sleep(1)
                img = self.grab_image(set_exposure=-4)
                self.grab_display_and_compare(node,None,lang,img,'Defrost auto recipes prerunning title',["pre_running_menu", "title"])
                self.grab_display_and_compare(self.tester.doc.dish_parameters(node)[-3][0][0],None,lang,img,'Defrost text auto recipes time',self.time_area(node),compare_number=True)
                self.grab_display_and_compare(self.tester.doc.dish_parameters(node)[5],None,lang,img,'Defrost auto recipes level',["pre_running_menu", "level_number"],compare_number=True)
                self.tester.device.encoder[0].push(1)
                img = self.grab_image(set_exposure=-3)
                self.grab_display_and_compare(node,'INGREDIENTS',lang,img,'Defrost auto recipes ingredients text',["info", "text0"])
                self.tester.device.encoder[0].push(1)
                img = self.grab_image(set_exposure=-3)
                self.grab_display_and_compare(node,'DESCRIPTION',lang,img,'Defrost auto recipes ingredients text',["info", "text1"])
                self.tester.device.button[3].push(2)
                self.tester.device.encoder[0].rotate(index+1)
            self.tester.device.button[1].push(2)
        
        def auto_programs_reheat_translation(self,lang):
            self.standby_mode()
            self.set_language_manual(lang)
            self.find_menu('WARMING_PROGRAMS_REHEAT')
            #self.tester.device.encoder[0].push()
            img = self.grab_image(set_exposure=-3)
            SYSTEM_TITLE ='SYSTEM_TITLE_WARMING'
            REHEAT_PROGRAM = 'WARMING_PROGRAMS_REHEAT'
            self.grab_display_and_compare(SYSTEM_TITLE,None,lang,img,'Warming main node',["defrost", "title"])
            self.grab_display_and_compare(REHEAT_PROGRAM,None,lang,img,'Warming text auto recipes node',["warming", "text1"])
            self.tester.device.encoder[0].push()
            sleep(2)
            img = self.grab_image(set_exposure=-3)
            self.grab_display_and_compare(REHEAT_PROGRAM,None,lang,img,'Warming auto recipes title',["warming", "title"])
            for index,node in enumerate(self.tester.doc.extra_auto_recipes()[0]['REHEAT']):
                program_name = self.get_translation_string(f'AUTO_PROGRAM_{node}_TITLE','en') 
                self.text_name(f'Check prerunning parameters program {program_name} node {node}',report_create=30)
                img = self.grab_image(set_exposure=-6)
                self.grab_display_and_compare(node,None,lang,img,'Warming auto recipes node',["warming", "recipes"])
                self.tester.device.encoder[0].push(1)
                img = self.grab_image(set_exposure=-4)
                self.grab_display_and_compare(node,None,lang,img,'Warming auto recipes prerunning title',["pre_running_menu", "title"])
                self.grab_display_and_compare(self.tester.doc.dish_parameters(node)[-3][0][0],None,lang,img,'Warming text auto recipes time',self.time_area(node),compare_number=True)
                self.grab_display_and_compare(self.tester.doc.dish_parameters(node)[5],None,lang,img,'Warming auto recipes level',["pre_running_menu", "level_number"],compare_number=True)
                self.tester.device.encoder[0].push(1)
                img = self.grab_image(set_exposure=-4)
                self.grab_display_and_compare(node,'INGREDIENTS',lang,img,'Warming auto recipes ingredients text',["info", "text0"])
                self.tester.device.encoder[0].push(1)
                img = self.grab_image(set_exposure=-4)
                self.grab_display_and_compare(node,'DESCRIPTION',lang,img,'Warming auto recipes ingredients text',["info", "text1"])
                self.tester.device.button[3].push(2)
                self.tester.device.encoder[0].rotate(index+1)
            self.tester.device.button[1].push(2)
            

        def settings_menu_translation(self,lang):
            settings_menu = "DAM_SETTINGS"
            #self.device_off()
            self.standby_mode()
            #self.tester.device.button[0].push()
            self.set_language_manual(lang)
            self.tester.walker.current = self.tester.doc.menu_tree[1]
            w = self.tester.walker
            flag_change_image_area = 0
            self.tester.device.button[0].push()
            modes_list = []
            copy = False
            for index,node in enumerate(self.tester.doc.menu_tree[settings_menu,0]):
                #if index == 40:
                #    break
                w.walk(node)
                if node.name == 'SETTINGS_MODES_TITLE':
                    flag_change_image_area = True
                if flag_change_image_area:
                    if "MODES" in node.name:
                        modes_list.append(self.tester.doc.translation_table[node.name][lang])
                    if len(modes_list) == 5:
                        flag_change_image_area = False
                        modes_string = ' '.join(modes_list[1:])
                        img = self.grab_image(set_exposure=-4)
                        self.compare_text(
                        f"Settings child text modes {modes_list[1:]}",
                        self.crop_image(img, ["settings", "modes"]),
                        modes_string,
                        language=lang,
                        )
                        continue
                if len(str(node).split('/'))== 4: # main settings
                    count = 0
                    count_child_child = 0
                    date_flag = 0
                    img = self.grab_image(set_exposure=-3)
                    self.compare_text(
                    f"Settings text string {settings_menu}",
                    self.crop_image(img, ["settings", "settings_text"]),
                    self.tester.doc.translation_table[settings_menu][lang],
                    self.tester.doc.translation_table[settings_menu]['en'],
                    language=lang,
                    )
                    self.compare_text(
                    f"Settings main text {node.name}",
                    self.crop_image(img, ["settings", "text_main"]),
                    self.tester.doc.translation_table[node.name][lang],
                    self.tester.doc.translation_table[node.name]['en'],
                    language=lang,
                    )
                elif len(str(node).split('/')) == 5:
                    if not flag_change_image_area:
                        date_flag = 0
                        if count == 0:
                            text_area = ["settings", "text_child_0"]
                        elif count == 1:
                            text_area = ["settings", "text_child_1"]
                        else:
                            text_area = ["settings", "text_child_2"]
                        count += 1
                        count_child_child = 0
                        img = self.grab_image(set_exposure=-4)
                        self.compare_text(
                        f"Settings child text {node.name}",
                        self.crop_image(img, text_area),
                        self.tester.doc.translation_table[node.name][lang],
                        self.tester.doc.translation_table[node.name]['en'],
                        language=lang,
                        )
                    ######################################################
                    if node.name  == 'SETTINGS_LANGUAGE-TIME_CURRENT-DATE_TITLE':
                        date_flag = 1
                    elif node.name == 'SETTINGS_CONNECT_CONNECTLIFE':
                        date_flag = 2
                    elif node.name == 'SETTINGS_CONNECT_CONNECT_OVEN':
                        date_flag = 3
                    elif node.name == 'SETTINGS_UPDATE-RESET_UPDATE_TITLE':
                        date_flag = 4
                    elif node.name == 'SETTINGS_UPDATE-RESET_FACTORY-RESET_TITLE':
                        date_flag = 5
                    elif node.name in ['SETTINGS_INFO_SUPPORT_USER_MANUAL','SETTINGS_INFO-SUPPORT_SUPPORT_TITLE']:
                        date_flag = 6
                    elif node.name in ['SETTINGS_COOKING_REMINDERS_TITLE','SETTINGS_SOUND_VOLUME-TONE_TITLE',
                                    'SETTINGS_SOUND_SOUND_INTERVAL']:
                        date_flag = 7
                elif len(str(node).split('/')) == 6:
                    ########################################
                    if node.name == 'ON_LOWERCASE':
                        text_area = ["settings", "on"]
                    elif node.name == 'OFF_LOWERCASE':
                        text_area = ["settings", "off"]
                    elif node.name == 'SETTINGS_INFO-SUPPORT_SUPPORT_DESC':
                        text_area = ["settings", "text_manual_app"]
                    elif date_flag == 1:
                        if count_child_child == 0:
                                text_area = ["settings", "current_date_d"]
                        elif count_child_child == 1:
                            text_area = ["settings", "current_date_m"]
                        else:
                            text_area =  ["settings", "current_date_y"]
                    elif date_flag ==2:
                        text_area = ["settings", "text_scan"]
                    elif date_flag ==3:
                        text_area = ["settings", "text_wifi"]
                    elif date_flag ==4:
                        text_area = ["settings", "text_update"]
                    elif date_flag ==5:
                        text_area = ["settings", "factory"]
                    elif date_flag ==6:
                        text_area = ["settings", "text_manual_app"]
                    elif date_flag == 7:
                        if count_child_child == 0:
                            text_area = ["settings", "text_child_0"]
                        elif count_child_child == 1:
                            text_area = ["settings", "text_child_1"]
                        else:
                            text_area =  ["settings", "text_child_2"]
                    else:
                        if count_child_child == 0:
                                text_area = ["settings", "set_forma0"]
                        elif count_child_child == 1:
                            text_area = ["settings", "set_forma1"]
                        else:
                            text_area =  ["settings", "set_forma2"]
                    
                    # sw bug
                    if node.name == 'SETTINGS_VOLUME_TONE_THEME_SOUNDS' and text_area[1] == 'text_child_0':
                        self.tester.device.encoder[0].rotate(-4)
                                    
                    img = self.grab_image(set_exposure=-3)
                    self.compare_text(
                    f"Settings child/child text {node.name} {text_area}",
                    self.crop_image(img, text_area),
                    self.tester.doc.translation_table[node.name][lang],
                    self.tester.doc.translation_table[node.name]['en'],
                    language=lang,
                    )
                    count_child_child += 1
                    count_child_child_child = 0 
                elif len(str(node).split('/')) == 7:
                    if node.name in ['ON_UPPERCASE','SETTINGS_SOUND_REMINDER_TONE_LOW']:
                        text_area = ["settings", "on"]
                    elif node.name in ['OFF_UPPERCASE','SETTINGS_SOUND_REMINDER_TONE_HIGH']:
                        text_area = ["settings", "off"]
                    else:
                        if count_child_child_child == 0:
                            text_area = ["settings", "set_forma0"]
                        elif count_child_child_child == 1:
                            text_area = ["settings", "set_forma1"]
                        else:
                            text_area =  ["settings", "set_forma2"]
                    count_child_child_child += 1
                    img = self.grab_image(set_exposure=-3)
                    self.compare_text(
                    f"Settings child/child/child text {node.name}",
                    self.crop_image(img, text_area),
                    self.tester.doc.translation_table[node.name][lang],
                    self.tester.doc.translation_table[node.name]['en'],
                    language=lang,
                    )
            self.tester.device.button[1].push(2)
        
        def oven_menu_translation(self,lang):
            self.standby_mode()
            self.set_language_manual(lang)
            self.find_menu('HOME_OVEN')
            self.tester.device.encoder[0].push()
            img = self.grab_image(set_exposure=-4)
            print(self.image_to_text(self.crop_image(img, ["oven_menu", "temp"])))
            if self.image_to_text(self.crop_image(img, ["oven_menu", "temp"])) != '180':
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].rotate(-1)
            for index,system_program in enumerate(self.tester.doc.system_programs('Oven')):
                if self.tester.doc.system_parameters()[system_program]['OVENMODELS'][self.tester.doc.model.name.replace('_','').replace('60','').replace('45','')] == 'YES':
                    self.tester.device.encoder[0].push()
                    if index > 0:
                        self.tester.device.encoder[0].rotate(1)
                    img = self.grab_image(set_exposure=-6)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR']) 
                    self.text_name(f'Check oven system {system_program}',report_create=30)
                    self.grab_and_compare_image(img,['oven_menu','system'],'Oven system',f'SYSTEM_TITLE_{system}',lang)
                    self.tester.device.encoder[0].push()
                    img = self.grab_image(set_exposure=-3)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.compare_text(f'Oven system title {system_program}',self.crop_image(img,["pre_running_menu", "title"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang].upper(),
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language=lang)
                    # go to info text
                    self.tester.device.encoder[0].rotate(-1)
                    self.tester.device.encoder[0].push()
                    self.check_info_text(system,lang)
                    self.tester.device.button[3].push()
                    if index == 0:
                        img = self.grab_image(0)
                        self.grab_and_compare_image(img,['oven_menu','start'],'Start program ',f'PROGRAM_START',lang)
                        self.tester.device.encoder[0].rotate(-4)
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(-3)
                        # check preheat
                        string_preheat = ['OFF_LOWERCASE','PLUSMENU_PREHEAT_DURATION','PLUSMENU_FAST-PREHEAT_DURATION']
                        for string in string_preheat:
                            img = self.grab_image(-8)
                            self.grab_and_compare_image(img,['oven_menu','preheat'],'Check preheat',string,lang,)
                            self.tester.device.encoder[0].rotate(1)
                        self.tester.device.encoder[0].push()
                        # set time(to get gratin plus menu)
                        self.tester.device.encoder[0].rotate(-1)
                        self.set_time(10)
                        # plus menu check
                        self.tester.device.encoder[0].rotate(2)
                        self.tester.device.encoder[0].push()
                        #string_plus_menu = ['PLUSMENU_START-END','PLUSMENU_NUMBER-TRAYS_TITLE','PLUSMENU_GRATIN','PLUSMENU_ADD-STEAM','PLUSMENU_FOOD-PROBE_ADD','PLUSMENU_ADD-STAGE','PLUSMENU_SAVE']
                        for index,string in enumerate(self.tester.doc.create_plus_menu()):
                            img = self.grab_image(-4)
                            if index >= 4:
                                index = 4
                            self.grab_and_compare_image(img,['oven_menu',f'plus_menu{index}'],'Plus menu',string,lang,image_threshold=0.8)
                            self.tester.device.encoder[0].rotate(1)
                        self.tester.device.button[3].push()
            self.tester.device.button[3].push()
            self.tester.device.button[1].push(2)

        def combi_mw_translation(self,lang):
            self.standby_mode()
            self.set_language_manual(lang)
            self.find_menu('HOME_COMBI-MICRO')
            self.tester.device.encoder[0].push()
            img = self.grab_image(set_exposure=-4)
            print(self.image_to_text(self.crop_image(img, ["oven_menu", "temp_cmw"])))
            if self.image_to_text(self.crop_image(img, ["oven_menu", "temp_cmw"])) != '160':
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            for system_program in self.tester.doc.system_programs('Combi Microwave'):
                self.text_name(f'Check combi microwave system {system_program}',report_create=30)
                img = self.grab_image(set_exposure=-8)
                system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                self.grab_and_compare_image(img,['oven_menu','system'],'Oven system',f'SYSTEM_TITLE_{system}',lang,)
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-4)
                system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                self.compare_text(f'Oven system title {system_program}',self.crop_image(img,["pre_running_menu", "title"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang].upper(),
                            self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language=lang)
                # go to info text
                self.tester.device.encoder[0].rotate(-1)
                self.tester.device.encoder[0].push()
                self.check_info_text(system,lang)
                self.tester.device.button[3].push()
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(1)  
            self.tester.device.button[3].push()
            self.tester.device.button[1].push(2)
    
        def combi_steam_translation(self,lang):
            #self.device_off()
            self.standby_mode()
            self.set_language_manual(lang)
            self.find_menu('HOME_COMBI-STEAM')
            self.tester.device.encoder[0].push()
            img = self.grab_image(set_exposure=-4)
            print(self.image_to_text(self.crop_image(img, ["oven_menu", "temp_csteam"])) )
            if self.image_to_text(self.crop_image(img, ["oven_menu", "temp_csteam"])) != '160':
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            for system_program in self.tester.doc.system_programs('Combi Steam'):
                self.text_name(f'Check combi steam system {system_program}',report_create=30)
                img = self.grab_image(set_exposure=-8)
                system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                self.grab_and_compare_image(img,['oven_menu','system'],'Oven system',f'SYSTEM_TITLE_{system}',lang,)
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-3)
                system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                self.compare_text(f'Oven system title {system_program}',self.crop_image(img,["pre_running_menu", "title"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang].upper(),
                            self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language=lang)
                # go to info text
                self.tester.device.encoder[0].rotate(-1)
                self.tester.device.encoder[0].push()
                self.check_info_text(system,lang)
                self.tester.device.button[3].push()
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(1)  
            self.tester.device.button[3].push()
            self.tester.device.button[1].push(2)

        def microwave_and_steam_translation(self,lang):
            if "MW" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual(lang)
                self.find_menu('HOME_MICROWAVE')
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-4)
                print(self.image_to_text(self.crop_image(img, ["microwave", "power"])))
                if self.image_to_text(self.crop_image(img, ["microwave", "power"])) != '600':
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].rotate(-1)
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-3)
                for system_program in self.tester.doc.system_programs('Microwave'):
                    self.text_name(f'Check microwave system {system_program}',report_create=30)
                    img = self.grab_image(set_exposure=-8)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.grab_and_compare_image(img,['oven_menu','system'],'Oven system',f'SYSTEM_TITLE_{system}',lang,)
                    self.tester.device.encoder[0].push()
                    img = self.grab_image(set_exposure=-3)
                    self.compare_text(f'Oven system title {system_program}',self.crop_image(img,["pre_running_menu", "title"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang].upper(),
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language=lang)
                    # go to info text
                    self.tester.device.encoder[0].rotate(-1)
                    self.tester.device.encoder[0].push()
                    self.check_info_text(system,lang)
                    self.tester.device.button[3].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have microwave program',report_create=20)
            # check steam
            if "SS" in self.tester.doc.model.name:
                # check steam
                self.device_off()
                self.standby_mode()
                self.find_menu('HOME_STEAM')
                self.set_language_manual(lang)
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-4)
                print(self.image_to_text(self.crop_image(img,  ['steam','temp'])))
                if self.image_to_text(self.crop_image(img,  ['steam','temp'])) != '100':
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].rotate(-1)
                #self.tester.device.encoder[0].push()
                for system_program in self.tester.doc.system_programs('Steam'):
                    self.text_name(f'Check steam system {system_program}',report_create=30)
                    img = self.grab_image(set_exposure=-2)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.compare_text(f'Oven system title {system_program}',self.crop_image(img,["pre_running_menu", "title"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang].upper(),
                                    self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language=lang)
                    self.tester.device.encoder[0].rotate(-1)
                    self.tester.device.encoder[0].push()
                    sleep(1)
                    self.check_info_text(system,lang)
                    self.tester.device.button[3].push()
                    self.tester.device.encoder[0].push(1)
                    sleep(1)
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push(1)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have steam program',report_create=20)
        ################### running function ####################################
        def defrost_auto_program_running(self):
            self.device_off()
            self.standby_mode()
            self.set_temp_PT1000(5)
            self.set_language_manual('en')
            system_heaters = self.digital_box_heaters()
            self.tester.das.set_pwm1 = (100, 50)
            self.find_menu('HOME_DEFROST')
            for index,node in enumerate(self.tester.doc.extra_auto_recipes()[0]['DEFROST']):
                self.tester.device.encoder[0].push(2)
                sleep(1)
                self.tester.device.encoder[0].rotate(index)
                self.tester.device.encoder[0].push(1)
                self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                sleep(1)
                self.tester.device.encoder[0].rotate(-1)
                sleep(1)
                ### start the program
                self.tester.device.encoder[0].push(3)
                sleep(3)
                self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
                sleep(3)
                self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
                sleep(3)
                program_name = self.get_translation_string(f'AUTO_PROGRAM_{node}_TITLE','en') 
                self.text_name(f'Check running program {program_name} node {node}',report_create=30)
                img = self.grab_image(-6)
                if self.tester.doc.dish_parameters(node)[-2][0] in  ['CSL','CSM','CSH','ULH']:
                    self.grab_display_and_compare(self.get_time_temp_default(node)[1],None,'en',img,f'Auto programs running temp {node} combo',['running_menu','temp_set_combo'],compare_number=True)
                else:
                    if self.tester.doc.dish_parameters(node)[-2][0] == 'MW':
                        area_temp =['running_menu','mw_set']
                    elif self.get_time_temp_default(node)[2] == 3:
                        area_temp =['running_menu','temp_set']
                    else:
                        area_temp =['running_menu','temp_set_min']
                    self.grab_display_and_compare(self.get_time_temp_default(node)[1],None,'en',img,f'Auto programs running temp {node} {area_temp}',area_temp,compare_number=True)
                
                self.check_all_heaters(self.tester.doc.dish_parameters(node)[-2][0], system_heaters,node)  # check preheat heaters
                if self.tester.doc.dish_parameters(node)[-2][0] !='MW':
                    if self.tester.doc.dish_parameters(node)[-4][0] == 'P':
                        img = self.grab_image(-4)
                        self.compare_text(f'Auto programs title preheating  {node}',self.crop_image(img,["pre_running_menu", "title"]),
                                self.tester.doc.translation_table['SYSTEM_TITLE_PREHEATING']['en'],language='en')
                        self.raise_temperature_to_setpoint(self.setpoint_temp(node))
                        sleep(70)
                        self.open_door()
                        sleep(5)
                        self.set_temp_PT1000(self.setpoint_temp(node)-80)
                        self.close_door()
                        if self.tester.doc.type_str =='CraftG':
                            sleep(5)
                        else:
                            sleep(5)
                        self.check_all_heaters(self.tester.doc.dish_parameters(node)[-2][0], system_heaters,node)  # check preheat heaters
                    img = self.grab_image(-6)
                    if self.tester.doc.dish_parameters(node)[-4][0] == 'P':
                        self.compare_text(f'Auto programs title running preheat {node}',self.crop_image(img,["pre_running_menu", "title"]),
                                self.tester.doc.translation_table['SYSTEM_TITLE_PREHEATING']['en'],language='en')
                    else:
                        self.compare_text(f'Auto programs title running {node}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'AUTO_PROGRAM_{node}_TITLE']['en'].upper(),language='en')
                    self.raise_temperature_to_setpoint(self.setpoint_temp(node))
                    sleep(80)
                    self.check_all_heaters('OFF', system_heaters,node)  # check preheat heaters
                self.tester.device.button[1].push()
                self.tester.device.encoder[0].push()
                self.tester.device.button[1].push()
                #self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                self.set_temp_PT1000(5)
                self.steam_empty_tank()
                self.steam_reduction()  
            self.tester.device.button[1].push(2) 
            self.tester.das.set_pwm1 = (0, 50)

        def reheat_auto_program_running(self):
            self.device_off()
            self.standby_mode()
            self.set_language_manual('en')
            system_heaters = self.digital_box_heaters()
            self.tester.das.set_pwm1 = (100, 50)
            self.find_menu('HOME_WARMING')
            self.set_temp_PT1000(5)
            for index,node in enumerate(self.tester.doc.extra_auto_recipes()[0]['REHEAT']):
                self.text_name(f'Reheat programs check heaters {node}',report_create=40)
                self.tester.device.encoder[0].push(2)
                sleep(1)
                self.tester.device.encoder[0].rotate(index)
                self.tester.device.encoder[0].push(1)
                self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                sleep(1)
                self.tester.device.encoder[0].rotate(-1)
                sleep(1)
                ### start the program
                self.tester.device.encoder[0].push(3)
                self.tester.das.digital_out[self.switch('TANK')] = 1
                sleep(3)
                self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
                sleep(3)
                self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
                sleep(3)
                program_name = self.get_translation_string(f'AUTO_PROGRAM_{node}_TITLE','en') 
                self.text_name(f'Check running program {program_name} node {node}',report_create=30)
                img = self.grab_image(-6)
                if self.tester.doc.dish_parameters(node)[-2][0] == 'MW':
                    image_area =['running_menu','mw_set']
                elif self.tester.doc.dish_parameters(node)[-2][0] in  ['CSL','CSM','CSH','ULH']:
                    image_area = ['running_menu','temp_set_combo']
                elif self.get_time_temp_default(node)[2] == 3:
                    image_area =['running_menu','temp_set']
                else:
                    image_area =['running_menu','temp_set_min']
                
                self.grab_display_and_compare(self.get_time_temp_default(node)[1],None,'en',img,f'Auto programs running temp {node}',image_area,compare_number=True)
                self.check_all_heaters(self.tester.doc.dish_parameters(node)[-2][0], system_heaters,node)  # check preheat heaters
                if self.tester.doc.dish_parameters(node)[-2][0] !='MW':
                    if self.tester.doc.dish_parameters(node)[-4][0] == 'P':
                        img = self.grab_image(-4)
                        self.compare_text(f'Auto programs title preheating {node}',self.crop_image(img,["pre_running_menu", "title"]),
                                self.tester.doc.translation_table['SYSTEM_TITLE_PREHEATING']['en'],language='en')
                        self.raise_temperature_to_setpoint(self.setpoint_temp(node))
                        sleep(70)
                        self.open_door()
                        self.set_temp_PT1000(self.setpoint_temp(node)-80)
                        self.close_door()
                        if self.tester.doc.type_str =='CraftG':
                            sleep(5)
                        else:
                            sleep(5)
                        self.check_all_heaters(self.tester.doc.dish_parameters(node)[-2][0], system_heaters,node)  # check preheat heaters
                    img = self.grab_image(-6)
                    if self.tester.doc.dish_parameters(node)[-4][0] == 'P':
                        self.compare_text(f'Auto programs title running preheat {node}',self.crop_image(img,["pre_running_menu", "title"]),
                                self.tester.doc.translation_table['SYSTEM_TITLE_PREHEATING']['en'],language='en')
                    else:
                        self.compare_text(f'Auto programs title running {node}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'AUTO_PROGRAM_{node}_TITLE']['en'].upper(),language='en')
                    self.raise_temperature_to_setpoint(self.setpoint_temp(node))
                    sleep(70)
                    self.check_all_heaters('OFF', system_heaters,node)  # check preheat heaters
                self.tester.device.button[1].push()
                self.tester.device.encoder[0].push()
                self.tester.device.button[1].push()
                #self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                self.set_temp_PT1000(5)
                self.steam_empty_tank()
                self.steam_reduction()
            self.tester.device.button[1].push(2)
            self.tester.das.set_pwm1 = (0, 50)
        
        def combi_microwave_running(self):
            if "MW" in self.tester.doc.model.name and "MF" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                system_heaters = self.digital_box_heaters()
                self.find_menu('HOME_COMBI-MICRO') 
                self.set_temp_PT1000(5) 
                for index, system_program in enumerate(self.tester.doc.system_programs('Combi Microwave')):
                    #################### change system
                    self.tester.device.encoder[0].push()
                    img = self.grab_image(set_exposure=-4)
                    print('#',self.image_to_text(self.crop_image(img, ["oven_menu", "temp_cmw"])),'#')
                    
                    if self.image_to_text(self.crop_image(img, ["oven_menu", "temp_cmw"])) != '160':
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(1)
                        self.tester.device.encoder[0].rotate(-1)
                        
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(index)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-4)
                    ##################### preheat off
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-3)
                    self.tester.device.encoder[0].push(1)
                    #######################################
                    self.tester.device.encoder[0].rotate(2)
                    sleep(1)
                    ### start the program
                    self.tester.device.encoder[0].push(1)
                    self.text_name(f'Check running program {system_program}',report_create=30)
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                    sleep(5)
                    img = self.grab_image(-4)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.compare_text(f'Auto programs title running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'],None,'en',img,
                                                f'Auto programs running temp {system_program}',['running_menu','temp_set_combo_mw'],compare_number=True)
                    self.check_all_heaters(system_program, system_heaters,system_program)  # check preheat heaters
                    self.raise_temperature_to_setpoint(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'])
                    sleep(70)
                    self.check_all_heaters('OFF', system_heaters,system_program)  # check preheat heaters
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push()    
                    self.set_temp_PT1000(5)
                    self.steam_reduction()
                    #sleep(30)
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have microwave program',report_create=20)
        
        def microwave_running(self):
            if "MW" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                system_heaters = self.digital_box_heaters()
                self.find_menu('HOME_MICROWAVE')
                for index,system_program in enumerate(self.tester.doc.system_programs('Microwave')):
                    #################### change system
                    self.tester.device.encoder[0].push()
                    img = self.grab_image(set_exposure=-4)
                    print('read temp-->',self.image_to_text(self.crop_image(img, ["oven_menu", "power"])))
                    if self.image_to_text(self.crop_image(img, ["oven_menu", "power"])) != '600':
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(1)
                        self.tester.device.encoder[0].rotate(-1)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(index)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-2)
                    sleep(1)
                    self.text_name(f'Check running program {system_program}',report_create=30)
                    ### start the program
                    self.tester.device.encoder[0].push(1)
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                    sleep(5)
                    img = self.grab_image(-4)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.compare_text(f'Title running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['POWER']['Proposed'],None,'en',
                                                img,f'Running temp {system_program}',['running_menu','mw_set'],compare_number=True)
                    self.check_all_heaters(system_program, system_heaters,system_program)  # check preheat heaters
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push()
                    self.steam_reduction()
                    self.set_temp_PT1000(5)
                    
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have microwave program',report_create=20)

        def oven_running(self):
            if 'MF' in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                system_heaters = self.digital_box_heaters()
                self.find_menu('HOME_OVEN')
                for index, system_program in enumerate(self.tester.doc.system_programs('Oven')):
                    #################### change system ##############
                    self.tester.device.encoder[0].push()
                    img = self.grab_image(set_exposure=-4)
                    print('read temp-->',self.image_to_text(self.crop_image(img, ["oven_menu", "temp"])))
                    if self.image_to_text(self.crop_image(img, ["oven_menu", "temp"])) != '180':
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(1)
                        self.tester.device.encoder[0].rotate(-1)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(index)
                    self.tester.device.encoder[0].push(1)
                    # preheat off
                    if self.tester.doc.system_parameters()[system_program]['PLUSMENU']['(FAST)PREHEAT'] == 'YES':
                        self.tester.device.encoder[0].rotate(-4)
                        self.tester.device.encoder[0].push(1)
                        self.tester.device.encoder[0].rotate(-3)
                        self.tester.device.encoder[0].push(1)
                        #######################################
                        self.tester.device.encoder[0].rotate(2)
                        sleep(1)
                    # system not have preheat
                    else:
                        self.tester.device.encoder[0].rotate(-2)
                    ### start the program
                    self.tester.device.encoder[0].push(1)
                    self.text_name(f'Check running parameters {system_program}',report_create=30)
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                    sleep(5)
                    img = self.grab_image(-4)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.compare_text(f'Title running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en')
                    if  system_program == 'LargeGrill':
                        image_area = ['running_menu','temp_set_grill']
                        temp = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'].replace('L','')
                    else:     
                        image_area = ['running_menu','temp_set']
                        temp = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed']
                    self.grab_display_and_compare(temp,None,'en',
                        img,f'Running temp {system_program}',image_area,compare_number=True)
                    
                    self.check_all_heaters(system_program, system_heaters,system_program)  # check preheat heaters
                    self.raise_temperature_to_setpoint(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'])
                    sleep(70)
                    self.check_all_heaters('OFF', system_heaters,system_program)  # check preheat heaters
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push()    
                    self.steam_reduction()
                    self.steam_empty_tank()
                    self.set_temp_PT1000(5)
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have oven program',report_create=20)
        
        def steam_running(self):
            if "SS" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                self.set_temp_PT1000(20)
                self.tester.das.set_pwm1 = (100, 50)
                system_heaters = self.digital_box_heaters()
                self.find_menu('HOME_STEAM')
                for index,system_program in enumerate(self.tester.doc.system_programs('Steam')):
                    self.tester.device.encoder[0].push()
                    img = self.grab_image(set_exposure=-4)
                    print('#',self.image_to_text(self.crop_image(img,  ['steam','temp'])),'#')
                    if self.image_to_text(self.crop_image(img,  ['steam','temp'])) != '100':
                        self.tester.device.encoder[0].push()
                        self.tester.device.encoder[0].rotate(1)
                        self.tester.device.encoder[0].rotate(-1)
                
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(index)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-4)
                    ##################### preheat off
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-3)
                    self.tester.device.encoder[0].push(1)
                    #######################################
                    self.tester.device.encoder[0].rotate(2)
                    sleep(1)
                    ### start the program
                    self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                    self.tester.device.encoder[0].push(1)
                    sleep(1)
                    self.tester.device.encoder[0].push(1) # 
                    self.text_name(f'Check running parameters {system_program}',report_create=30)
                    sleep(3)
                    self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
                    sleep(3)
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
                    sleep(3)
                    img = self.grab_image(-4)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.compare_text(f'Title running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                                        self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'],None,'en',
                                                    img,f'Running temp {system_program}',['running_menu','temp_set'],compare_number=True)
                    self.open_door()
                    self.set_temp_PT1000(50)
                    self.close_door()
                    sleep(5)
                    self.check_all_heaters(system_program, system_heaters,system_program)  # check preheat heaters
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push()
                    #self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                    self.steam_reduction()
                    self.steam_empty_tank()
                    self.set_temp_PT1000(5)
                self.tester.device.button[1].push(2)
                self.tester.das.set_pwm1 = (0, 50)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have steam program',report_create=20)
        
        def combi_steam_running(self):
            if "SS" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                system_heaters = self.digital_box_heaters()
                self.tester.das.set_pwm1 = (100, 50)
                self.find_menu('HOME_COMBI-STEAM')
                for index, system_program in enumerate(self.tester.doc.system_programs('Combi Steam')):
                    #################### change system
                    self.tester.device.encoder[0].push()
                    #img = self.grab_image(set_exposure=-4)
                    #print('#',self.image_to_text(self.crop_image(img,  ["oven_menu", "temp_csteam"])),'#')
                    #if self.image_to_text(self.crop_image(img, ["oven_menu", "temp_csteam"])) != '160':
                    #    self.tester.device.encoder[0].push()
                    #    self.tester.device.encoder[0].rotate(1)
                    #    self.tester.device.encoder[0].rotate(-1)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(index)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-4)
                    ##################### preheat off
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(-3)
                    self.tester.device.encoder[0].push(1)
                    #######################################
                    self.tester.device.encoder[0].rotate(2)
                    sleep(1)
                    ### start the program
                    self.tester.device.encoder[0].push(1)
                    self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                    sleep(1)
                    self.tester.device.encoder[0].push(1) # 
                    sleep(3)
                    self.tester.das.digital_out[self.switch('DOOR')] = 0 # door
                    sleep(3)
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door
                    sleep(3)
                    self.text_name(f'Check running program {system_program}',report_create=30)
                    sleep(15)
                    img = self.grab_image(-2)
                    system = self.normalize_mode(self.tester.doc.system_parameters()[system_program]['DESIGNATOR'])
                    self.compare_text(f'Title running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'],None,'en',
                                                    img,f'Running temp {system_program}',['running_menu','temp_set_combo'],compare_number=True)
                    self.open_door()
                    self.set_temp_PT1000(5)
                    self.close_door()
                    sleep(5)
                    self.check_all_heaters(system_program, system_heaters,system_program)  # check preheat heaters
                    self.raise_temperature_to_setpoint(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'])
                    sleep(50)
                    self.check_all_heaters('OFF', system_heaters,system_program)  # check preheat heaters
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push(2)
                    #self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read  
                    self.set_temp_PT1000(5)
                    self.steam_reduction()
                    self.steam_empty_tank()
                self.tester.das.set_pwm1 = (0, 50)
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have steam program',report_create=20)
        
        def auto_programs_running(self):
            self.device_off()
            self.standby_mode()
            self.set_language_manual('en')
            self.find_menu('HOME_AUTOPROGRAMS')
            self.tester.device.encoder[0].push()
            self.auto_recipes_running(self.tester.doc.auto_recipes()[0])
            self.tester.device.button[1].push(2)

        def auto_programs_prerunning(self,lang):
            self.device_off()
            self.standby_mode()
            self.set_language_manual(lang)
            self.find_menu('HOME_AUTOPROGRAMS')
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(1) # skip favorites
            # prerunning_menu=False, check_main_menu=True
            self.check_auto_programs(self.tester.doc.auto_recipes()[0],self.tester.doc.auto_recipes()[1],lang,prerunning_menu=True,check_main_menu=False)
        #####################max,min and default temperature and time ############################
        def combi_microwave_max_min(self):
            if "MW" in self.tester.doc.model.name and "MF" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                self.find_menu('HOME_COMBI-MICRO')  
                #################### change system
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-4)
                print('#',self.image_to_text(self.crop_image(img, ["combi_micro", "temp"])),'#')
                if self.image_to_text(self.crop_image(img, ["combi_micro", "temp"])) != '160':
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].rotate(-1)
                for index, system_program in enumerate(self.tester.doc.system_programs('Combi Microwave')):
                    # check default temp and power and time
                    self.text_name(f'Check parameters min,max and default {system_program}',report_create=30)
                    img = self.grab_image(-1)
                    dt = datetime.strptime(self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['Proposed'], '%H:%M:%S')
                    short_time = dt.strftime('%H:%M')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'],None,'en',
                                                img,f'Temp proposed {system_program}',['combi_micro','temp'],compare_number=True)
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['POWER']['Proposed'],None,'en',
                                                img,f'Power proposed {system_program}',['combi_micro','power'],compare_number=True)
                    #self.grab_display_and_compare(short_time,None,'en',
                    #                           img,f'Time proposed {system_program}',['combi_micro','time'],compare_number=True)
                    # check temp min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_temp_min(system_program,['combi_micro','temp_min'])
                    self.check_temp_max(system_program,['combi_micro','temp'])
                    # check power min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_power_min(system_program,['combi_micro','power_min'])
                    self.check_power_max(system_program,['combi_micro','power'])
                    ### check time min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_time_min(system_program,['combi_micro','time'])
                    self.check_time_max_low(system_program,['combi_micro','time'])
                    self.tester.device.encoder[0].rotate(-3)
                    # change system
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push()
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have microwave program',report_create=20)
        
        def microwave_max_min(self):
            if "MW" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                system_heaters = self.digital_box_heaters()
                self.find_menu('HOME_MICROWAVE')
                #################### change system
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-4)
                print('#',self.image_to_text(self.crop_image(img, ["microwave", "power"])),'#')
                if self.image_to_text(self.crop_image(img, ["microwave", "power"])) != '600':
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].rotate(-1)
                for index,system_program in enumerate(self.tester.doc.system_programs('Microwave')):
                    # check default temp and power and time
                    self.text_name(f'Check parameters min,max and default {system_program}',report_create=30)
                    img = self.grab_image(-1)
                    dt = datetime.strptime(self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['Proposed'], '%H:%M:%S')
                    short_time = dt.strftime('%M:%S')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['POWER']['Proposed'],None,'en',
                                                img,f'Power proposed {system_program}',['microwave','power'],compare_number=True)
                    #self.grab_display_and_compare(short_time,None,'en',
                     #                           img,f'Time proposed {system_program}',['microwave','time'],compare_number=True)
                    
                    # check power min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_power_min(system_program,['microwave','power_min'])
                    self.check_power_max(system_program,['microwave','power_max'])
                    ### check time min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_time_min(system_program,['microwave','time'],convert_min=True,rotate=100)
                    self.check_time_max_high(system_program,['microwave','time'],convert_min=True,rotate=600)
                    self.tester.device.encoder[0].rotate(-2)
                    # change system
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push()
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have microwave program',report_create=20)

        def oven_max_min(self):
            if 'MF' in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                self.find_menu('HOME_OVEN')
                self.tester.device.encoder[0].push()
                #################### change system
                img = self.grab_image(set_exposure=-4)
                if self.image_to_text(self.crop_image(img, ["oven_menu", "temp"])) != '180':
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].rotate(-1)
                for index, system_program in enumerate(self.tester.doc.system_programs('Oven')):
                    # check default temp and power and time
        
                    self.text_name(f'Check parameters min,max and default {system_program}',report_create=30)
                    img = self.grab_image(-1)
                    if self.tester.doc.system_parameters()[system_program]['PLUSMENU']['(FAST)PREHEAT'] == 'YES':
                        temp_area = ['oven_param','temp']
                        time_area = ['oven_param','time']
                    else:
                        temp_area = ['oven_param','temp_preheat_off']
                        time_area = ['oven_param','time_preheat_off']
                    
                    temp = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed']
                    if  system_program == 'LargeGrill':
                        temp = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'].replace('L','')
                        time_area = ['oven_param','time_grill']
                    self.grab_display_and_compare(temp,None,'en',
                                                img,f'Temp proposed {system_program}',temp_area,compare_number=True)
                    # check temp min max
                    self.tester.device.encoder[0].rotate(1)
                    if self.tester.doc.system_parameters()[system_program]['PLUSMENU']['(FAST)PREHEAT'] == 'YES':
                        self.check_temp_min(system_program,['oven_param','temp_min'])
                    else:
                        self.check_temp_min(system_program,['oven_param','temp_preheat_off'])
                    self.check_temp_max(system_program,temp_area)
                    ### check time min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_time_max_high(system_program,time_area,rotate=650)
                    self.tester.device.encoder[0].rotate(-2)
                    # change system
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push()
                    #if index == 3:
                    #   break
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have oven system',report_create=30) 
    
        def steam_max_min(self):
            if "SS" in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                self.tester.das.set_pwm1 = (100, 50)
                self.find_menu('HOME_STEAM')
                self.tester.device.encoder[0].push()
                img = self.grab_image(-4)
                print('#',self.image_to_text(self.crop_image(img, ['steam','temp'])),'#')
                if self.image_to_text(self.crop_image(img,  ['steam','temp'])) != '100':
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].rotate(-1)
                for system_program in self.tester.doc.system_programs('Steam'):
                    self.text_name(f'Check parameters min,max and default {system_program}',report_create=30)
                    img = self.grab_image(-1)
                    dt = datetime.strptime(self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['Proposed'], '%H:%M:%S')
                    short_time = dt.strftime('%H:%M')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'],None,'en',
                                                img,f'Temp proposed {system_program}',['steam','temp'],compare_number=True)
                    #self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['MOISTURE']['Proposed'],None,'en',
                    #                            img,f'Moisture proposed {system_program}',['steam','moisture'],compare_number=True)
                    #self.grab_display_and_compare(short_time,None,'en',
                    #                            img,f'Time proposed {system_program}',['steam','time'],compare_number=True)
                    # check temp min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_temp_min(system_program,['steam','temp_min'],rotate=100)
                    self.check_temp_max(system_program,['steam','temp'],rotate=100)
                    ### check time min max
                    self.tester.device.encoder[0].rotate(2)
                    #check_time_min(self,system_program,['steam_param','time'])
                    self.check_time_max_low(system_program,['steam','time'],rotate=850)
                    self.tester.device.encoder[0].rotate(-3)
                    # change system
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push()
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have steam program',report_create=20)
    
        def combi_steam_max_min(self):
            if "SS" in self.tester.doc.model.name and 'MF' in self.tester.doc.model.name:
                self.device_off()
                self.standby_mode()
                self.set_language_manual('en')
                system_heaters = self.digital_box_heaters()
                self.tester.das.set_pwm1 = (100, 50)
                self.find_menu('HOME_COMBI-STEAM')
                self.tester.device.encoder[0].push()
                img = self.grab_image(set_exposure=-4)
                #print('#',self.image_to_text(self.crop_image(img, ["oven_menu", "temp_csteam"])),'#')
                if self.image_to_text(self.crop_image(img, ["oven_menu", "temp_csteam"])) != '160':
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].rotate(-1)
                #################### change system
                for index, system_program in enumerate(self.tester.doc.system_programs('Combi Steam')):
                    # check default temp and power and time
                    self.text_name(f'Check parameters min,max and default {system_program}',report_create=30)
                    img = self.grab_image(-1)
                    dt = datetime.strptime(self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['Proposed'], '%H:%M:%S')
                    short_time = dt.strftime('%H:%M')
                    self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']['Proposed'],None,'en',
                                                img,f'Temp proposed {system_program}',['combi_steam','temp'],compare_number=True)
                    #self.grab_display_and_compare(self.tester.doc.system_parameters()[system_program]['SETTINGS']['MOISTURE']['Proposed'],None,'en',
                    #                            img,f'Moisture proposed {system_program}',['combi_steam','moisture_min'],compare_number=True)
                    #self.grab_display_and_compare(short_time,None,'en',
                    #                            img,f'Time proposed {system_program}',['combi_steam','time'],compare_number=True)
                    # check temp min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_temp_min(system_program,['combi_steam','temp'])
                    self.check_temp_max(system_program,['combi_steam','temp'],rotate=140)
                    # check power min max
                    self.tester.device.encoder[0].rotate(1)
                    self.check_moisture_min(system_program,['combi_steam','moisture_min'])
                    self.check_moisture_max(system_program,['combi_steam','moisture'])
                    ### check time min max
                    self.tester.device.encoder[0].rotate(1)
                    #check_time_min(self,system_program,['combi_steam','time'])
                    self.check_time_max_high(system_program,['combi_steam','time'],rotate=650)
                    self.tester.device.encoder[0].rotate(-3)
                    # change system
                    self.tester.device.encoder[0].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push()
                self.tester.device.button[1].push(2)
            else:
                self.text_name(f'Model {self.tester.doc.model.name} not have steam program',report_create=20)
        ##################################################################################################
        def info_door(self):
            self.tester.device.button[0].push()
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.device.encoder[0].rotate(2)
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.device.encoder[0].push()
            self.open_door()
            
            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Door open info",
                        self.crop_image(img, ["display", "all"]),
                        self.get_translation_string("POP_RUNNING_DOOR-OPEN", lang),
                        self.get_translation_string("POP_RUNNING_DOOR-OPEN", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Door open check failed ({lang}): {e}")
            self.close_door() #door close
            sleep(2)
            self.tester.device.button[0].push()
            sleep(3)

        def info_insert_dish(self):
            if "MF" in self.tester.doc.model.name:
                self.find_menu("HOME_OVEN")
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(5)
                self.tester.device.encoder[0].push()
            elif "SS" in self.tester.doc.model.name:
                self.find_menu("HOME_STEAM")
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(6)
                self.tester.device.encoder[0].push()
                sleep(10)
                self.tester.device.encoder[0].push()
                sleep(15)
            elif "MW" in self.tester.doc.model.name:
                self.find_menu("HOME_MICROWAVE")
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(4)
                self.tester.device.encoder[0].push()

            for temp in range(40,260,10):
                self.set_temp_PT1000(temp)
                sleep(0.5) 
            sleep(30)

            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Insert dish info",
                        self.crop_image(img, ["info", "text2"]),
                        self.get_translation_string("POP_RUNNING_PREHEAT_DONE", lang),
                        self.get_translation_string("POP_RUNNING_PREHEAT_DONE", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Insert dish check failed ({lang}): {e}")

                try:
                    self.compare_text(
                        "Insert dish info",
                        self.crop_image(img, ["info", "text3"]),
                        self.get_translation_string("POP_RUNNING_INSERT-DISH", lang),
                        self.get_translation_string("POP_RUNNING_INSERT-DISH", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Insert dish check failed ({lang}): {e}")
            self.set_temp_PT1000(40)
            self.tester.das.digital_out[self.switch('DOOR')] = 0
            self.tester.device.button[0].push()
            
            sleep(5)

        def info_insert_water_tank(self):
            self.tester.device.button[0].push()
            self.standby_mode()
            self.tester.das.set_pwm1 = (200,50)
            self.tester.device.encoder[0].rotate(-10)
            self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
            self.tester.das.set_pwm1 = (0,50)
            self.set_language_manual("en")
            self.find_menu("HOME_STEAM")
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(4)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(2)
            self.tester.device.encoder[0].push()
            sleep(5)
            self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
            sleep(7)

            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Insert the water tank reservoir",
                        self.crop_image(img, ["display", "all"]),
                        self.get_translation_string("POP_WATER-TANK_INSERT", lang),
                        self.get_translation_string("POP_WATER-TANK_INSERT", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Insert the water tank reservoir failed ({lang}): {e}")
                

            self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
            #self.tester.device.button[0].push()
            '''
            self.tester.das.set_pwm1 = (0,50)
            sleep(5)

            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Read Water reservoir message",
                        self.crop_image(img, ["info", "text2"]),
                        self.get_translation_string("POP_WATER-TANK_RUNNING_EMPTY", lang),
                        self.get_translation_string("POP_WATER-TANK_RUNNING_EMPTY", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Read Water reservoir message failed ({lang}): {e}")

                try:
                    self.compare_text(
                        "Read Water reservoir message",
                        self.crop_image(img, ["info", "text3"]),
                        self.get_translation_string("POP_WATER-TANK_RUNNING_EMPTY_SUB", lang),
                        self.get_translation_string("POP_WATER-TANK_RUNNING_EMPTY_SUB", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Read Water reservoir message failed ({lang}): {e}")
            '''
            self.tester.device.button[0].push()

        def info_meat_probe(self):
            self.tester.device.button[0].push()
            self.standby_mode()
            if "MF" in self.tester.doc.model.name:
                self.find_menu("HOME_OVEN")
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(4)
                self.tester.device.encoder[0].push()
                sleep(2)
                self.tester.device.encoder[0].rotate(5)
                self.tester.device.encoder[0].push()
                sleep(2)
                self.tester.device.encoder[0].rotate(3)
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(-1)
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(2)
                self.tester.device.encoder[0].push()
                sleep(2)
                self.tester.device.encoder[0].rotate(5)
                self.tester.device.encoder[0].push()
            elif "SS" in self.tester.doc.model.name:
                self.find_menu("HOME_STEAM")
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(6)
                self.tester.device.encoder[0].push()
                sleep(2)
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].push()
                sleep(2)
                self.tester.device.encoder[0].rotate(4)
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(-1)
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(2)
                self.tester.device.encoder[0].push()

            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Connect FOOD PROBE",
                        self.crop_image(img, ["info", "text4"]),
                        self.get_translation_string("POP_FOOD-PROBE_INSERT", lang),
                        self.get_translation_string("POP_FOOD-PROBE_INSERT", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Insert dish check failed ({lang}): {e}")

            self.tester.device.button[0].push()
            
        def info_door_lock(self):
            self.tester.device.button[0].push()
            
            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 1
                sleep(4)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Door lock is ON",
                        self.crop_image(img, ["info", "info_door_lock"]),
                        self.get_translation_string("POP_DOOR-LOCK_ON", lang),
                        self.get_translation_string("POP_DOOR-LOCK_ON", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Insert dish check failed ({lang}): {e}")
                self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 0
                sleep(8)


            self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 0
            sleep(2)
            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 0
                sleep(4)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Door lock is OFF",
                        self.crop_image(img, ["info", "info_door_lock"]),
                        self.get_translation_string("POP_DOOR-LOCK_OFF", lang),
                        self.get_translation_string("POP_DOOR-LOCK_OFF", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Insert dish check failed ({lang}): {e}")
                self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 1
                sleep(8)

            self.tester.das.digital_out[self.switch('DOOR_LOCK')] = 0
            sleep(3)
            self.tester.device.button[0].push()
            sleep(3)

        def info_kitchen_timer(self):
            self.tester.device.button[0].push()
            self.tester.device.button[2].push()
            self.tester.device.encoder[0].rotate(3)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(11)
            self.tester.device.encoder[0].push()
            sleep(65)
            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Kitchen timer has elapsed!",
                        self.crop_image(img, ["info", "info_kitchen_timer"]),
                        self.get_translation_string("DAM_POP_TIMERS_ELAPSED", lang),
                        self.get_translation_string("DAM_POP_TIMERS_ELAPSED", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Kitchen timer elapsed failed ({lang}): {e}")
            self.tester.device.button[0].push()

        def info_fast_preheat(self):
            self.tester.device.button[0].push()
            self.standby_mode()
            self.find_menu("HOME_OVEN")
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(3)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(2)
            self.tester.device.encoder[0].push()

            for temp in range(40,260,10):
                self.set_temp_PT1000(temp)
                sleep(0.5) 
            sleep(30)

            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Fast preheat info",
                        self.crop_image(img, ["info", "text2"]),
                        self.get_translation_string("POP_RUNNING_FAST-PREHEAT_DONE", lang),
                        self.get_translation_string("POP_RUNNING_FAST-PREHEAT_DONE", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Fast preheat info failed ({lang}): {e}")
                
                try:
                    self.compare_text(
                        "Fast preheat info",
                        self.crop_image(img, ["info", "text3"]),
                        self.get_translation_string("POP_RUNNING_PREHEAT_FINISH_INFO", lang),
                        self.get_translation_string("POP_RUNNING_PREHEAT_FINISH_INFO", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Fast preheat info failed ({lang}): {e}")
            self.tester.device.button[0].push()
            sleep(3)

        def info_factory_reset(self):
            self.tester.device.button[0].push()
            self.find_menu("SETTINGS_UPDATE_RESET_FACTORY_RESET")
            sleep(3)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(2)
            self.tester.device.encoder[0].push()

            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Factory reset info",
                        self.crop_image(img, ["info", "info_yes_no_popup_title"]),
                        self.get_translation_string("POP_SETTINGS_FACTORY-RESET", lang),
                        self.get_translation_string("POP_SETTINGS_FACTORY-RESET", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Factory reset info failed ({lang}): {e}")

                try:
                    self.compare_text(
                        "Factory reset info",
                        self.crop_image(img, ["info", "info_yes_no_popup"]),
                        self.get_translation_string("POP_FACTORY-RESET", lang),
                        self.get_translation_string("POP_FACTORY-RESET", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Factory reset info failed ({lang}): {e}")
            self.tester.device.button[3].push(3)
        
        def info_wifi_connect(self):
            self.tester.device.button[0].push()
            self.tester.device.button[2].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()

            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Wifi connect info",
                        self.crop_image(img, ["info", "info_wifi_title"]),
                        self.get_translation_string("POP_NO-CONNECTION_TITLE", lang),
                        self.get_translation_string("POP_NO-CONNECTION_TITLE", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Wifi connect info failed ({lang}): {e}")

                try:
                    self.compare_text(
                        "Wifi connect info",
                        self.crop_image(img, ["info", "info_wifi_button"]),
                        self.get_translation_string("POP_NO-CONNECTION_CONNECT", lang),
                        self.get_translation_string("POP_NO-CONNECTION_CONNECT", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Wifi connect info failed ({lang}): {e}")
            self.tester.device.button[0].push()
            sleep(3)

        def info_power_failure(self):
            self.tester.device.button[0].push()
            self.standby_mode()
            self.tester.device.button[0].push()
            self.find_menu("DEFROST")
            sleep(2)
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.device.encoder[0].rotate(2)
            self.tester.device.encoder[0].push()
            sleep(10)
            self.tester.das.main = 0
            sleep(self.power_off_time())
            self._elements_steam_switch_on()
            self.tester.das.main = 1
            sleep(20)
            for lang in self.tester.doc.languages:
                self.set_language_manual(lang)
                img = self.grab_image()
                try:
                    self.compare_text(
                        "Power failure info",
                        self.crop_image(img, ["info", "info_wifi_title"]),
                        self.get_translation_string("POP_PF_POWER-FAILURE", lang),
                        self.get_translation_string("POP_PF_POWER-FAILURE", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Power failure info failed ({lang}): {e}")
                try:
                    self.compare_text(
                        "Power failure button info",
                        self.crop_image(img, ["info", "info_yes_button"]),
                        self.get_translation_string("POP_PF_RESUME", lang),
                        self.get_translation_string("POP_PF_RESUME", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Power failure info button failed ({lang}): {e}")
                try:
                    self.compare_text(
                        "Power failure button info",
                        self.crop_image(img, ["info", "info_no_button"]),
                        self.get_translation_string("UI_CANCEL", lang),
                        self.get_translation_string("UI_CANCEL", "en"),
                        language=lang
                    )
                except AssertionError as e:
                    print(f"[WARN] Power failure button info failed ({lang}): {e}")

            self.tester.device.button[0].push()
            sleep(3)
        ############################ check info translation text #########################################
        def info_translation_text(self): 
            self.device_off()
            self.standby_mode()
            self.set_language_manual("en")
            
            # -------- Door is open ----------------------------
            self.info_door()

            # -------- Insert the dish -------------------------
            self.info_insert_dish()

            # -------- Connect meat probe ----------------------
            self.info_meat_probe()

            # -------- Door lock on/off ------------------------
            self.info_door_lock()

            # -------- Kitchen timer elapsed -------------------
            self.info_kitchen_timer()

            # -------- Fast preheat done -----------------------
            if "MF" in self.tester.doc.model.name:
                self.info_fast_preheat()

            # -------- Factory reset ---------------------------
            self.info_factory_reset()

            # -------- Wi-fi connect ---------------------------
            self.info_wifi_connect()
            
            #-------- Power failure ----------------------------
            self.info_power_failure()

            #-------- Insert the water tank reservoir ----------
            if "SS" in self.tester.doc.model.name:
                self.info_insert_water_tank()
        ############################################## Elements function ########################################### 
        def get_time_area(self,node):
            intensity,weight = self.tester.doc.dish_parameters(node)[14:16][0:2]
            if intensity[0]== None and weight[0] == None:
                time_area = 'time0'
            elif  intensity[0]== None or weight[0] == None:
                time_area = 'time1'
            else:
                time_area = 'time2'
            return time_area
        
        def intensity_button_change(self,node):
            intensity,weight = self.tester.doc.dish_parameters(node)[14:16][0:2]  
            if  weight[0] == None:
                self.tester.device.touch[119].push(2)  # decrease intensity
            else:
                self.tester.device.touch[121].push(2)  # decrease intensity
            
        def grab_temperature(self,img,system_program,image_area=['display','all'],state ='Proposed'): 
            # state can be Proposed MAX MIN
            if system_program in ['Microwave','MicrowaveDefrost']:
                dict_param = 'POWER'
            else:
                dict_param = 'TEMPERATURE'
            value_len = len(str(self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state]))
            if value_len == 2:
                image_area = [image_area[0],f'{image_area[1]}_min']
            elif value_len == 4:
                image_area = [image_area[0],f'power_max']
            read_parameter = self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state]
            max_temp = int(self.tester.doc.model_temp_max())
            if read_parameter != '-':
                if  system_program == 'LargeGrill':
                        read_parameter = self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state].replace('L','')
                else:
                    if system_program in ['Microwave','MicrowaveDefrost']:
                        read_parameter = int(read_parameter)
                    else:
                        read_parameter = min(int(read_parameter), int(max_temp))
                    
                self.grab_display_and_compare(str(read_parameter),None,'en',
                                            img,f'{dict_param} {state} {system_program} {image_area}',image_area,compare_number=True)

        def grab_power(self,img,system_program,image_area=['display','all'],read_parameter='0'): 
            # state can be Proposed MAX MIN
            if len(read_parameter) == 2:
                image_area = [image_area[0],f'{image_area[1]}_min']
            elif len(read_parameter) == 4:
                image_area = [image_area[0],f'power_max']
            if read_parameter != '-':
                self.grab_display_and_compare(read_parameter,None,'en',
                                            img,f'POWER {read_parameter}W {system_program} {image_area}',image_area,compare_number=True)

        def grab_moisture_power(self,img,system_program,image_area=['display','all'],state ='Proposed'): 
            # state can be Proposed MAX MIN
            if any('Microwave' in item for item in [system_program]):
                dict_param = 'POWER'
            elif system_program =='FastCool':
                dict_param = 'TEMPERATURE'
            else:
                dict_param = 'MOISTURE'
            read_parameter = self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state]
            if len(str(self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state])) == 2:
                image_area = [image_area[0],f'{image_area[1]}_min']
            if read_parameter != '-':
                self.grab_display_and_compare(read_parameter,None,'en',
                                            img,f'{dict_param} {state} {system_program} {image_area}',image_area,compare_number=True)

        def grab_dryness(self,img,system_program,image_area=['display','all'],state ='Proposed'): 
            # state can be Proposed MAX MIN
            dict_param = 'DRYNESS'
            read_parameter = self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state]
            if len(str(self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state])) == 2:
                image_area = [image_area[0],f'{image_area[1]}_min']
            if read_parameter != '-':
                self.grab_display_and_compare(read_parameter,None,'en',
                                            img,f'{dict_param} {state} {system_program} {image_area}',image_area,compare_number=True)

        def grab_duration_time(self,img,system_program,image_area=['display','all'],state ='Proposed',convert_min=False): 
            # state can be Proposed,MAX,MAXLOW,MAXMID,MAXHIGH,
            short_time = self.convert_duration(system_program,state,convert_min=convert_min)
            dict_param = 'DURATION'
            if len(short_time) < 5:
                image_area = [image_area[0],f'{image_area[1]}_min']
            read_parameter = self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state]
            ##test
            #self.grab_display_and_compare(short_time,None,'en',
              #                             img,f'show all dispaly',['display','all'],compare_number=True)
            if read_parameter != '-':
                self.grab_display_and_compare(short_time,None,'en',
                                            img,f'{dict_param} {state} {system_program} {image_area}',image_area,compare_number=True)
                return True
            else:
                return False
            
        def convert_duration(self,system_program,state,convert_min=False):
            dict_param = 'DURATION'
            read_parameter = self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state]
            if read_parameter != '-':
                h, m, s = map(int, read_parameter.split(':'))  # Manual parsing to allow 24:00:00
                if convert_min:
                    total_minutes = h * 60 + m
                    short_time = f'{total_minutes:01d}:{s:02d}'
                #elif self.tester.doc.system_parameters()[system_program]['SETTINGS'][dict_param][state][0:2] == '00':
                 #   short_time = f'{m:02d}:{s:02d}'  # Use manually parsed minutes/seconds
                else:
                    short_time = f'{h:01d}:{m:02d}'  # Use manually parsed hours/minute
            else:
                short_time = '-'
            return short_time
        
        def set_time_manual(self,time:str,combo_system:bool=False):
            # t46 normal
            # t59 combo
            touch_index = 59 if combo_system else 46
            self.tester.device.touch[touch_index].push() # push time middle
            sleep(1)
            touch_map = {
                '0': 69,
                '1': 70,
                '2': 71,
                '3': 72,
                '4': 73,
                '5': 74,
                '6': 75,
                '7': 76,
                '8': 77,
                '9': 78,
            }
            #---------------------------------------------
            for number in time.replace(':',''):
                if number in touch_map:
                    self.tester.device.touch[touch_map[number]].push()
                    sleep(1)
            sleep(1)
            self.tester.device.touch[81].push() # ok (✓)
            self.tester.device.touch[80].push() # cancle
            
        def find_max_low_duration(self,system_program,convert_min=False,combo_system=True,state = 'MAXLOW'):
            try:
                settings = self.tester.doc.system_parameters()[system_program]['SETTINGS']
                duration = settings['DURATION'][state]
                temp_settings = settings['TEMPERATURE']

                if duration != '-'and state=='MAXLOW':
                    temp_min = temp_settings['MIN']
                    temp_max = temp_settings['MAX']
                    temp_step = temp_settings['STEP']

                    # Nastavitev temperature, če je dosegljiva
                    if temp_max >= TEMP_RANGE:
                        move = (TEMP_RANGE - temp_min) / temp_step
                        touch_index = 54 if combo_system else 42
                        self.tester.device.touch[touch_index].push(repeat=int(move))

                        img = self.grab_image(-7)
                        image_area = ['program_combo', 'temp'] if combo_system else ['program_normal', 'temp']

                        self.grab_display_and_compare(
                            str(TEMP_RANGE), None, 'en', img, 'Check set temperature',
                            image_area, compare_number=True
                        )
            except TypeError:
                pass
            # Nastavi čas
            short_time = self.convert_duration(system_program, state, convert_min=convert_min)
            self.set_time_manual(short_time, combo_system)

            # Drsnik (scrollanje)
            slide_index = 10 if combo_system else 6
            self.tester.device.touch[slide_index].slide(
                repeat=1, scroll_rotate=True, scroll_direction=True, slide_speed='fast'
            )
            self.tester.device.touch[slide_index].slide(
                repeat=3, scroll_rotate=False, scroll_direction=True, slide_speed='fast'
            )
    
    return TestBaseBio25


