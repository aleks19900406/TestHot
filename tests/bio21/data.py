from os.path import abspath, basename, dirname, join, realpath

TEMP_RANGE = 120  # temperature range
# This flag is used only if you use robot arm otherwise flag must be 0
SELECT_EXECUTOR = 0  # flag 0 test DEVICE , flag 1 test UIM
PIZZA_OVEN = 1 # if sw is pizza oven
########################################################################################
TEST_FLAG = 0  # test flag must be 0 only for test flag is 1
########################################################################################
TEST_DIR_NAME = dirname(abspath(__file__))
TEST_ROOT_NAME = basename(TEST_DIR_NAME)
TEST_ROOT = dirname(TEST_DIR_NAME)
TEST_DATA = dirname(TEST_ROOT)
# data path
DATA_ROOT = join(TEST_DATA, "data", "bio21")
