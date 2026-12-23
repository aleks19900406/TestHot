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
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH
from collections import deque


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


def program_auto_bake_temperature_G650(
    self,
):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G650_PH1, "program_auto_bake", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "ALL_MODELS"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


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
        im = self.executor.display[1].grab()
        t_min = str(int(set_temp[program_doc]["temp_min"]))
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Temp min", im, t_min_convert, program_doc)

    def maximum(self, program_doc, set_temp):  # compere maximum temperature
        im = self.executor.display[1].grab()
        t_max = str(int(set_temp[program_doc]["temp_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp max", im, t_max_convert, program_doc)


class Time_check(test_base_factory(dc.Model.MULTIFUNCTION, dc.Brand.DEFAULT)):
    # compere readed time with documentation
    def default(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["proposed_time"])
        self.compare_text("Proposed time", im, time_min, program_doc)

    def minimum(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["min_time"])
        self.compare_text("Time min", im, time_min, program_doc)

    def max_time_low(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        max_time_low = str(get_time[program_doc]["max_time_low"])
        self.compare_text(
            f"Max time low temperature >= {TEMP_RANGE}°C",
            im,
            max_time_low,
            program_doc,
        )
    def max_time_high_G650(self, program_doc, get_time):
        for repeat in range(150):
            im = self.executor.display[0].grab()
            max_time_high = str(get_time[program_doc]["max_time_high"])
            if max_time_high == im.read_text(MY_LOOKUP_TABLE).replace(' ',''):
                self.compare_text(
                    f"Max time temperature<{TEMP_RANGE} repeat find max_high={repeat} ",
                    im,
                    max_time_high,
                    program_doc,
                )
                break
            else:
                self.tester.device.button[5].push(1)
            if repeat == 149:
                self.compare_text(
                    f"Max time temperature<{TEMP_RANGE} max_high not found ",
                    im,
                    max_time_high,
                    program_doc,
                )
        
    def max_time_low_G650(self, program_doc, get_time):
            for repeat in range(150):
                im = self.executor.display[0].grab()
                max_time_low = str(get_time[program_doc]["max_time_low"])
                if max_time_low == im.read_text(MY_LOOKUP_TABLE).replace(' ',''):
                    self.compare_text(
                        f"Max time low temperature >= {TEMP_RANGE} repeat find max_low = {repeat} ",
                        im,
                        max_time_low,
                        program_doc,
                    )
                    break
                else:
                    self.tester.device.button[5].push(1)
                if repeat == 149:
                    self.compare_text(
                        f"Max time low temperature >= {TEMP_RANGE} max_low not found ",
                        im,
                        max_time_low,
                        program_doc,
                    )
        

    def max_time_high(self, program_doc, get_time):
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(3, 500)
        else:
            self.executor.encoder[0].rotate(45)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        min_temp = float(str(get_time[program_doc]["temp_min"]))
        if int(min_temp) > TEMP_RANGE:
            max_time_low = str(get_time[program_doc]["max_time_low"])
            self.compare_text(
                f"Max time temperature min is {int(min_temp)}°C",
                im,
                max_time_low,
                program_doc,
            )
        else:
            max_time_low = str(get_time[program_doc]["max_time_high"])
            self.compare_text(
                f"Max time temperature<{TEMP_RANGE}°C",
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
        self.executor.encoder[0].rotate(-1)
        self.executor.encoder[0].push(2)
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
        else:
            self.executor.encoder[0].rotate(-30)
        self.executor.encoder[0].push()


def check_system(self, program_doc):
    try:
        system_name = self.executor.icon[0].grab().system.name
        self.compare_icons(
            "System heaters",
            system_name,
            program_doc,
            program_doc,
            report_create=0,
        )
    except ValueError:
        print("Display is OFF!! For check system heaters display must bi ON!!")

def check_icons(self, number, name=str, state=str):
    groop_icons = self.tester.device.icon[number].grab()
    icons = [groop_icons[i].brightness_level for i in sorted(map(int, groop_icons))]
    self.compare_icons(
        name,
        icons,
        state,
        state,
    )
    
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


def check_icons(self, number, name=str, state=str):
    groop_icons = self.tester.device.icon[number].grab()
    icons = [groop_icons[i].brightness_level for i in sorted(map(int, groop_icons))]
    self.compare_icons(
        name,
        icons,
        state,
        state,
    )


def random_parameter():
    random_program = randint(-3, 3)
    random_system = randint(-11, 11)
    random_temp = randint(-10, 20)
    random_time = randint(8, 20)
    return random_program, random_system, random_temp, random_time


def check_heaters(self, program_doc, system_heaters):
    self.check_heaters_ON(system_heaters, program_doc)
    self.check_heaters_OFF(system_heaters, program_doc)


def check_set_time(self, set_time, program_doc):
    im = self.executor.display[0].grab()
    self.compare_text("Time min running mode", im, set_time, program_doc)


def check_set_temp(self, set_temp, program_doc):
    im = self.executor.display[1].grab()
    self.compare_text(
        "Temp proposed running mode",
        im,
        set_temp,
        program_doc,
    )

def auto_bake_running_g650(self,all_programs_auto_bake, program_doc, system_heaters):
    self.tester.device.button[11].push(random_parameter()[2])
    sleep(0.5)
    set_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    self.tester.device.button[7].push(random_parameter()[3])
    sleep(0.5)
    set_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    self.tester.device.button[12].push(1)
    sleep(5)
    if str(all_programs_auto_bake[program_doc]['preheat'])== 'Y':
        self.tester.device.button[10].push(1)
        sleep(2)
    check_system(self, program_doc)
    check_set_time(self, set_time, program_doc)
    check_heaters(self, program_doc, system_heaters)
    for temp in range(50, int(set_temp.replace(" ", "")) + 50, 10):
        self.set_temp_PT1000(temp)
        sleep(0.2)
    sleep(70)
    check_set_temp(self, set_temp, program_doc)
    self.set_temp_PT1000(30)
    sleep(5)

class Oven_auto_bake_multifunction(
    test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)
):
    def test_00_programs_default_temperature(self):
        self.device_off_G650()
        self.set_program('auto')
        all_programs = program_auto_bake_temperature_G650(self)
        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            Temperature_check.proposed(self, program_doc, all_programs)
            check_icon_temp(self)
            self.tester.device.button[3].push(1)
        self.tester.device.button[0].push(1)   
    
    def test_01_programs_max_temperature(self):
        self.device_off_G650()
        self.set_program('auto')
        all_programs = program_auto_bake_temperature_G650(self)
        for program_doc in all_programs:
            check_system(self, program_doc)
            self.tester.device.button[9].push(5)
            self.tester.device.button[11].push(55)
            Temperature_check.maximum(self, program_doc, all_programs)
            check_icon_temp(self)
            self.tester.device.button[3].push(1)
        self.tester.device.button[0].push(1)  
    
    def test_02_programs_min_temperature(self):
        self.device_off_G650()
        self.set_program('auto')
        all_programs = program_auto_bake_temperature_G650(self)
        for program_doc in all_programs:
            check_system(self, program_doc)
            self.tester.device.button[11].push(5)
            self.tester.device.button[9].push(55)
            Temperature_check.minimum(self, program_doc, all_programs)
            check_icon_temp(self)
            self.tester.device.button[3].push(1)
        self.tester.device.button[0].push(1)  
    
    def test_03_programs_time(self):
        self.device_off_G650()
        self.set_program('auto')
        all_programs = program_auto_bake_temperature_G650(self)
        for program_doc in all_programs:
            check_system(self, program_doc)
            Time_check.default(self, program_doc, all_programs)
            self.display_1_set_temperature_G650(str(TEMP_RANGE))
            Time_check.max_time_high_G650(self, program_doc, all_programs)
            self.tester.device.button[1].push(1)
            self.tester.device.button[3].push(1)
            self.display_1_set_temperature_G650(str(TEMP_RANGE))
            self.tester.device.button[11].push(1)
            Time_check.max_time_low_G650(self, program_doc, all_programs)
            check_icon_time(self)
            self.tester.device.button[3].push(1)
        self.tester.device.button[0].push(1)  
            
    def test_04_programs_running(self):
        self.device_off_G650()
        self.tester.das.digital_out[1] = 1
        system_heaters = digital_box_heaters_PHASE_1()
        all_programs = program_auto_bake_temperature_G650(self)
        for index, program_doc in enumerate(all_programs):
            self.set_program('auto')
            self.tester.device.button[3].push(index)
            sleep(2)
            self.tester.device.button[10].push(1)
            auto_bake_running_g650(self,all_programs,program_doc,system_heaters)
            self.tester.device.button[0].push(1)
            sleep(2)
        


        


class Oven_auto_bake_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_auto_bake_temperature_default(self):
        Oven_auto_bake_multifunction.test_00_programs_default_temperature(self)

    def test_01_auto_bake_max_temperature(self):
        Oven_auto_bake_multifunction.test_01_programs_max_temperature(self)

    def test_02_auto_bake_min_temperature(self):
        Oven_auto_bake_multifunction.test_02_programs_min_temperature(self)

    def test_03_programs_time(self):
        Oven_auto_bake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_auto_bake_multifunction.test_04_programs_running(self)


class Oven_auto_bake_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_auto_bake_temperature_default(self):
        Oven_auto_bake_multifunction.test_00_programs_default_temperature(self)

    def test_01_auto_bake_max_temperature(self):
        Oven_auto_bake_multifunction.test_01_programs_max_temperature(self)

    def test_02_auto_bake_min_temperature(self):
        Oven_auto_bake_multifunction.test_02_programs_min_temperature(self)

    def test_03_programs_time(self):
        Oven_auto_bake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_auto_bake_multifunction.test_04_programs_running(self)


class Oven_auto_bake_steam_assist(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test_00_auto_bake_temperature_default(self):
        Oven_auto_bake_multifunction.test_00_programs_default_temperature(self)

    def test_01_auto_bake_max_temperature(self):
        Oven_auto_bake_multifunction.test_01_programs_max_temperature(self)

    def test_02_auto_bake_min_temperature(self):
        Oven_auto_bake_multifunction.test_02_programs_min_temperature(self)

    def test_03_programs_time(self):
        Oven_auto_bake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_auto_bake_multifunction.test_04_programs_running(self)