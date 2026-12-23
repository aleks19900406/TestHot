import os
from os.path import abspath, dirname
from bio25.data import DATA_ROOT, SELECT_EXECUTOR,CAMERA_ENABLE
from bio25 import dc
from bio25 import test_base_factory as bio_base_factory
import cv2
from time import sleep
import re
from tester.helpers.unittest_addons import (
    TestCase,
    create_test_case,
    get_module,
    get_parametrized_methods_array,
    register_module_class,
)
from types import MethodType
#import device
dt = dc.Type.CraftG
SLEEP_BEFORE_GRAB = 0.5
#print('REPORT VERSION:',os.environ["TEST_REPORT_NAME"],os.environ["TEST_DEV"])
############################################# The path to the excel file################
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")
TEST_DIR_NAME = dirname(abspath(__file__))
ROOT = dirname(TEST_DIR_NAME)
DATA = dirname(ROOT)
EXCEL = dirname(DATA)
EXCEL_PATH = os.path.join(EXCEL, "BBT_TESTS", "bio25", dt.name)
PARAMETER_PATH_Craft = os.path.join(
    DATA_ROOT, "function_description"
)
def test_base_factory(
    model: dc.ModelG,
    brand: dc.Brand,
):
    test_base = bio_base_factory(dt, model, brand)

    class TestBaseBio25CraftG(test_base):
        @classmethod
        def setUpClass(cls):
            test_base.setUpClass()
            
        @classmethod
        def tearDownClass(cls):
            print("\n[TEARDOWN] Starting TestBaseBio25 teardown…")
            try:
                # 1) Restore DAS outputs to safe state
                try:
                    cls.tester.das.set_digital_pot([1, 0], 90)   # PT1000 ~ 35°C
                except Exception as e:
                    print("[TEARDOWN WARNING] Failed to set digital pot:", e)

                try:
                    cls.tester.das.digital_out[1] = 1  # tank read
                    cls.tester.das.digital_out[2] = 1  # door
                    cls.tester.das.digital_out[3] = 0  # lock
                except Exception as e:
                    print("[TEARDOWN WARNING] Failed to set digital_out states:", e)
                    
                try:
                    cls.tester.device.device_disconnect()
                except Exception as e:
                    print("[TEARDOWN WARNING] Failed to disconnect device:", e)
                    print("[TEARDOWN] Attempting RPi reset via DAS…")

                    # Hardware reset for recovery
                    #try:
                        #cls.tester.das.main = 0
                        #sleep(5)
                        #cls.tester.das.main = 1
                        #sleep(15)
                    #except Exception as p:
                    #   print("[TEARDOWN CRITICAL] Failed to power‑cycle DAS:", p)

            except Exception as e:
                print("[TEARDOWN ERROR] Unexpected teardown error:", e)

            finally:
                # 3) Always attempt base teardown — safely
                try:
                    test_base.tearDownClass()
                except Exception as e:
                    print("[TEARDOWN BASE ERROR] test_base.tearDownClass failed:", e)

                print("[TEARDOWN] Finished TestBaseBio25 teardown.")

    return TestBaseBio25CraftG
