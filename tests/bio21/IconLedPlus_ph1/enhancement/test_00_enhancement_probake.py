import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph1 import (
    dc,
    test_base_factory,
    PARAMETER_PATH_PHASE_1,
)
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION


def digital_box_heaters_PHASE_1():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase1"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def program_temperature(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "ALL_MODELS"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def program_temperature_steam(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "STEAM"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def check_icon(self, number, name=str, state=str):
    icon_grab = self.executor.icon[number].grab().state.name
    self.compare_icons(
        name,
        icon_grab,
        state,
        state,
    )
def check_door(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Check door open",
        im,
        "do or",
    )
    
def check_open(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Check open the door",
        im,
        "0P En",
    )


def oddminMW(time1: str, time2: str):
    hour0 = time1[0:2]
    minute0 = time1[3:5]
    hour1 = time2[0:2]
    minute1 = time2[3:5]
    hour01 = str(int(hour0) - int(hour1))
    minute01 = str(int(minute0) - int(minute1))
    if int(minute1) > int(minute0):
        houradd, minuteadd = divmod(int(minute01), 60)
        hour = str(int(hour01) + int(houradd))
        minute = str(int(minuteadd))
    else:
        hour = hour01
        minute = minute01
    if int(hour) < 10:
        addhour0 = 0
    else:
        addhour0 = ""
    if int(minute) < 10:
        minadd0 = 0

    else:
        minadd0 = ""
    addhourMinute = f"{addhour0}{str(int(hour))}:{minadd0}{str(int(minute))}"
    return addhourMinute


