from os.path import abspath, basename, dirname, join, realpath
from os import environ
from tester._device._bio24._device import _Bio24Base
from lib.manual_program_models import supported_manual_models
from lib.released_translations import sync_specification
TEMP_RANGE = 115  # temperature range
# This flag is used only if you use robot arm otherwise flag must be 0
SELECT_EXECUTOR = 0  # flag 0 test DEVICE , flag 1 test UIM
CAMERA_ENABLE = 0 # flag for camera 0(rpi camera/camera not used) camera 1(connect camera to pc)
########################################################################################
TEST_FLAG = 0  # test flag must be 0 only for test flag is 1
########################################################################################
TEST_DIR_NAME = dirname(abspath(__file__))
TEST_ROOT_NAME = basename(TEST_DIR_NAME)
TEST_ROOT = dirname(TEST_DIR_NAME)
TEST_DATA = dirname(TEST_ROOT)
# Legacy exclusions; automatic test discovery uses SUPPORTED_MODELS below.
SKIP_MODEL =['CMWPY_45','CMWPY_60','MFSA_60','PYROSA_60','PYSA_60',"UNKNOWN","MAX","FCT_ALL","SS_45","MW_60","SS_60","CMWSB_60"]
PYRO_MODEL = ["UNKNOWN","PY_60",'PYSA_60',"CMWPY_60","CMWPY_45"]
# models which have steam / microwave, steam and microwave tests run only on these models
STEAM_MODEL = ['CST_60','CST_45','T3v1_45','T3v1_60']
MICROWAVE_MODEL = ['CMW_60','CMWPY_60','CMW_45','CMWPY_45','T3v1_45','T3v1_60']
# models without a meat probe: the solo microwave and the pizza oven, every other model has it
NO_MEAT_PROBE_MODEL = ['MW','MW_45','MW_60','MF_PY_PIZZA_60']
# data path
DATA_ROOT = join(TEST_DATA, "data", "bio24")
sync_specification(DATA_ROOT)
if environ.get("TEST_DATA_DIR"):
    sync_specification(environ["TEST_DATA_DIR"])
SUPPORTED_MODELS = supported_manual_models(DATA_ROOT, "BIO24", _Bio24Base.Model)
SET_BRAND = environ.get("TEST_BRAND") or 'PELGRIM'  # TEST_BRAND is set by the test runner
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
"""