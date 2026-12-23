
import os
#from google.cloud import visionImageS
#import io
from random import randint
from threading import Timer
from time import sleep, time
import cv2
import matplotlib.pyplot as plt
import numpy as np
import xlrd
from os.path import abspath, basename, dirname, join, realpath
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
import re
TEST_DIR_NAME = dirname(abspath(__file__))
TEST_ROOT_NAME = basename(TEST_DIR_NAME)
TEST_ROOT = dirname(TEST_DIR_NAME)
TEST_DATA = dirname(TEST_ROOT)
# data path
DATA_ROOT = join(TEST_DATA, "data", "bio25")
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")
def digital_box_output():  # get the program temperature from excel
    wb = xlrd.open_workbook("digital_box_in_out.xlsx")
    ws = wb.sheet_by_index(sheet_by_tag(wb, f"CraftG_switch"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

print(int(digital_box_output()['DOOR']['Position']))
