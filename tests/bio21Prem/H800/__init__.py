import os
from os.path import abspath, dirname
from bio21Prem.data import DATA_ROOT, SELECT_EXECUTOR,CAMERA_ENABLE
from bio21Prem import dc
from bio21Prem import test_base_factory as bio_base_factory
import cv2
from time import sleep
from tester._doc._bio21Prem import Bio21Prem
from lib.menu_tree_patch import install_manual_node_exclusion, install_standby_node
#import device
dt = dc.Type.H800

# the real H800 has the 'Air Fry' main menu behind 'Manual', the specification does not list it
install_standby_node(Bio21Prem, dt.name, "strMainAirFry", "strMainManual", "bio21Prem-H800",
                     remove_extra_node="strSubAirFry")
# the real H800 has the same manual systems in every model (those of MF_PY_PIZZA_60): the specification lists more
# for the other models, the systems 13, 15, 16 and 17 of 'Manual Program'
# 'Bottom heater + Grill' follows 'Fast preheat'
MANUAL_SYSTEMS_NOT_ON_DEVICE = ("SubLargeGrillBottomHeat1", "SubBottomHeatGrillFan1",
                                "SubLargeGrillBottomHeatHotAir1", "SubHotAirGrill1")
for manual_system in MANUAL_SYSTEMS_NOT_ON_DEVICE:
    install_manual_node_exclusion(Bio21Prem, dt.name, f"str{manual_system}")

SLEEP_BEFORE_GRAB = 0.5
############################################# The path to the excel file################
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")

TEST_DIR_NAME = dirname(abspath(__file__))
ROOT = dirname(TEST_DIR_NAME)
DATA = dirname(ROOT)
EXCEL = dirname(DATA)
EXCEL_PATH = os.path.join(EXCEL, "BBT_TESTS", "bio21Prem", dt.name)
PARAMETER_PATH_H800 = os.path.join(
    DATA_ROOT, "function_description", "H800", 
)
def test_base_factory(
    model: dc.Model,
    brand: dc.Brand,
):
    test_base = bio_base_factory(dt, model, brand)

    class TestBaseBio21PremH800(test_base):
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
                    cls.tester.das.set_digital_pot([1,1,2,3],0) # other digital pot set to 0
                except Exception as e:
                    print("[TEARDOWN WARNING] Failed to set digital pot:", e)

                try:
                    cls.tester.das.digital_out[4] = 0 # meat
                    cls.tester.das.digital_out[5] = 1 # tank read
                    cls.tester.das.digital_out[6] = 0 # door
                    cls.tester.das.digital_out[7] = 0 # lock
                except Exception as e:
                    print("[TEARDOWN WARNING] Failed to set digital_out states:", e)
                    
                try:
                    cls.tester.device.device_disconnect()
                except Exception as e:
                    print("[TEARDOWN WARNING] Failed to disconnect device:", e)
                    print("[TEARDOWN] Attempting RPi reset via DAS…")

                    # Hardware reset for recovery
                    try:
                        ...
                        #cls.tester.das.main = 0
                        #sleep(5)
                        #cls.tester.das.main = 1
                        #sleep(15)
                    except Exception as p:
                        print("[TEARDOWN CRITICAL] Failed to power‑cycle DAS:", p)

            except Exception as e:
                print("[TEARDOWN ERROR] Unexpected teardown error:", e)

            finally:
                # 3) Always attempt base teardown — safely
                try:
                    test_base.tearDownClass()
                except Exception as e:
                    print("[TEARDOWN BASE ERROR] test_base.tearDownClass failed:", e)

                print("[TEARDOWN] Finished TestBaseBio25 teardown.")
    return TestBaseBio21PremH800
