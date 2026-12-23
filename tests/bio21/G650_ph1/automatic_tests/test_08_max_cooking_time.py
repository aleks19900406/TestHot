import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.G650_ph1 import (
    dc,
    test_base_factory,
    PARAMETER_PATH_G650_PH1
)
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep, time
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH
from bio21 import RepeatedTimer
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION
check_time = 60*60
time_change_temp = 250
MAX_TIME_LOW = 60*60*10
MAX_TIME_HIGH =60*60*24
TEMP= 120
########### test #####################
#MAX_TIME_LOW = 1000
#check_time = 60
######################################

def digital_box_heaters_PHASE_1():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase1"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

def regulate_temperature(self, temp_doc):
    for change_temp_down in range(int(float(temp_doc)), int(float(temp_doc)) - 30, -5):
        self.set_temp_PT1000(change_temp_down)
        # print("regdown")
        sleep(1)
    sleep(10)
    for change_temp_up in range(change_temp_down, int(float(temp_doc)) + 20, 5):
        self.set_temp_PT1000(change_temp_up)
        # print("regup")
        sleep(1)

def checkTimeDisplay(self):
    global timeHr
    timeHrDisplay = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)[0:2]
    if timeHr < 10:
        self.compare_string(f"Check time 0{timeHr}hr",timeHrDisplay,f'0{timeHr}')
    else:
        self.compare_string(f"Check time {timeHr}hr",timeHrDisplay,f'{timeHr}')
    timeHr += 1

def check_program_end_10h(self):
    for find_end in range(10):
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE) == " E nd":
            self.compare_text(
                "Program finish ",
                im,
                " E nd",
            )
            sleep(2.5)
            break
        elif im.read_text(MY_LOOKUP_TABLE) != " E nd" and find_end > 5:
            im = self.executor.display[0].grab()
            self.compare_text(
                f"Program not finish {im.read_text(MY_LOOKUP_TABLE)}",
                im,
                "10:00 or E nd",
            )
            break
        sleep(0.2)
    
def check_program_end_24h(self):
    for find_end in range(10):
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE) == " E nd":
            self.compare_text(
                "Program finish ",
                im,
                " E nd",
            )
            sleep(2.5)
            im = self.executor.display[0].grab()
            self.compare_text(
                "Program finish ",
                im,
                "24:00",
            )
            break
        elif im.read_text(MY_LOOKUP_TABLE) != " E nd" and find_end > 5:
            im = self.executor.display[0].grab()
            self.compare_text(
                f"Program not finish {im.read_text(MY_LOOKUP_TABLE)}",
                im,
                "24:00 or E nd",
            )
            break
        sleep(0.2)

def random_parameter():
    random_program = randint(1, 3)
    random_system = randint(1, 11)
    random_temp = randint(1, 20)
    random_time = randint(1, 30)
    return random_program, random_system, random_temp, random_time

def running_max_time_low(self):
    global timeHr
    timeHr = 1
    self.tester.device.button[3].push(random_parameter()[1])
    self.display_1_set_temperature_G650('125')
    self.tester.device.button[12].push(1)
    self.tester.device.button[10].push(1)
    sleep(10)
    change_PT1000 = RepeatedTimer(
        time_change_temp,
        regulate_temperature,
        self,
        TEMP+5,
    )
    checkTime = RepeatedTimer(
        check_time,
        checkTimeDisplay,
        self,
    )
    checkTime.start()
    change_PT1000.start()
    t0 = time()
    for clock_time in range(MAX_TIME_LOW-300):
        sleep(1)
        if clock_time == MAX_TIME_LOW -400:
            checkTime.stop()
    t1 = time()
    print('check time 10:00',t1-t0)
    change_PT1000.stop()
    sleep(20)
    check_program_end_10h(self)
    self.set_temp_PT1000(30)
    sleep(5)

def running_max_time_high(self):
    global timeHr
    timeHr = 1
    self.tester.device.button[3].push(random_parameter()[1])
    self.display_1_set_temperature_G650('120')
    self.tester.device.button[12].push(1)
    self.tester.device.button[10].push(1)
    sleep(10)
    change_PT1000 = RepeatedTimer(
        time_change_temp,
        regulate_temperature,
        self,
        TEMP,
    )
    checkTime = RepeatedTimer(
    check_time,
    checkTimeDisplay,
    self,
    )
    checkTime.start()
    change_PT1000.start()
    t0 = time()
    for clock_time in range(MAX_TIME_HIGH-500):
        sleep(1)
        if clock_time == MAX_TIME_HIGH -600:
            checkTime.stop()
    t1 = time()
    print('check time 24:00',t1-t0)
    change_PT1000.stop()
    sleep(20)
    check_program_end_24h(self)
    self.set_temp_PT1000(30)
    sleep(5)


class Cooking_max_time_multifunction(test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)):
    def test_00_cooking_max_time_low(self):
        self.device_off_G650()
        self.set_program('pro')
        running_max_time_low(self)
        self.tester.device.button[0].push(2)
    def test_01_cooking_max_time_high(self):
        self.device_off_G650()
        self.set_program('pro')
        running_max_time_high(self)
        self.tester.device.button[0].push(2)

class Oven_Probake_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_cooking_max_time_low(self):
        Cooking_max_time_multifunction.test_00_cooking_max_time_low(self)

    def test_01_programs_max_temperature(self):
        Cooking_max_time_multifunction.test_01_cooking_max_time_high(self)



class Oven_Probake_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_cooking_max_time_low(self):
        Cooking_max_time_multifunction.test_00_cooking_max_time_low(self)

    def test_01_programs_max_temperature(self):
        Cooking_max_time_multifunction.test_01_cooking_max_time_high(self)



class Oven_Probake_steam_assist(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test_00_cooking_max_time_low(self):
        Cooking_max_time_multifunction.test_00_cooking_max_time_low(self)

    def test_01_programs_max_temperature(self):
        Cooking_max_time_multifunction.test_01_cooking_max_time_high(self)
