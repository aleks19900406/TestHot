import os
import xlrd
from os.path import abspath, dirname
from time import sleep
from bio21 import MY_LOOKUP_TABLE
from bio21.data import DATA_ROOT, SELECT_EXECUTOR
from bio21 import dc
from bio21 import test_base_factory as bio_base_factory
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)

dt = dc.Type.IconLedPyro
SLEEP_BEFORE_GRAB = 0.5
############################################# The path to the excel file################
PARAMETER_PATH_PHASE_1 = os.path.join(
    DATA_ROOT, "function_description", "ICON_LED_PYRO"
)
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")
TEST_DIR_NAME = dirname(abspath(__file__))
ROOT = dirname(TEST_DIR_NAME)
DATA = dirname(ROOT)
EXCEL = dirname(DATA)
# EXCEL_PATH = os.path.join(EXCEL, "BBT_TESTS", "bio21", dt.name)


####
def test_base_factory(
    model: dc.Model,
    brand: dc.Brand,
):
    test_base = bio_base_factory(dt, model, brand)

    class TestBaseBio2Pyro(test_base):
        @classmethod
        def setUpClass(cls):
            test_base.setUpClass()
            # cls.device = ILP(cls.tester)
            cls.tester.das.digital_pot[0] = 20
            # cls.device.button[0].push()
            # cls.device.open_door()

    return TestBaseBio2Pyro