import os
from os.path import abspath, dirname
from time import sleep
from bio21 import MY_LOOKUP_TABLE
from bio21.data import DATA_ROOT, SELECT_EXECUTOR
from bio21 import dc
from bio21 import test_base_factory as bio_base_factory


dt = dc.Type.IconLedPlus_ph2
SLEEP_BEFORE_GRAB = 0.5
############################################# The path to the excel file################
PARAMETER_PATH_PHASE_2 = os.path.join(
    DATA_ROOT, "function_description", "ICON_LED_PLUS", "PHASE_2"
)
"""
PARAMETER_PATH_PHASE_1 = os.path.join(
    DATA_ROOT, "function_description", "ICON_LED_PLUS", "PHASE_1"
)
PARAMETER_PATH_G650_PH1 = os.path.join(
    DATA_ROOT, "function_description", "ICON_LED_PLUS", "G650_PHASE_1"
)
PARAMETER_PATH_G650_PH2 = os.path.join(
    DATA_ROOT, "function_description", "ICON_LED_PLUS", "G650_PHASE_2"
)
"""
TEST_DIR_NAME = dirname(abspath(__file__))
ROOT = dirname(TEST_DIR_NAME)
DATA = dirname(ROOT)
EXCEL = dirname(DATA)
EXCEL_PATH = os.path.join(EXCEL, "BBT_TESTS", "bio21", dt.name)
class ILP:
    def __init__(self, tester):
        self.t = tester

    def open_door(self):
        ...

    def set_executor(self, e):
        if e == "device":
            ...
        elif e == "robot":
            ...
        else:
            raise NameError("prov napis")

    @property
    def button(self):
        return self.t.executor.button


####
def test_base_factory(
    model: dc.Model,
    brand: dc.Brand,
):
    test_base = bio_base_factory(dt, model, brand)

    class TestBaseBio2IconLedPlus(test_base):
        @classmethod
        def setUpClass(cls):
            test_base.setUpClass()

    return TestBaseBio2IconLedPlus
