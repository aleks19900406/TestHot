import os
from os.path import abspath, dirname
from bio25.data import DATA_ROOT, SELECT_EXECUTOR,CAMERA_ENABLE
from bio25 import dc
from bio25 import test_base_factory as bio_base_factory
import cv2
from time import sleep
import re
from lxml import etree
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from types import MethodType
#import device
dt = dc.Type.Elements
SLEEP_BEFORE_GRAB = 0.5
############################################# The path to the excel file################
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")
TEST_DIR_NAME = dirname(abspath(__file__))
ROOT = dirname(TEST_DIR_NAME)
DATA = dirname(ROOT)
EXCEL = dirname(DATA)
EXCEL_PATH = os.path.join(EXCEL, "BBT_TESTS", "bio25", dt.name)
PARAMETER_PATH_Elements = os.path.join(
    DATA_ROOT, "function_description"
)
def test_base_factory(
    model: dc.ModelE,
    brand: dc.Brand,
):
    test_base = bio_base_factory(dt, model, brand)

    class TestBaseBio25Elements(test_base):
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
                    cls.tester.das.digital_out[3] = 1  # tank read
                    cls.tester.das.digital_out[0] = 0  # door
                    cls.tester.das.digital_out[1] = 0  # lock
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
            
        def get_child_menu(self,node):
            """
            Print all children nodes and events of a given node.
            """
            parser = etree.XMLParser(remove_blank_text=True)
            menu_tree_path = os.path.join(DATA_ROOT, "function_description")
            file_path = file_by_tag_and_extension(
            menu_tree_path, "Elements_menu_tree", "xml")
            tree = etree.parse(file_path, parser)
            root = tree.getroot()

            # Try to find the node by name
            standby_node = root.find(f".//node[@name='{node}']")

            if standby_node is None:
                print(f"[ERROR] Node '{node}' not found in XML file: {file_path}")
                print("Available node names:")
                for n in root.findall(".//node"):
                    print(" -", n.get("name"))
                return []

            child_node_names = [child.get("name") for child in standby_node.findall("node")]
            return child_node_names

    return TestBaseBio25Elements
