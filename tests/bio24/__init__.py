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
import unicodedata
from lib.remote_ocr import set_language_remote, close_all_readers
from lib.stall_guard import StallGuardMixin
from lib.clock_check import ClockCheckMixin
from lib.helpers import recipe_display_weight, recipe_running_time
from lib.camera_service import grab_display_image, wait_display_ready, patch_camera_restart
from lib.das_takeover import ensure_dut_service, is_dut_response_timeout, patch_tester, rebind_recovered_device, recover_dut_after_reset, reset_das_and_dut_services, traced_set_up
from lib.heater_wait import display_html, wait_for_heaters
from lib.exposure_retry import read_right_with_other_exposure
from lib.recipe_temperature import install_recipe_temperature_limit
from lib.recipe_duration import install_recipe_duration_fix
from lib.menu_tree_patch import install_setting_exclusion
from lib.spec_tables_patch import (
    install_descale_key_fix, install_manual_program_systems, install_meat_probe_tree_exclusions,
    install_steam_max_time_fix,
)
from lib.released_translations import (
    install_released_recipes, install_released_translations,
    sync_released_recipes, sync_released_strings, sync_specification,
)
from tester._doc._bio24 import Bio24

patch_tester()
patch_camera_restart()
install_recipe_temperature_limit(Bio24)
install_recipe_duration_fix(Bio24)
install_setting_exclusion(Bio24, "strSettingsCalibration")
install_descale_key_fix()
install_meat_probe_tree_exclusions()
install_manual_program_systems()
install_steam_max_time_fix()
install_released_translations(Bio24, "BIO24")
install_released_recipes(Bio24)
import gc
from bio24.data import DATA_ROOT, SELECT_EXECUTOR,CAMERA_ENABLE,PYRO_MODEL
from pb_logging import attach as pb_log_attach, flush as pb_log_flush
DISPLAY = [320,124]
df = DeviceFamily.BIO24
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
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")
image_check = 0
FIRST_RELAY = 0
LAST_RELAY  = 24
languages = [
    "EN", "DE", "NL", "PL", "FR", "IT", "ES", "SL", "DA", "NO",
    "FI", "SV", "RU", "KK", "UK", "CS", "SK", "HR", "SR", "EL",
    "HU", "SCN", "PT", "RO", "BL", "ET", "LT", "LV"
]


