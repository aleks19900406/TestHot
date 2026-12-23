from os.path import abspath, basename, dirname, join, realpath
from os import environ
from tester._device._bio21_prem._device import _Bio21PremBase
from lib.manual_program_models import supported_manual_models
from lib.released_translations import sync_specification

TEMP_RANGE = 115  # temperature range
# This flag is used only if you use robot arm otherwise flag must be 0
SELECT_EXECUTOR = 0  # flag 0 test DEVICE , flag 1 test UIM
CAMERA_ENABLE = 0 # flag for camera
########################################################################################
TEST_FLAG = 0  # test flag must be 0 only for test flag is 1
########################################################################################
TEST_DIR_NAME = dirname(abspath(__file__))
TEST_ROOT_NAME = basename(TEST_DIR_NAME)
TEST_ROOT = dirname(TEST_DIR_NAME)
TEST_DATA = dirname(TEST_ROOT)
# data path
DATA_ROOT = join(TEST_DATA, "data", "bio21Prem")
# models without a meat probe: the solo microwave and the pizza oven, every other model has it
NO_MEAT_PROBE_MODEL = ['MW','MW_45','MW_60','MF_PY_PIZZA_60']
sync_specification(DATA_ROOT)
if environ.get("TEST_DATA_DIR"):
    sync_specification(environ["TEST_DATA_DIR"])
SUPPORTED_MODELS = supported_manual_models(DATA_ROOT, "BIO21", _Bio21PremBase.Model)
SET_BRAND = environ.get("TEST_BRAND") or 'GORENJE'  # TEST_BRAND is set by the test runner
""" 
All brand :
DEFAULT = 0  #:
HISENSE = 1  #:
PELGRIM = 2  #:
ORAITO = 3  #:
GORENJE = 4
ETNA = 5  #:
ASKO = 6
ATAG = 7
EPOQ = 8
"""
pizza_programs = {
    "strPizzaName2min": {
        "default": "2:00",
        "min": "1:30",
        "max": "2:30",
        "temp_max": 378,
    },
    "strPizzaNameHomemade": {
        "default": "4:50",
        "min": "3:00",
        "max": "7:00",
        "temp_max": 372,
    },
    "strPizzaNameCalzone": {
        "default": "4:00",
        "min": "3:00",
        "max": "7:00",
        "temp_max": 372,
    },
    "strPizzaNameGlutenFree": {
        "default": "4:20",
        "min": "2:00",
        "max": "7:00",
        "temp_max": 372,
    },
    "strPizzaNameBianca": {
        "default": "2:00",
        "min": "1:30",
        "max": "2:30",
        "temp_max": 378,
    },
    "strPizzaNameFrozenMargerita": {
        "default": "6:00",
        "min": "4:00",
        "max": "8:00",
        "temp_max": 340,
    },
    "strPizzaNameFrozenHam": {
        "default": "7:20",
        "min": "6:00",
        "max": "9:00",
        "temp_max": 340,
    },
    "strPizzaNameFrozenVegetable": {
        "default": "11:30",
        "min": "9:00",
        "max": "13:00",
        "temp_max": 340,
    },
}