class Temperature_check(
    test_base_factory(SET_MODEL, SET_BRAND)
):  # compere readed temperature with documentation
    def proposed(self, program_doc, set_temp):
        im = self.executor.display[1].grab()
        t_proposed = str(int(set_temp[program_doc]["temp_proposed"]))
        t_proposed_convert = self.convert_readed_temperature(t_proposed)
        self.compare_text(
            "Temp proposed",
            im,
            t_proposed_convert,
            program_doc,
        )

    def minimum(self, program_doc, set_temp):  # compere minimum temperature
        self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(3, -500)
        else:
            self.executor.encoder[0].rotate(20)
            self.executor.encoder[0].rotate(-35)
        self.executor.encoder[0].push()
        im = self.executor.display[1].grab()
        t_min = str(int(set_temp[program_doc]["temp_min"]))
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Temp min", im, t_min_convert, program_doc)

    def maximum(self, program_doc, set_temp):  # compere maximum temperature
        self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(3, 500)
        else:
            self.executor.encoder[0].rotate(-20)
            self.executor.encoder[0].rotate(35)
        self.executor.encoder[0].push()
        im = self.executor.display[1].grab()
        steam = self.tester.device.icon[0].grab().system.name
        for system in steam.split("_"):
            if system == 'STEAM':
                t_max = 250
            else:
                t_max = str(int(set_temp[program_doc]["temp_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp max", im, t_max_convert, program_doc)


class Power(
    test_base_factory(SET_MODEL, SET_BRAND)
):  # compere readed temperature with documentation
    def proposed(self, program_doc, set_temp):
        im = self.executor.display[1].grab()
        t_proposed = str(int(set_temp[program_doc]["power_proposed"]))
        t_proposed_convert = self.convert_readed_temperature(t_proposed)
        self.compare_text(
            "Power_proposed",
            im,
            t_proposed_convert,
            program_doc,
        )

    def minimum(self, program_doc, set_temp):  # compere minimum temperature
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(3, -500)
        else:
            self.executor.encoder[0].rotate(20)
            self.executor.encoder[0].rotate(-35)
        im = self.executor.display[1].grab()
        t_min = str(int(set_temp[program_doc]["power_min"]))
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Power min", im, t_min_convert, program_doc)

    def minimum_temp(self, program_doc, set_temp):
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(3, -500)
        else:
            self.executor.encoder[0].rotate(20)
            self.executor.encoder[0].rotate(-35)
        im = self.tester.device.display[1].grab()
        t_max = str(int(set_temp[program_doc]["temp_min"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp min", im, t_max_convert, program_doc)
        self.executor.encoder[0].push()

    def maximum(self, program_doc, set_temp):  # compere maximum temperature
        # self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(3, 500)
        else:
            self.executor.encoder[0].rotate(-20)
            self.executor.encoder[0].rotate(35)
        im = self.executor.display[1].grab()
        t_max = str(int(set_temp[program_doc]["power_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Power max", im, t_max_convert, program_doc)

    def maximum_temp(self, program_doc, set_temp):
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(3, 500)
        else:
            self.executor.encoder[0].rotate(-20)
            self.executor.encoder[0].rotate(35)
        im = self.tester.device.display[1].grab()
        t_max = str(int(set_temp[program_doc]["temp_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp max", im, t_max_convert, program_doc)
        self.executor.encoder[0].push()


class Time_check(test_base_factory(SET_MODEL, SET_BRAND)):
    # compere readed time with documentation
    def maxMW(self, program_doc, get_time, power):
        self.executor.encoder[0].rotate(-15)
        self.executor.encoder[0].rotate(130)
        if power == 750:
            time_max = str(get_time[program_doc]["max_time_1"])
        elif power == 1000:
            time_max = str(get_time[program_doc]["max_time_2"])
        else:
            time_max = str(get_time[program_doc]["max_time_0"])
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        self.compare_text("Max time ", im, time_max, f"{program_doc} {power}W")

    def minimumMW(self, program_doc, get_time):
        self.executor.encoder[0].rotate(5)
        self.executor.encoder[0].rotate(-140)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["min_time"])
        print(time_min)
        self.compare_text("Min time ", im, time_min, program_doc)

    def default(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        time_default = str(get_time[program_doc]["default_time"])
        self.compare_text("Default time ", im, time_default, program_doc)

    def minimum(self, program_doc, get_time):
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(2, -500)
        else:
            self.executor.encoder[0].rotate(15)
            self.executor.encoder[0].rotate(-20)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["min_time"])
        self.compare_text("Time min", im, time_min, program_doc)

    def max_time_low(self, program_doc, get_time):
        self.executor.encoder[0].push()
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        max_time_low = str(get_time[program_doc]["max_time_low"])
        self.compare_text(
            f"Max time low temperature >= {TEMP_RANGE} ",
            im,
            max_time_low,
            program_doc,
        )

    def max_time_low_MW(self, program_doc, get_time):
        self.executor.encoder[0].push()
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(2)
        im = self.executor.display[0].grab()
        max_time_low = str(get_time[program_doc]["max_time_low"])
        self.compare_text(
            f"Max time low temperature >= {TEMP_RANGE} ",
            im,
            max_time_low,
            program_doc,
        )

    def max_time_high(self, program_doc, get_time):
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(3, 500)
        else:
            self.executor.encoder[0].rotate(50)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        steam = self.tester.device.icon[0].grab().system.name
        for system in steam.split("_"):
            if system == 'STEAM':
                max_time_low = str(get_time[program_doc]["max_time_low"])
            else:
                max_time_low = str(get_time[program_doc]["max_time_high"])
        self.compare_text(
            f"Max time temperature<{TEMP_RANGE}",
            im,
            max_time_low,
            program_doc,
        )

    def find_minimum(self):
        self.executor.encoder[0].push()
        self.display_1_set_temperature(str(TEMP_RANGE))
        self.executor.encoder[0].push()

    def set_default(self):
        self.executor.encoder[0].push()
        self.display_1_set_temperature("180")
        self.executor.encoder[0].push()
        self.executor.encoder[0].rotate(-2)
        self.executor.encoder[0].push(2)
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
        else:
            self.executor.encoder[0].rotate(-30)
        self.executor.encoder[0].push()
    
    def set_default_steam(self):
        self.executor.encoder[0].push()
        self.display_1_set_temperature("180")
        self.executor.encoder[0].push()
        self.executor.encoder[0].rotate(-1)
        self.executor.encoder[0].push(2)
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
        else:
            self.executor.encoder[0].rotate(-30)
        self.executor.encoder[0].push()

    def set_default_MW(self):
        self.executor.encoder[0].push()
        self.display_1_set_temperature("180")
        self.executor.encoder[0].push(2)
        self.executor.encoder[0].rotate(-2)
        self.executor.encoder[0].push(2)
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
        else:
            self.executor.encoder[0].rotate(-30)
        self.executor.encoder[0].push()


def check_system(self, program_doc):
    try:
        system_name = self.executor.icon[0].grab().system.name
        #print(system_name)
        self.compare_icons(
            "System heaters",
            system_name,
            program_doc,
            program_doc,
            report_create=25,
        )
    except ValueError:
        print("Display is OFF!! For check system heaters display must bi ON!!")

def check_icon_temp(self):
    icon_temp = self.executor.icon[24].grab()
    self.compare_icons(
        "Check temperature icon state",
        icon_temp.state.name,
        "ON",
        "ON",
    )


def check_icon_time(self):
    icon_temp = self.executor.icon[14].grab()
    self.compare_icons(
        "Check time icon state",
        icon_temp.state.name,
        "ON",
        "ON",
    )


def random_parameter():
    random_program = randint(-3, 3)
    random_system = randint(-11, 11)
    random_temp = randint(-10, 20)
    random_time = randint(8, 30)
    return random_program, random_system, random_temp, random_time


def check_heaters(self, program_doc, system_heaters):
    self.check_heaters_ON(system_heaters, program_doc)
    self.check_heaters_OFF(system_heaters, program_doc)


def check_set_time(self, set_time, program_doc):
    im = self.executor.display[0].grab()
    self.compare_text("Random time running mode", im, set_time, program_doc)


def check_set_temp(self, set_temp, program_doc):
    im = self.executor.display[1].grab()
    t_proposed_convert = self.convert_readed_temperature(str(set_temp))
    self.compare_text(
        "Random temp running mode",
        im,
        set_temp,
        program_doc,
    )


def check_power_set(self, set_temp, program_doc):
    im = self.executor.display[1].grab()
    t_proposed_convert = self.convert_readed_temperature(str(set_temp))
    self.compare_text(
        "Random power running mode",
        im,
        set_temp,
        program_doc,
    )


def pro_bake_running(self, program_doc, system_heaters, indexMW=0):
    self.executor.encoder[0].rotate(random_parameter()[2])
    if indexMW > 0:
        self.executor.encoder[0].push(2)
    else:
        self.executor.encoder[0].push(1)
    sleep(0.2)
    set_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.encoder[0].rotate(random_parameter()[3])
    self.executor.encoder[0].push()
    sleep(0.2)
    set_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.button[5].push()
    sleep(1)
    fill_tank = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    if fill_tank == 'FI LL':
        self.executor.button[5].push()
    sleep(5)
    check_system(self, program_doc)
    if program_doc == "MICROWAVE":
        timeMW = oddminMW(set_time, "00:10")
        for _ in range(30):
            read_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
            if timeMW == read_time:
                check_set_time(self, timeMW, program_doc)
                break
            sleep(0.2)
        check_heaters(self, program_doc, system_heaters)
        check_power_set(self, set_temp, program_doc)
    else:
        check_set_time(self, set_time, program_doc)
        check_heaters(self, program_doc, system_heaters)
        for temp in range(50, int(set_temp.replace(" ", "")) + 80, 10):
            self.set_temp_PT1000(temp)
            sleep(0.2)
        sleep(90)
        check_set_temp(self, set_temp, program_doc)
    self.set_temp_PT1000(30)
    sleep(5)


def check_time_microwave(self, program_doc, all_programsMW):
    for _ in range(10):
        power = int(
            self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE).replace(" ", "")
        )
        self.executor.encoder[0].push(2)
        check_icon(self, 14, "Check icon time", "ON")
        Time_check.minimumMW(self, program_doc, all_programsMW)
        self.executor.encoder[0].push(2)
        Time_check.maxMW(self, program_doc, all_programsMW, power)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(-1)
        if power >= 1000:
            break


class Oven_Probake_multifunction(test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)):
    def test_00_programs_default_temperature(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        all_programs = program_temperature(self)
        all_programs_steam = program_temperature_steam(self)
        for index, program_doc in enumerate(all_programs):
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(index)
            self.executor.encoder[0].push(2)
            check_system(self, program_doc)
            Temperature_check.proposed(self, program_doc, all_programs)
            check_icon_temp(self)
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[1].push()
            sleep(3)
        
        if self.tester.doc.model_str == "STEAM_ASSIST" or self.tester.doc.model_str == 'PYRO_STEAM_ASSIST':
            for index_steam, program_doc in enumerate(all_programs_steam):
                self.executor.encoder[0].push()
                self.executor.encoder[0].rotate(index_steam+index+1)
                self.executor.encoder[0].push(2)
                check_system(self, program_doc)
                Temperature_check.proposed(self, program_doc, all_programs_steam)
                check_icon_temp(self)
                self.executor.button[0].push()
                sleep(3)
                self.executor.button[1].push()
                sleep(3)
    
    def test_01_programs_max_temperature(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        self.executor.encoder[0].rotate(1)
        all_programs = program_temperature(self)
        all_programs_steam = program_temperature_steam(self)
        for program_doc in all_programs:
            check_system(self, program_doc)
            self.executor.encoder[0].rotate(-1)
            Temperature_check.maximum(self, program_doc, all_programs)
            check_icon_temp(self)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push()
        if self.tester.doc.model_str == "STEAM_ASSIST" or self.tester.doc.model_str == 'PYRO_STEAM_ASSIST':
            for program_doc in all_programs_steam:
                check_system(self, program_doc)
                self.executor.encoder[0].rotate(-1)
                Temperature_check.maximum(self, program_doc, all_programs_steam)
                check_icon_temp(self)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push()
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push()
    
    def test_02_programs_min_temperature(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        self.executor.encoder[0].rotate(1)
        all_programs = program_temperature(self)
        all_programs_steam = program_temperature_steam(self)
        for program_doc in all_programs:
            check_system(self, program_doc)
            self.executor.encoder[0].rotate(-1)
            Temperature_check.minimum(self, program_doc, all_programs)
            check_icon_temp(self)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push()
        if self.tester.doc.model_str == "STEAM_ASSIST" or self.tester.doc.model_str == 'PYRO_STEAM_ASSIST':
            for program_doc in all_programs_steam:
                check_system(self, program_doc)
                self.executor.encoder[0].rotate(-1)
                Temperature_check.minimum(self, program_doc, all_programs_steam)
                check_icon_temp(self)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push()
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push()
    
    def test_03_programs_time(self):
        FIRST_SET_TIME = 1
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        all_programs = program_temperature(self)
        all_programs_steam = program_temperature_steam(self)
        for program_doc in all_programs:
            check_system(self, program_doc)
            self.executor.encoder[0].rotate(1)
            if FIRST_SET_TIME == 1:
                self.executor.encoder[0].push(1)
            else:
                self.executor.encoder[0].push(2)
            check_icon_time(self)
            Time_check.minimum(self, program_doc, all_programs)
            self.executor.encoder[0].rotate(2)
            Time_check.find_minimum(self)
            self.executor.encoder[0].rotate(-2)
            self.executor.encoder[0].push(2)
            Time_check.max_time_high(self, program_doc, all_programs)

            self.executor.encoder[0].rotate(2)
            Time_check.max_time_low(self, program_doc, all_programs)
            Time_check.set_default(self)
            self.executor.encoder[0].rotate(-1)
            self.executor.encoder[0].push(1)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
            FIRST_SET_TIME = 0
            
        if self.tester.doc.model_str == "STEAM_ASSIST" or self.tester.doc.model_str == 'PYRO_STEAM_ASSIST':
            for program_doc in all_programs_steam:
                check_system(self, program_doc)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(2)
                check_icon_time(self)
                Time_check.minimum(self, program_doc, all_programs_steam)
                self.executor.encoder[0].rotate(1)
                Time_check.find_minimum(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.max_time_high(self, program_doc, all_programs_steam)
                self.executor.encoder[0].rotate(1)
                Time_check.max_time_low(self, program_doc, all_programs_steam)
                Time_check.set_default_steam(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(1)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
    
    def test_04_programs_running(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        system_heaters = digital_box_heaters_PHASE_1()
        all_programs = program_temperature(self)
        all_programs_steam = program_temperature_steam(self)
        for index, program_doc in enumerate(all_programs):
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(index)
            self.executor.encoder[0].push()
            pro_bake_running(self, program_doc, system_heaters)
            self.executor.button[1].push()
            sleep(3)
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[1].push()
            sleep(4)
        if self.tester.doc.model_str == "STEAM_ASSIST" or self.tester.doc.model_str == "PYRO_STEAM_ASSIST":
            for index_steam, program_doc in enumerate(all_programs_steam):
                self.executor.encoder[0].push()
                self.executor.encoder[0].rotate(index+index_steam+1)
                self.executor.encoder[0].push()
                pro_bake_running(self, program_doc, system_heaters)
                self.executor.button[1].push()
                sleep(3)
                self.executor.button[0].push()
                sleep(3)
                self.executor.button[1].push()
                sleep(4)
                Unfil = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
                if Unfil =='UnFil':
                    self.tester.device.encoder[0].push(1)
                    sleep(70)
                self.tester.device.button[0].push()
                sleep(3)
                self.tester.device.button[0].push()
                sleep(3)

class Oven_Probake_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_programs_default_temperature(self):
        Oven_Probake_multifunction.test_00_programs_default_temperature(self)

    def test_01_programs_max_temperature(self):
        Oven_Probake_multifunction.test_01_programs_max_temperature(self)

    def test_02_programs_min_temperature(self):
        Oven_Probake_multifunction.test_02_programs_min_temperature(self)

    def test_03_programs_time(self):
        Oven_Probake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_Probake_multifunction.test_04_programs_running(self)


class Oven_Probake_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_programs_default_temperature(self):
        Oven_Probake_multifunction.test_00_programs_default_temperature(self)

    def test_01_programs_max_temperature(self):
        Oven_Probake_multifunction.test_01_programs_max_temperature(self)

    def test_02_programs_min_temperature(self):
        Oven_Probake_multifunction.test_02_programs_min_temperature(self)

    def test_03_programs_time(self):
        Oven_Probake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_Probake_multifunction.test_04_programs_running(self)


class Oven_Probake_steam_assist(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test_00_programs_default_temperature(self):
        Oven_Probake_multifunction.test_00_programs_default_temperature(self)

    def test_01_programs_max_temperature(self):
        Oven_Probake_multifunction.test_01_programs_max_temperature(self)

    def test_02_programs_min_temperature(self):
        Oven_Probake_multifunction.test_02_programs_min_temperature(self)

    def test_03_programs_time(self):
        Oven_Probake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_Probake_multifunction.test_04_programs_running(self)