def test_base_factory(
    type: dc.Type,
    model: dc.Model,
    brand: dc.Brand,
):
    TestCaseBase = DeviceTestCase[df, (type, model, brand)]

    class TestBaseBio24(StallGuardMixin, ClockCheckMixin, TestCaseBase):
        tester: Tester
        @classmethod
        def setUpClass(cls):
            cls._setup_error = None

            try:
                sync_specification(os.environ.get("TEST_DATA_DIR", DATA_ROOT))
                sync_released_strings(os.environ.get("TEST_DATA_DIR", DATA_ROOT))
                sync_released_recipes(os.environ.get("TEST_DATA_DIR", DATA_ROOT))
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

                pb_log_attach(cls.tester, cls.__module__.split(".")[-1])

                if hasattr(cls.tester.device, "display"):
                    cls._wait_display_ready()

                if hasattr(cls.tester.doc, "start_background_parsing"):
                    cls.tester.doc.start_background_parsing()
                else:
                    print("ℹ doc has no start_background_parsing → skipping")

                cls.device_off_begin()

            except Exception as e:
                import traceback
                cls._setup_error = e
                print("\n" + "=" * 80)
                print("[SETUP ERROR]")
                traceback.print_exc()
                print("=" * 80 + "\n")

        @classmethod
        def tearDownClass(cls):
            pb_log_flush()
            close_all_readers()
            super().tearDownClass()

        def tearDown(self):
            # test results keep references to images; free what is unreachable after every test
            try:
                super().tearDown()
            finally:
                gc.collect()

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
            """
            Universal test wrapper:
            - ujame VSE izjeme iz posameznih testov
            - NE ustavi cele test suite
            - pokliče watchdog/recover
            - označi test kot fail, ampak nadaljuje
            """
            try:
                super().run(result)
            except Exception as e:
                print("[UNIVERSAL ERROR CATCHER]", e)

                # watchdog/reset RPi/DAS/PB/LB
                try:
                    self.rpi_services_watchdog()
                except Exception as ee:
                    print("[WATCHDOG ERROR DURING RECOVERY]", ee)

                # označi test kot fail, ampak NE ustavi suite
                if result is not None:
                    result.addError(self, sys.exc_info())
        
        def _ensure_das_ready(self, timeout=40):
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
           
        def _reconnect_device(self):
            self._ensure_das_ready(timeout=45)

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

        def _connect_device_robust(self):
            try:
                self.tester.device.connect()
            except Exception as ex:
                print(f"⚠ device connect failed, hard reconnect: {ex}")
                self._reconnect_device()
        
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

        def setUp(self):
            if getattr(self.__class__, "_setup_error", None):
                err = self.__class__._setup_error
                print(f"[SKIP] SetupClass failed: {err}")
                self.skipTest(f"SetupClass failed: {err}")
 
           
            print(f"[setUp] {self.id().split('.')[-1]}")
            self._ensure_das_ready(timeout=45)

            if not self._device_healthcheck():
                self._reconnect_device()

        @classmethod
        def _connect_device_robust_cls(cls):
            try:
                cls.tester.device.connect()
            except Exception as ex:
                if is_dut_response_timeout(ex):
                    recover_dut_after_reset(cls, ex)
                    return
                print(f"⚠ device connect failed, recreating device: {ex}")
                config_root = os.environ.get("TEST_CONF_DIR")
                if not config_root:
                    raise RuntimeError("Missing TEST_CONF_DIR")
                cls.tester._create_new_device()
                cls.tester._set_up_device(config_root)
                cls.tester._set_up_walker()
                rebind_recovered_device(cls)

        @classmethod
        def pyro_lock_begin(cls,model='UNKNOWN'):
            cls.tester.das.digital_out[6] = 1
            if model in PYRO_MODEL:
                #print("!!!zaklep vrat!!!loc")
                for repeat in range(10):
                    #print(self.tester.das.digital_in[0:5])
                    if cls.tester.das.digital_in[18] == True:
                        print("pyro lock door")
                        cls.tester.das.digital_out[7] = 1
                        sleep(2)
                        cls.tester.das.digital_out[7] = 0
                        break
                    sleep(1)
            else:
                cls.tester.das.digital_out[6] = 1  # door close
                sleep(2)
        
        @classmethod
        def device_off_begin(cls):
            # turn off device
            # device stay in standby mode
            model = 'UNKNOWN'  # must exist for later use when an error branch runs
            try:
                cls.tester.das.set_digital_pot([1,0],100)
                cls.tester.das.set_digital_pot([1,1,2,3],0)
                cls.tester.das.set_digital_pot([2,0],100)
                cls.tester.das.set_digital_pot([2,1,2,3],0)
                cls.tester.das.main = 0
                sleep(3)
                cls.tester.das.main = 1
                cls.tester.das.digital_out[4] = 0 # meat
                cls.tester.das.digital_out[5] = 1 # tank read
                cls.tester.das.digital_out[6] = 0 # door
                cls.tester.das.digital_out[7] = 0 # lock
                sleep(10)
                model = cls.tester.device.Model(cls.tester.device.info.model).name
                cls.tester.device.button[0].push()
                icon_state = cls.tester.device.icon[7].grab()
                if icon_state in ([], 0):  # no LED lit: the oven did not wake up
                    cls.tester.device.disconnect()
                    sleep(2)
                    cls.tester.device.connect()
                    cls.tester.device.button[0].push()
                cls.tester.device.button[0].push()
                if model == 'UNKNOWN':
                    cls.tester.device.disconnect()
                    sleep(1)
                    cls.tester.device.connect()
                    model = cls.tester.device.Model(cls.tester.device.info.model).name
                cls.pyro_lock_begin(model)
                
            except RuntimeError:
                cls.tester.device.disconnect()
                cls.tester.das.disconnect()
                sleep(1)
                cls.tester.das.connect()
                sleep(1)
                cls.tester.das.main = 0
                sleep(3)
                cls.tester.das.main = 1
                sleep(5)
                cls._connect_device_robust_cls()
                cls.pyro_lock_begin()
                sleep(1)
                    
            except Exception as Ex:
                cls.tester.device.disconnect()
                cls.tester.das.disconnect()
                sleep(2)
                cls.tester.das.connect()
                cls.tester.das.main = 0
                sleep(3)
                cls.tester.das.main = 1
                sleep(5)
                cls._connect_device_robust_cls()
                cls.pyro_lock_begin()
                sleep(1)
            print(model)
            #im = self.grab_image()
            #self.copyIm = im.copy()
            #self.compare_text(f'Clock error not detected !!!',im,'12:00')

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
            documentation_read,
            program_name="",
            temp_unit="",
            report_create=0,
            language='EN',
            compare_number = False,
        ):
            SYMBOL = report_create * "-"
            #im = self.grab_image(set_exposure=-5)
            #self.saveImage(im,"image_error",documentation_read)
            read_doc= self.clean_string(documentation_read)
            text_EN= program_name.replace('\n',' ')
            read_failed = False
            read_detail = ""
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {read_doc} {text_EN} {temp_unit}{SYMBOL}"
            ):  # check text
                def compare(image):
                    self.hibrid_easyOcr_display_text(
                        image,
                        documentation_read,
                        DEFAULT_TEXT_COMPARATOR,
                        language,
                        threshold=0.90,
                        compare_number=compare_number,
                    )
                try:
                    try:
                        compare(im_read)
                    except (ReaderError, self.failureException):
                        # a text too bright or too dark: other exposures first, an error only when none reads it right
                        if not read_right_with_other_exposure(self, im_read, compare):
                            raise
                except ReaderError as ex:
                    read_failed = True
                    read_detail = str(ex)
                    print(f"[READ FAIL] {text_name}: reader error: {str(ex)[:200]!r}")
                    if isinstance(im_read, MatrixDisplay):
                        im = im_read
                    elif isinstance(im_read, LedDisplayBase):
                        im = im_read.image
                    else:
                        raise TypeError("Invalid display type")
                    self.fail(str(ex) + "\n" + numpy_array2html_image(im))
                except self.failureException as ex:
                    # TEXT MISMATCH from hibrid_easyOcr_display_text is not a ReaderError
                    read_failed = True
                    read_detail = str(ex)
                    print(f"[READ FAIL] {text_name}: {str(ex).replace(chr(10), '')[:200]!r}")
                    raise
            # outside subTest, it would swallow the exception
            self._count_ocr_read(read_failed, f"{text_name} {read_doc}", read_detail, im_read)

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
        
        def compare_icon(
            self,
            text_name,
            icon_read,
            documentation_read,
            program_name="",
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
        
        def set_languages(self,lang):
            #auto change language
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            # manual change language
            #self.standby_mode()
            """
            self.tester.device.button[0].push()
            self.tester.device.button[6].push()
            self.tester.device.button[16].push()
            self.tester.device.button[2].push(3)
            for _ in range(len(languages)+1):
                im = self.grab_image(set_exposure=-5)
                #print(self.get_text(self.crop_image(im, ["display", "languages"])))
                if self.get_text(self.crop_image(im, ["display", "languages"])) == 'ENGLISH':
                    print('correct FIND LANGUAGE')
                    break
                else:
                    self.tester.device.button[7].push()
            self.tester.device.button[7].push(languages.index(lang))
            self.tester.device.button[0].push()
            """
        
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
        
        def set_temp_meat_probe_ntc(self, temp: int):
            self.tester.das.digital_out[0] = 0
            self.tester.das.digital_out[1] = 1
            chipSelect = 3
            file_path = file_by_tag_and_extension(
            DIGITAL_BOX_PATH, "Meat_probe_table_ntc", "txt"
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
              
        def set_temp_meat_probe_pt1000(self, temp: int):
            self.tester.das.digital_out[0] = 1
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
            self.tester.das.digital_out[6] = 1
            sleep(4)
            self.tester.das.digital_out[6] = 0

        def close_door(self):
            self.tester.das.digital_out[6] = 0
            sleep(4)
            self.tester.das.digital_out[6] = 1

        def pyro_lock(self,model='UNKNOWN'):
            self.tester.das.digital_out[6] = 1
            if model in PYRO_MODEL:
                #print("!!!zaklep vrat!!!loc")
                for repeat in range(10):
                    #print(self.tester.das.digital_in[0:5])
                    if self.tester.das.digital_in[18] == True:
                        print("pyro lock door")
                        self.tester.das.digital_out[7] = 1
                        sleep(2)
                        self.tester.das.digital_out[7] = 0
                        break
                    sleep(1)
            else:
                self.tester.das.digital_out[6] = 1  # door close
                sleep(1)

        def retry_connection(self, max_retries=3, initial_delay=1):
            """Helper method to safely reconnect with exponential backoff"""
            retry_count = 0
            last_exception = None
            
            while retry_count < max_retries:
                try:
                    print(f'[Retry {retry_count + 1}/{max_retries}] Attempting device connection...')
                    self.tester.device.disconnect()
                    sleep(0.5)
                    self.tester.device.connect()
                    print('[INFO] Device reconnected successfully')
                    return True
                except (ConnectionRefusedError, ConnectionResetError, ConnectionError) as ex:
                    retry_count += 1
                    last_exception = ex
                    print(f'[WARNING] Connection error ({ex.__class__.__name__}) on attempt {retry_count}/{max_retries}')
                    
                    if retry_count < max_retries:
                        wait_time = initial_delay * retry_count
                        print(f'[INFO] Waiting {wait_time}s before retry...')
                        sleep(wait_time)
            
            print(f'[ERROR] Failed to reconnect after {max_retries} attempts')
            return False

        def standby_mode(self, allow_recovery=True):
            self.tester.device.UI_unlock()
            self.set_temp_PT1000(25)
            self.tester.device.button[0].push()
            sleep(1)
            # standby is checked by the clock on the display
            if self.clock_on_display(max_attempts=3 if allow_recovery else 6):
                self.tester.das.digital_out[6] = 1  # door closed
                print("[standby_mode] door output set to closed")
                return
            if not allow_recovery:
                raise RuntimeError("Standby clock not detected after device recovery")
            print("[standby_mode] clock not detected -> restart das_service and dut_service")
            try:
                reset_das_and_dut_services(self)
            except Exception as ex:
                print(f"[ERROR] restart of das_service and dut_service failed: {ex}")
                self.tester.device.disconnect()
                self.tester.das.disconnect()
                sleep(1)
                if not self.retry_connection(max_retries=3, initial_delay=1):
                    self.recover_dut_services()
                self.tester.das.connect()
                sleep(1)
            self.device_off(power_cycle=True)
            sleep(15)  # let the UI finish booting before the clock is read
            self.standby_mode(allow_recovery=False)
            print('device reset connection')
        
        def device_reconnect(self,device_G800=False):
            for repeat in range(5):
                self.tester.device.button[0].push()
                sleep(1)
                if not device_G800:
                    #print('device_G800')
                    icon_state = self.tester.device.icon[7].grab()
                    if icon_state in ([], 0):
                        self.device_off(power_cycle=True)
                        self.meat_probe_activate()
                        break
                elif self.tester.device.icon[5].grab() in ([], 0):
                    #print('not correct')
                    self.device_off(power_cycle=True)
                    self.meat_probe_activate()
                    break
                self.tester.device.button[0].push()
        
        def _reset_digital_box(self):
            # what a power cycle resets in the simulator, without the power cycle (standby_mode closes the door)
            self.tester.das.set_digital_pot([1,0],83) # 27C
            self.tester.das.set_digital_pot([1,1,2,3],0)
            self.tester.das.set_digital_pot([2,0],100)
            self.tester.das.set_digital_pot([2,1,2,3],0)
            self.tester.das.digital_out[4] = 0 # meat
            self.tester.das.digital_out[5] = 1 # tank read
            self.tester.das.digital_out[7] = 0 # lock

        def device_off(self, power_cycle=False):
            # device stay in standby mode
            if not power_cycle:
                # the digital box is not switched off between tests: standby_mode does it only when the clock is not found
                self._reset_digital_box()
                self.standby_mode()
                return
            model = 'UNKNOWN'  # must exist for later use when an error branch runs
            print("[device_off] power cycle via DAS main")
            try:
                self.tester.das.set_digital_pot([1,0],83) # 27C
                self.tester.das.set_digital_pot([1,1,2,3],0)
                self.tester.das.set_digital_pot([2,0],100)
                self.tester.das.set_digital_pot([2,1,2,3],0)
                self.tester.das.main = 0
                sleep(3)
                self.tester.das.main = 1
                self.tester.das.digital_out[4] = 0 # meat
                self.tester.das.digital_out[5] = 1 # tank read
                self.tester.das.digital_out[6] = 0 # door
                self.tester.das.digital_out[7] = 0 # lock
                sleep(10)
                model = self.tester.device.Model(self.tester.device.info.model).name
                self.tester.device.button[0].push()
                self.tester.device.button[1].push()
                sleep(1)
                icon_state = self.tester.device.icon[7].grab()
                if icon_state in ([], 0):
                    #im = self.grab_image()
                    #self.compare_text(f'Error button not detect',im,'error button')
                    #self.tester.device.button[4].push()
                    self.tester.device.disconnect()
                    sleep(2)
                    self.tester.device.connect()
                    self.tester.device.button[0].push()
                self.tester.device.button[0].push()
                if model == 'UNKNOWN':
                    self.tester.device.disconnect()
                    sleep(1)
                    self.tester.device.connect()
                    model = self.tester.device.Model(self.tester.device.info.model).name
                self.pyro_lock(model)
            except RuntimeError as ex:
                print(f"[device_off] RuntimeError -> device+DAS disconnect and reconnect: {ex!r}")
                #im = self.grab_image()
                #self.compare_text(f'Error detected RuntimeError {Ex}',im,'error')
                self.tester.device.disconnect()
                self.tester.das.disconnect()
                sleep(1)
                self.tester.das.connect()
                sleep(1)
                self.tester.das.main = 0
                sleep(3)
                self.tester.das.main = 1
                sleep(5)
                self._connect_device_robust()
                self.pyro_lock()
                sleep(1)
                    
            except Exception as Ex:
                print(f"[device_off] {Ex.__class__.__name__} -> device+DAS disconnect and reconnect: {Ex!r}")
                im = self.grab_image()
                self.compare_text(f'Error detected Exception {Ex}',im,'error')
                self.tester.device.disconnect()
                self.tester.das.disconnect()
                sleep(2)
                self.tester.das.connect()
                self.tester.das.main = 0
                sleep(3)
                self.tester.das.main = 1
                sleep(5)
                self._connect_device_robust()
                self.pyro_lock(model)
                sleep(1)
            #print(model)
            #im = self.grab_image()
            #self.copyIm = im.copy()
            #self.compare_text(f'Clock error not detected !!!',im,'12:00')

        def auto_menu(self,device_G800=False):
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree  
            print("[auto_menu] walk to strMainAuto")
            [self.w.walk(node)for  node in self.tester.doc.menu_tree['Standby',0].children if 'strMainAuto' in node.name]
            self.tester.device.button[16].push(encoder=device_G800)
            sleep(1)
            print(f"[auto_menu] done, icon[7]={self.tester.device.icon[7].grab()!r}")
        
        def microwave_menu(self,device_G800=False):
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree  
            [self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainMW']]
            self.tester.device.button[16].push(encoder=device_G800)
            sleep(1)
        
        def change_lang(self,device_G800=False):
            self.tester.device.button[0].push()
            self.tester.device.button[1].push()
            self.tester.device.button[6].push()
            self.tester.device.button[16].push(encoder=device_G800)
            self.tester.device.button[2].push()
            self.tester.device.button[7].push(encoder=device_G800)
            sleep(1)
            self.tester.device.button[0].push()
        
        def crop_image(self,im,view_image:list): 
            # im --> image array
            # view_image --> check view file
            ROI = self.tester.doc.views.view[view_image[0]][view_image[1]]
            #x1 =ROI.x[0]
            #x2 =ROI.height
            #y1 =ROI.y[0]
            #y2 =ROI.width
            #return im[y1:y2, x1:x2]
            x1 =ROI.x[0]
            x2 =ROI.width
            y1 =ROI.y[0]
            y2 =ROI.height
            #print(x1,x2,y1,y2)
            return im[y1:y2, x1:x2]
        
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
        
        def camera_connect(self):
            self.camera = cv2.VideoCapture(self.cameraIndex,cv2.CAP_DSHOW)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
            self.camera.set(cv2.CAP_PROP_AUTOFOCUS,0)
            self.camera.set(cv2.CAP_PROP_BUFFERSIZE,1)
            #self.camera.set(cv2.CAP_PROP_EXPOSURE, -1.5)
            return self.camera
        
        def grab_image(self,set_exposure=-5):
            if CAMERA_ENABLE == 1:
                for attempt in range(3):
                    if self.DEFAULT_EXPOSURE != set_exposure:
                        self.camera.set(cv2.CAP_PROP_EXPOSURE, set_exposure)
                        self.DEFAULT_EXPOSURE = set_exposure
                        reads = 5
                    else:
                        reads = 3
                    for _ in range(reads):
                        response, im = self.camera.read()
                    if response and im is not None:
                        if type.name =='G800':
                            display_config = [[587, 386], [1319, 379], [1322, 663], [584, 669]]
                        elif type.name =='H800' or type.name =='A800':
                            display_config = [[598, 441], [1328, 430], [1333, 713], [601, 724]]
                        return self.transform_image(im,display_config,320,124)
                    print(f"[CAMERA] local camera returned no image ({attempt + 1}/3)")
                    if attempt == 2:
                        break
                    self.camera.release()
                    self.camera = self.camera_connect()
                    self.DEFAULT_EXPOSURE = None
                raise RuntimeError("Local camera capture failed after 3 attempts")
            else:
                sleep(0.2)
                return grab_display_image(self.tester, set_exposure)
            
        def grab_image_and_compare(self,report_name=str,image_area=[],read_text_doc=str,program_name=str,lang=str,device_G800=False,activate=True)-> None:
            if activate:
                if image_area[1] =='body':
                    set_exposure=-6
                else:
                    if not device_G800:
                        set_exposure=-5
                    else:
                        if image_area[1] =='text':
                            set_exposure=-5
                        else:
                            set_exposure= -3
                im = self.grab_image(set_exposure)
                #self.saveImage(im,f'error_{program_name}_{lang}')
                #print('exp',set_exposure,image_area)
                self.compare_text(report_name,self.crop_image(im,image_area),read_text_doc,program_name,lang,language=lang)
        
        def walk_recipes(self,node,nodeData,lang='EN',grab_activate=True,device_G800=False):
            word_to_find = "/"
            indices = [i for i in range(len(node)) if node.startswith(word_to_find, i)]
            if nodeData.name[0] == 'G' and type.name =='A800':
                read_text_doc =nodeData.data.tts["text"][lang].upper()
            else:
                read_text_doc =nodeData.data.tts["text"][lang]
                
            count_len_3 = len([i for i, x in enumerate(self.count_len) if x == 3])
            self.count_len.append(len(indices))
            if len(indices) == 3 and count_len_3 != 0:
                self.tester.device.button[10].push()
                self.tester.device.button[7].push(encoder=device_G800)
                self.first_in = 0

            if len(indices) == 3:
                #self.image.set(cv2.CAP_PROP_EXPOSURE, -2.5)
                self.grab_image_and_compare(f'Read recipes node body {nodeData.name}',['auto_menu','body'],read_text_doc,nodeData.data.tts["text"]['EN'],lang,device_G800,grab_activate)
                self.tester.device.button[16].push(encoder=device_G800)

            elif len(indices) == 4:
                #self.image.set(cv2.CAP_PROP_EXPOSURE, -1.5)
                #headNode = nodeData
                if self.first_in != 0:
                    self.tester.device.button[3].push()
                self.grab_image_and_compare(f'Read recipes node head {nodeData.name}',['auto_menu','head'],read_text_doc,nodeData.data.tts["text"]['EN'],lang,device_G800,grab_activate)
            
            elif len(indices) == 5:
                self.first_in = 1
                #self.image.set(cv2.CAP_PROP_EXPOSURE, -1.5)
                self.grab_image_and_compare(f'Read recipes node text {nodeData.name}',['auto_menu','text'],read_text_doc,nodeData.data.tts["text"]['EN'],lang,device_G800,grab_activate)
                self.tester.device.button[7].push(encoder=device_G800)
        
        def walkRunning(self,node,nodeData,system_heaters,SetLevel='normal',language_check=True,heater_system=False,device_G800=False):
            word_to_find = "/"
            indices = [i for i in range(len(node)) if node.startswith(word_to_find, i)]   
            read_text_doc =nodeData.data.tts["text"]['EN']
            count_len_3 = len([i for i, x in enumerate(self.count_len_running) if x == 3])
            self.count_len_running.append(len(indices))
            if len(indices) == 3 and count_len_3 != 0:
                self.tester.device.button[10].push()
                self.tester.device.button[7].push(encoder=device_G800)
                self.first_in_run = 0
        
            if len(indices) == 3:
                self.tester.device.button[16].push(encoder=device_G800)
            elif len(indices) == 4:
                if self.first_in_run != 0:
                    self.tester.device.button[3].push()
            elif len(indices) == 5:
                self.first_in_run = 1
                sleep(1)
                try:
                    self.tester.doc.dish_parameters(SetLevel)[nodeData.name]
                    self.tester.device.button[16].push(encoder=device_G800) # ok
                    if device_G800: # if device is G800 use encoder to change intensity
                        if SetLevel == 'minus':
                            self.rotate_left(3)
                        elif SetLevel == 'plus':
                            self.rotate_right(3)
                    else:
                        if SetLevel == 'minus':
                            self.tester.device.button[11].push(2) # change level
                        elif SetLevel == 'plus':
                            self.tester.device.button[12].push(2) # change level
                    ProgName = nodeData.data.tts["text"]['EN']
                    sleep(1)
                    try:
                        if not heater_system:
                            self.text_name(f'Check pre running and running mode {nodeData.name} {read_text_doc}',report_create=5)
                            self.check_pre_running_parameters(nodeData,SetLevel,language_check,device_G800)
                            self.tester.device.button[17].push() # start
                            sleep(2)
                            self.tester.device.button[16].push(encoder=device_G800) # ok
                            self.tester.das.set_pwm2 = (20,50)
                            self.tester.das.set_pwm1 = (20,50)
                            sleep(15)
                            self.check_running_parameters(nodeData,SetLevel,language_check)
                        if  self.tester.doc.dish_parameters(SetLevel)[nodeData.name][7] == 'P':   # preheat is on
                            self.check_all_heaters(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][5], system_heaters) # check preheat heaters
                            if not device_G800:
                                #self.compare_icon('Preheat ON',self.tester.device.icon[17].grab(),7)
                                sleep(1)
                                self.tester.device.button[20].push() # preheat
                                sleep(1)
                            else:
                                self.tester.device.button[6].push() # preheat
                            self.check_all_heaters(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][5], system_heaters) # check system heaters
                            #self.compare_icon('Preheat OFF',self.tester.device.icon[17].grab(),0)
                            
                        else:
                            if self.tester.doc.dish_parameters(SetLevel)[nodeData.name][5] != 'OFF':
                                self.check_all_heaters(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][5], system_heaters) # check system heaters
                                #if not device_G800:
                                    #self.compare_icon('Preheat OFF',self.tester.device.icon[17].grab(),0)
                            else: # if microwave
                                self.check_all_heaters(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][5], system_heaters) # check system heaters
                                #if not device_G800:
                                    #self.compare_icon('Preheat OFF',self.tester.device.icon[17].grab(),0)
                        self.tester.device.button[17].push() # stop
                        sleep(1)
                        self.tester.das.set_pwm2 = (0,50)
                        self.tester.das.set_pwm1 = (0,50)
                        self.tester.device.button[16].push(encoder=device_G800) # ok
                        self.tester.device.button[10].push() # back
                        if self.tester.device.icon[21].grab()== 7: # if icon back is on
                            self.tester.device.button[7].push(encoder=device_G800)
                        else:
                            self.find_auto_menu(node)
                        
                    except KeyError as ex:
                        #print('1',ex)
                        self.text_name(f'Node does not have these level-->skip1 {nodeData.name} {read_text_doc}',report_create=20)
                        self.tester.device.button[10].push() # BACK
                        self.tester.device.button[7].push(encoder=device_G800) # start
                
                except ConnectionResetError:
                    print('connection reset')
                    self.find_auto_menu(node)
                
                except (ConnectionRefusedError, ConnectionError) as ex:
                    print(f'Connection refused/error: {ex.__class__.__name__}')
                    self.find_auto_menu(node)
                
                except KeyError as ex:
                    #print('2',ex)
                    self.text_name(f'Node does not have these level--skip2 {nodeData.name} {read_text_doc}',report_create=20)
                    self.tester.device.button[7].push(encoder=device_G800) # start
        
        def find_auto_menu(self,node):
            max_retries = 3
            retry_count = 0
            last_exception = None
            
            while retry_count < max_retries:
                try:
                    self.tester.device.disconnect()
                    sleep(0.5)
                    self.tester.device.connect()
                    self.tester.device.button[0].push()
                    self.standby_mode()
                    self.count_len = []
                    self.first_in = 0
                    self.auto_menu()
                    sleep(1)
                    for index,nodeFind in enumerate(self.tester.doc.menu_tree['strMainAuto',1]):
                        self.walk_recipes(str(nodeFind),nodeFind,grab_activate=False)
                        if str(nodeFind) == node:
                            break
                    return
                except (ConnectionRefusedError, ConnectionResetError, ConnectionError) as ex:
                    retry_count += 1
                    last_exception = ex
                    print(f'Connection error (attempt {retry_count}/{max_retries}): {ex.__class__.__name__}')
                    if retry_count < max_retries:
                        sleep(1 + retry_count)
                    else:
                        print(f'Failed to connect after {max_retries} attempts')
                        self.text_name(f'Connection failed after {max_retries} attempts: {last_exception.__class__.__name__}', report_create=20)
                        raise
        
        def check_pre_running_parameters(self,nodeData,SetLevel,language_check,device_G800):
            self.set_temp_PT1000(25)
            if language_check:
                for lang in self.tester.doc.languages:
                    self.set_languages(lang)
                    read_text_doc = nodeData.data.tts["text"][lang]
                    read_text_doc_EN = nodeData.data.tts["text"]['EN']
                    try:
                        try:
                            intensity =self.tester.doc.translation_table[f"str{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][10]}"][lang]
                            intensity_EN =self.tester.doc.translation_table[f"str{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][10]}"]['EN']
                        except IndexError as indE:
                            intensity =''
                            intensity_EN = ''
                            print(nodeData.name,indE)
                        TryLevel = self.tester.doc.translation_table['strTrayLevel'][lang] + ' ' + self.tester.doc.dish_parameters(SetLevel)[nodeData.name][4]
                        TryLevel_EN = self.tester.doc.translation_table['strTrayLevel']['EN'] + ' ' + self.tester.doc.dish_parameters(SetLevel)[nodeData.name][4]
                    
                        im = self.grab_image(set_exposure=-5)
                        if type.name =='A800':
                            area_text = 'text_up_auto'
                        else:
                            area_text = 'text_up'
                        self.compare_text(f'Pre_running text upper {nodeData.name}',self.crop_image(im,['pre_running_menu',area_text]),read_text_doc,read_text_doc_EN,lang,language=lang)
                        im = self.grab_image(set_exposure=-4) # change 0
                        self.compare_text(f'Pre_running text level {nodeData.name}',self.crop_image(im,['pre_running_menu','text_low']),TryLevel,TryLevel_EN,lang,language=lang)
                        if self.auto_programs_intensity(nodeData) != 1:
                            self.compare_text(f'Pre_running intensity {nodeData.name}',self.crop_image(im,['pre_running_menu','intensity']),intensity,intensity_EN,lang,language=lang)
                        else:
                            if lang == 'EN':
                                self.compare_text(f'Pre_running intensity empty {nodeData.name}',self.crop_image(im,['pre_running_menu','intensity_empty']),'','empty',lang,language='EN')
                    except IndexError:
                        im = self.grab_image(set_exposure=-5)
                        self.compare_text(f'Pre_running intensity empty {nodeData.name}',self.crop_image(im,['pre_running_menu','intensity_empty']),'','empty',lang,language='EN') 
                    """ skip check info text
                    ### check information text
                    self.tester.device.button[4].push()
                    #sleep(0.5)
                    info_EN = self.tester.doc.translation_table['strInfo']['EN']
                    InfoText_EN =self.tester.doc.translation_table[f'{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][3]}']['EN']
                    #print(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][3])
                    if device_G800:
                        im = self.grab_image(set_exposure=-4)
                        view_display = self.crop_image(im,['pre_running_menu','information'])
                        self.compare_text(f'Read info node strInfo {nodeData.name}',view_display,self.tester.doc.translation_table['strInfo'][lang],info_EN,lang,language=lang)
                    else:
                        im = self.grab_image(set_exposure=-5)
                        view_display= self.crop_image(im,['auto_menu','head'])
                        self.compare_text(f'Read info node strInfo {nodeData.name}',view_display,self.tester.doc.translation_table['strInfo'][lang],info_EN,lang,language=lang)
                    im = self.grab_image(set_exposure=-5) # = 0
                    self.compare_text(f'Read info text {self.tester.doc.dish_parameters(SetLevel)[nodeData.name][3]} {nodeData.name} ',self.crop_image(im,['info','text']),self.tester.doc.translation_table[f'{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][3]}'][lang],InfoText_EN,lang,language=lang)
                    self.tester.device.button[10].push()
                    #sleep(0.5)
                    """      
            im = self.grab_image(set_exposure=-5)
            #model =  self.tester.device.Model(self.tester.device.info.model).name
            #self.saveImage(im,f'error_{nodeData.name}_{model}')
            self.compare_text(f'Pre_running time {nodeData.name}',self.crop_image(im,['pre_running_menu','time']),'0'+ self.tester.doc.dish_parameters(SetLevel)[nodeData.name][9],compare_number=True)
            if self.tester.doc.dish_parameters('normal')[nodeData.name][1]=='1cm_intensity':
                self.compare_text(f'Pre_running weight 1 {nodeData.name}',self.crop_image(im,['pre_running_menu','weight']),str(int(float(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2]))),compare_number=True)
            elif self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2] != '':
                weight = self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2]
                if float(weight).is_integer():
                    unit = self.tester.doc.dish_parameters(SetLevel)[nodeData.name][1]
                    weight = recipe_display_weight(str(int(float(weight))), unit)
                self.compare_text(f'Pre_running weight 2 {nodeData.name}',self.crop_image(im,['pre_running_menu','weight']),weight,compare_number=True)
            else:
                self.compare_text(f'Pre_running weight empty {nodeData.name}',self.crop_image(im,['pre_running_menu','weight']),'')
        
        def check_running_parameters(self,nodeData,SetLevel,language_check=True):
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
            im = self.grab_image(set_exposure=-5)
            running_time = recipe_running_time(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][9])
            self.compare_text(f'Running time {nodeData.name}',self.crop_image(im,['running_menu','time']),running_time,compare_number=True)
            if self.tester.doc.dish_parameters(SetLevel)[nodeData.name][5] != 'OFF':
                try:
                    if int(float(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][6])) >= 100:
                        self.compare_text(f'Running temp {nodeData.name}',self.crop_image(im,['running_menu','temp']),str(int(float(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][6]))),compare_number=True)
                    else:
                        self.compare_text(f'Running temp {nodeData.name}',self.crop_image(im,['running_menu','temp_min']),str(int(float(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][6]))),compare_number=True)
                except ValueError:
                    if str(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][6]) in ['L1','L2','L3']:
                        self.compare_text(f'Running temp {nodeData.name}',self.crop_image(im,['running_menu','intensity']),self.tester.doc.translation_table[f'strLOW']['EN'])#strLOW
                    else:
                        self.compare_text(f'Running temp {nodeData.name}',self.crop_image(im,['running_menu','temp']),str(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][6]),compare_number=True)
            else:
                self.compare_text(f'Running power microwave {nodeData.name}',self.crop_image(im,['running_menu','power_max']),str(int(float(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][8]))),compare_number=True)
                self.tester.device.button[15].push(10)
            if language_check:
                for lang in self.tester.doc.languages:   
                    self.set_languages(lang)
                    read_text_doc =nodeData.data.tts["text"][lang]
                    read_text_doc_EN =nodeData.data.tts["text"]['EN']
                    try:
                        unit = self.tester.doc.dish_parameters(SetLevel)[nodeData.name][1]
                        if unit == "1cm_intensity" or unit == "1cm_browning":
                            weight = str(int(float(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2])))
                            unit = 'cm'
                        else:
                            weight = self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2]
                            unit = 'kg'
                    except ValueError:
                        weight =''
                        unit =''
                    im = self.grab_image(set_exposure=-5)
                    LOW_text_EN = self.tester.doc.translation_table[f'strLOW']['EN']
                    LOW_text = self.tester.doc.translation_table[f'strLOW'][lang]
                    if str(self.tester.doc.dish_parameters(SetLevel)[nodeData.name][6]) == 'L3':
                        self.compare_text(f'Running temp {nodeData.name}',self.crop_image(im,['running_menu','intensity']),LOW_text,LOW_text_EN,language=lang)#strLOW
                    if self.auto_programs_intensity(nodeData) != 1:
                        if self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2] =='':
                            try:
                                Intensity = self.tester.doc.translation_table[f"str{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][10]}"][lang]
                                Intensity_EN = self.tester.doc.translation_table[f'str{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][10]}']['EN']
                            except IndexError as indE:
                                Intensity =''
                                Intensity_EN = ''
                                print(nodeData.name,indE)
                            self.compare_text(f'Running text upper {nodeData.name}',self.crop_image(im,['running_menu','text_up']),read_text_doc,read_text_doc_EN,lang,language=lang)
                            self.compare_text(f'Running text lower {nodeData.name}',self.crop_image(im,['running_menu','text_low']),Intensity,Intensity_EN,lang,language=lang)
                        else:
                            try:
                                Intensity = self.tester.doc.translation_table[f"str{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][10]}"][lang]  + ', ' + self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2] + unit
                                Intensity_EN = self.tester.doc.translation_table[f"str{self.tester.doc.dish_parameters(SetLevel)[nodeData.name][10]}"]['EN']  + ', ' + self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2] + unit
                            except IndexError as indE:
                                Intensity =''
                                Intensity_EN = ''
                                print(nodeData.name,indE)
                            self.compare_text(f'Running text upper {nodeData.name}',self.crop_image(im,['running_menu','text_up']),read_text_doc,read_text_doc_EN,lang,language=lang)
                            self.compare_text(f'Running text lower {nodeData.name}',self.crop_image(im,['running_menu','text_low']),Intensity,Intensity_EN,lang,language=lang)
                    else:
                        if self.tester.doc.dish_parameters(SetLevel)[nodeData.name][2] =='':
                            Intensity = ''
                            Intensity_EN = 'empty'
                            self.compare_text(f'Running text upper {nodeData.name}',self.crop_image(im,['running_menu','text_up']),read_text_doc,read_text_doc_EN,lang,language=lang)
                            self.compare_text(f'Running text lower {nodeData.name}',self.crop_image(im,['running_menu','text_low']),Intensity,Intensity_EN,lang,language='EN')
                        else:
                            Intensity = weight + unit
                            Intensity_EN = weight + unit
                            self.compare_text(f'Running text upper {nodeData.name}',self.crop_image(im,['running_menu','text_up']),read_text_doc,read_text_doc_EN,lang,language=lang)
                            self.compare_text(f'Running text lower {nodeData.name}',self.crop_image(im,['running_menu','text_low']),Intensity,Intensity_EN,lang,language='EN')
                                        
        def auto_programs_intensity(self,nodeData):
            all_intensity = ['','minus','normal','plus']
            list_int = []
            for intensity in all_intensity:
                try:
                    if self.tester.doc.dish_parameters(intensity)[nodeData.name][9] != '':
                        list_int.append(self.tester.doc.dish_parameters(intensity)[nodeData.name][9])
                except KeyError:
                    continue
            return len(list_int)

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
            self.tester.das.digital_out[6] = 1 # door
            self.tester.das.digital_out[4] = 0 # meat probe
            sleep(2)
            self.tester.das.digital_out[6] = 0 # door
            sleep(3)
            self.tester.das.digital_out[4] = 1 # meat probe 
            sleep(3)
            self.tester.das.digital_out[6] = 1 # door
        
        def meat_probe_deactivate(self):
            self.tester.das.digital_out[6] = 1 # door
            self.tester.das.digital_out[4] = 0 # meat probe
            sleep(2)
            self.tester.das.digital_out[6] = 0 # door
            sleep(3)
            self.tester.das.digital_out[4] = 0 # meat probe
            sleep(3)
            self.tester.das.digital_out[6] = 1 # door
        
        def ensure_clock_24h(self, toggle, expected, language, set_exposure=-5):
            """The clock can start as 12h or 24h: when the first read is not the expected 24h text the clock is
            switched once and read again. Nothing is reported here, the comparison that follows reports it
            when the second read is wrong as well."""
            im = self.grab_image(set_exposure=set_exposure)
            try:
                self.hibrid_easyOcr_display_text(
                    self.crop_image(im, ['settings_menu', 'clock']), expected, DEFAULT_TEXT_COMPARATOR,
                    language, threshold=0.90,
                )
                return im
            except (ReaderError, self.failureException):
                toggle()
                sleep(1)
                return self.grab_image(set_exposure=set_exposure)

        def set_temperature(self,set_value:str,node='empty',device_G800=False):
            im = self.grab_image(set_exposure=-5)
            temp_read = self.get_text(self.crop_image(im,['manual_menu','temp_begin']),'EN')
            try:
                if not device_G800:
                    if int(temp_read) > int(set_value):  
                        self.tester.device.button[6].push(int(abs((int(temp_read)-int(set_value)) / 5)))
                    else:
                        self.tester.device.button[7].push(int(abs((int(temp_read)-int(set_value)) / 5)))
                else:
                    if int(temp_read) > int(set_value):
                        self.tester.device.encoder[0].rotate(1) 
                        self.rotate_left(int(abs((int(temp_read)-int(set_value)) / 5)))
                    else:
                        self.tester.device.encoder[0].rotate(1)
                        self.rotate_right(int(abs((int(temp_read)-int(set_value)) / 5)))
            except ValueError:
                print('!!! Not read temp correctly !!!',node)

        def digital_box_heaters_H800(self):  # get the program temperature from excel
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
            )
            wb = xlrd.open_workbook(file_path)
            ws = wb.sheet_by_index(sheet_by_tag(wb, 'H800'))
            get_parameters = tabular_sheet_to_dict(ws)
            return get_parameters

        def digital_box_heaters_G800(self):  # get the program temperature from excel
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
            )
            wb = xlrd.open_workbook(file_path)
            ws = wb.sheet_by_index(sheet_by_tag(wb, 'G800'))
            get_parameters = tabular_sheet_to_dict(ws)
            return get_parameters

        def digital_box_heaters_A800(self):  # get the program temperature from excel
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
            )
            wb = xlrd.open_workbook(file_path)
            ws = wb.sheet_by_index(sheet_by_tag(wb, 'A800'))
            get_parameters = tabular_sheet_to_dict(ws)
            return get_parameters

        def set_up_demo_mode(self,device_G800=False):
            self.tester.das.main = 0
            sleep(3)
            self.tester.das.main = 1
            self.tester.das.digital_out[6] = 0 # door
            sleep(10)
            #t0 = time()
            #t1 = time()
            #print("time: ", t1-t0)
            self.tester.device.button[0].push()
            self.tester.device.button[1].push()
            self.tester.device.button[5].push()
            self.tester.device.button[9].push()  
            self.tester.device.button[0].push()
            self.pyro_lock()
        def find_menu(self, menu,device_G800=False):
            self.standby_mode()
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree  
            [self.w.walk(node)for  node in self.tester.doc.menu_tree['Standby',0].children if menu in node.name]
            self.tester.device.button[16].push(encoder=device_G800)
            sleep(1)

        def walk_auto_menu(self, menu1, menu2, food,device_G800=False):
            self.find_menu("strMainAuto")
            for _ in range(menu1):
                self.tester.device.button[7].push(encoder=device_G800)
            self.tester.device.button[16].push(encoder=device_G800)
            for _ in range(menu2):
                self.tester.device.button[7].push(encoder=device_G800)
            self.tester.device.button[16].push(encoder=device_G800)
            for _ in range(food):
                self.tester.device.button[7].push(encoder=device_G800)
                
        def check_all_languages(self, message, nodeName, cropMode=['display','all'], pause=0,set_exposure=-5):
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            for index,lang in enumerate(self.tester.doc.languages):
                if index % 10 == 0:
                    self.tester.device.button[4].push()
                self.set_languages(lang) 
                img = self.grab_image(set_exposure)
                sleep(pause)
                self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        def check_all_languages_step(self, message, nodeName, cropMode=['display','all'], pause=0,set_exposure=-5):
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            for index,lang in enumerate(self.tester.doc.languages):
                if index % 10 == 0:
                    self.tester.device.button[5].push()
                self.set_languages(lang) 
                img = self.grab_image(set_exposure)
                sleep(pause)
                self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        
        def compare_text_production_mode(self, text="prazno", cropMode=['production', 'text']):
            img = self.grab_image(set_exposure=-5)
            text_from_image = self.crop_image(img, cropMode)
            production_mode = self.crop_image(img, ['production', 'head'])
            self.compare_text("Compare text: Produkcijski način", production_mode, "Produkcijski način", language='SL')
            self.compare_text("Compare text:", text_from_image, text, language='SL')

        def replace_on_index(self,text,index,replacement=''):
            return f'{text[:index]}{replacement}{text[index+1:]}'
        
        def find_all_indexes(self, s, ch):
            return [i for i, ltr in enumerate(s) if ltr == ch]
        
        def write_favorite_name(self, text,device_G800=False):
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
                self.tester.device.button[16].push(encoder=device_G800)
                pre = alphabet[char]

        def lock_display(self, state=True,device_G800=False):
            if state:
                self.tester.device.button[4].push()
                self.tester.device.button[2].push()
                self.tester.device.button[16].push(encoder=device_G800)
            else:
                self.tester.device.button[4].push()
                self.tester.device.button[16].push(encoder=device_G800)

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
            heaterON = list(map(int, [x for x in heaterON if x.strip() != ''])) # from 'string' to int list
            correct_relay = [True] * len(heaterON)
            true_relay = [True for x in heaterON if read_relay[x]]
            self.compare_list_icon(main_auto, true_relay, correct_relay, heaterNameOn +" == ON ; "+text)

            # -------- Heaters FALSE
            heaterNameOff =str(system_heaters[main_auto]["NameOFF"])
            heaterOFF = str(system_heaters[main_auto]["heatersOFF"]).replace(".", ",").split(",")
            heaterOFF = list(map(int, [x for x in heaterOFF if x.strip() != ''])) # from 'string' to int list
            correct_relay = [False] * len(heaterOFF)
            false_relay = [False for x in heaterOFF if not read_relay[x]]
            self.compare_list_icon(main_auto, false_relay, correct_relay, heaterNameOff +" == OFF ; "+text)

        """def detect_text(self, image_path):
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "lib\PATH TO JSON "
            client = vision.ImageAnnotatorClient()

            with io.open(image_path, 'rb') as image_file:
                content = image_file.read()

            image = vision.Image(content=content)

            response = client.text_detection(image=image)
            texts = response.text_annotations

            if response.error.message:
                raise Exception(f'{response.error.message}')

            return texts[0].description if texts else ''"""

    return TestBaseBio24
