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
from collections import deque


SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION
PIZZA_TEMP = '340' # MAX TEMP 400

def digital_box_heaters_PHASE_1():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase1"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def program_auto_bake_temperature_PHASE_1(
    self,
):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "program_auto_bake", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "PIZZA_OVEN"))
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
        self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(2, -500)
        else:
            self.executor.encoder[0].rotate(20)
            self.executor.encoder[0].rotate(-30)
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
            self.executor.encoder[0].rotate(30)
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


class Time_check(test_base_factory(dc.Model.MULTIFUNCTION, dc.Brand.DEFAULT)):
    # compere readed time with documentation
    def proposed(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["proposed_time"])
        self.compare_text("Proposed time", im, time_min, program_doc)

    def minimum(self, program_doc, get_time):
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(2, -500)
        else:
            self.executor.encoder[0].rotate(15)
            self.executor.encoder[0].rotate(-40)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["min_time"])
        self.compare_text("Time min", im, time_min, program_doc)
    def maximum(self, program_doc, get_time):
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(2, 500)
        else:
            self.executor.encoder[0].rotate(-15)
            self.executor.encoder[0].rotate(80)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["max_time_high"])
        self.compare_text("Time max", im, time_min, program_doc)

    def max_time_low(self, program_doc, get_time):
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        max_time_low = str(get_time[program_doc]["max_time_low"])
        self.compare_text(
            f"Max time low temperature >= {TEMP_RANGE}°C",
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
            steam = self.tester.device.icon[0].grab().system.name
            for system in steam.split("_"):
                if system == 'STEAM':
                    max_time_low = str(get_time[program_doc]["max_time_low"])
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


def check_icon_temp(self,state):
    icon_temp = self.executor.icon[24].grab()
    self.compare_icons(
        "Check temperature icon state",
        icon_temp.state.name,
        state,
        state,
    )


def check_icon_time(self):
    icon_temp = self.executor.icon[14].grab()
    self.compare_icons(
        "Check time icon state",
        icon_temp.state.name,
        "ON",
        "ON",
    )
    
def check_icon_frozen(self,state):
    icon_temp = self.executor.icon[4].grab()
    self.compare_icons(
        "Check icon frozen state",
        icon_temp.state.name,
        state,
       state,
    )

def check_icon_pizza_tray(self,state):
    icon_temp = self.executor.icon[16].grab()
    self.compare_icons(
        "Check pizza tray icon state",
        icon_temp.state.name,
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
    random_time = randint(3, 8)
    return random_program, random_system, random_temp, random_time


def check_heaters(self, program_doc, system_heaters):
    self.check_heaters_ON(system_heaters, program_doc)
    self.check_heaters_OFF(system_heaters, program_doc)



def check_set_time(self, set_time, program_doc):
    im = self.executor.display[0].grab()
    self.compare_text("Random time running mode", im, set_time, program_doc)


def check_set_temp(self, set_temp, program_doc):
    im = self.executor.display[1].grab()
    self.compare_text(
        "Random temp running mode",
        im,
        set_temp,
        program_doc,
    )


def auto_bake_running(self, program_doc, preheat_state, index, system_heaters):
    self.text_name(f"Program {program_doc}", report_create=30)
    system_icon = self.executor.icon[0].grab().system.name
    program_icon = deque([-1, 1, 1, 1])
    if index >= 2:
        program_icon.rotate(index-1)
    else:
        program_icon.rotate(index)
    program_shift = list(program_icon)
    check_icons(self, 31, "Program auto state idle mode", program_shift)
    if program_doc == 'PIZZA_FROZEN':
        check_icon_frozen(self,'BLINKING_05')
        check_icon_pizza_tray(self,'ON')
    elif program_doc == 'PIZZA':
        check_icon_frozen(self,'OFF')
        check_icon_pizza_tray(self,'ON')
    else:
        check_icon_frozen(self,'OFF')
        check_icon_pizza_tray(self,'OFF')
    self.executor.encoder[0].push(2)
    self.executor.encoder[0].rotate(random_parameter()[2])
    self.executor.encoder[0].push()
    set_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    if set_temp.strip() == '':
        set_temp = PIZZA_TEMP
        self.executor.encoder[0].push()
        self.executor.encoder[0].rotate(random_parameter()[3])
        self.executor.encoder[0].push()
    else:
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(2)
        self.executor.encoder[0].rotate(random_parameter()[3])
        self.executor.encoder[0].push()
    set_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.button[5].push()
    sleep(5)
    if program_doc == 'PIZZA_FROZEN':
        check_icon_frozen(self,'ON')
        check_icon_pizza_tray(self,'ON')
    elif program_doc == 'PIZZA':
        check_icon_frozen(self,'OFF')
        check_icon_pizza_tray(self,'ON')
    else:
        check_icon_frozen(self,'OFF')
        check_icon_pizza_tray(self,'OFF')
    program_icon = deque([2, 1, 1, 1])
    if index >= 2:
        program_icon.rotate(index-1)
    else:
        program_icon.rotate(index)
    program_shift = list(program_icon)
    check_icons(self, 31, "Program auto state running mode", program_shift)
    if preheat_state == "ON":
        check_system(self, system_icon)
        if set_temp == PIZZA_TEMP:
            check_heaters(self, "PREHEAT_PIZZA", system_heaters)
        else:    
            check_heaters(self, "PREHEAT", system_heaters)
        for temp in range(50, int(set_temp.replace(" ", "")) + 80, 10):
            self.set_temp_PT1000(temp)
            if temp == 320 and set_temp == PIZZA_TEMP:
                sleep(10)
                self.check_heaters_ON(system_heaters, 'COOLFAN2')
                self.check_heaters_OFF(system_heaters, 'COOLFAN')
            elif temp == 180:
                self.check_heaters_ON(system_heaters, 'COOLFAN')
                self.check_heaters_OFF(system_heaters, 'COOLFAN2')
            sleep(0.3)
        sleep(10)
        if temp > 400:
            self.set_temp_PT1000(370)
        sleep(80)
        check_open(self)
        self.open_door()
        sleep(2)
        check_door(self)
        if set_temp != PIZZA_TEMP:
            self.set_temp_PT1000(30)
        self.close_door()
        sleep(1)
        check_set_time(self, set_time, program_doc)
        sleep(10)
        if set_temp == PIZZA_TEMP:
            if program_doc == "PIZZA":
                check_heaters(self, 'PIZZA_RUNNING', system_heaters)
                sleep(300)
                self.check_heaters_OFF(system_heaters, 'COOLFAN2')
                self.check_heaters_ON(system_heaters, 'COOLFAN')
                check_heaters(self, 'PIZZA_RUNNING_OFF', system_heaters)
            elif program_doc == "PIZZA_FROZEN":
                # to do
                ...
        else:
            check_set_temp(self, set_temp, program_doc)
            check_heaters(self, system_icon, system_heaters)
    else:
        sleep(5)
        check_system(self, system_icon)
        check_set_time(self, set_time, program_doc)
        check_heaters(self, system_icon, system_heaters)
        for temp in range(50, int(set_temp.replace(" ", "")) + 80, 10):
            self.set_temp_PT1000(temp)
            sleep(0.2)
        sleep(90)
        self.check_heaters_ON(system_heaters, 'COOLFAN')
        check_set_temp(self, set_temp, program_doc)
    if temp > 350:
       for temp in range(temp, 40, -20):
           self.set_temp_PT1000(temp)
           sleep(0.5)
    else:
        self.set_temp_PT1000(20)
    sleep(5)


class Oven_auto_bake_multifunction(
    test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)
):
    def test_00_auto_bake_temperature_default(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        all_programs_auto_bake = program_auto_bake_temperature_PHASE_1(self)
        for program_doc in all_programs_auto_bake:
            check_system(self, all_programs_auto_bake[program_doc]["System"])
            if all_programs_auto_bake[program_doc]["temp_proposed"] == "":
                check_icon_temp(self,'OFF')
            else:
                Temperature_check.proposed(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self,'ON')
            self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(1)

    def test_01_auto_bake_max_temperature(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        all_programs_auto_bake = program_auto_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            check_system(self, all_programs_auto_bake[program_doc]["System"])
            if all_programs_auto_bake[program_doc]["temp_max"] == "":
                check_icon_temp(self,'OFF')
            else:
                self.executor.encoder[0].push(1)
                Temperature_check.maximum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self,'ON')
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[2].push()
            sleep(3)
            self.executor.encoder[0].rotate(-1)
            self.executor.encoder[0].rotate(index + 1)
        self.executor.encoder[0].push(1)

    def test_02_auto_bake_min_temperature(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        all_programs_auto_bake = program_auto_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            check_system(self, all_programs_auto_bake[program_doc]["System"])
            if all_programs_auto_bake[program_doc]["temp_max"] == "":
                 check_icon_temp(self,'OFF')
            else:
                self.executor.encoder[0].push(1)
                Temperature_check.minimum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self,'ON')
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[2].push()
            sleep(3)
            self.executor.encoder[0].rotate(-1)
            self.executor.encoder[0].rotate(index + 1)
        self.executor.encoder[0].push(1)

    def test_03_programs_time(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        all_programs_auto_bake = program_auto_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            check_system(self, all_programs_auto_bake[program_doc]["System"])
            Time_check.proposed(self, program_doc, all_programs_auto_bake)
            if all_programs_auto_bake[program_doc]["temp_proposed"] != "":
                self.executor.encoder[0].push()
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
            else:
                self.executor.encoder[0].push(1)
            check_icon_time(self)
            Time_check.minimum(self, program_doc, all_programs_auto_bake)
            if all_programs_auto_bake[program_doc]["max_time_low"] != "":
                self.executor.encoder[0].rotate(1)
                Time_check.find_minimum(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.max_time_high(self, program_doc, all_programs_auto_bake)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
                Time_check.max_time_low(self, program_doc, all_programs_auto_bake)
                Time_check.set_default(self)
            else:
                self.executor.encoder[0].push(2)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)
                
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[2].push()
            sleep(3)
            self.executor.encoder[0].rotate(-1)
            self.executor.encoder[0].rotate(index + 1)

    def test_04_programs_running(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        self.set_temp_PT1000(20)
        all_programs_auto_bake = program_auto_bake_temperature_PHASE_1(self)
        system_heaters = digital_box_heaters_PHASE_1()
        for index, program_doc in enumerate(all_programs_auto_bake):
            if all_programs_auto_bake[program_doc]["preheat"] == "Y":
                preheat_state = "ON"
            else:
                preheat_state = "OFF"
            auto_bake_running(self, program_doc, preheat_state, index, system_heaters)
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[2].push()
            sleep(3)
            self.executor.encoder[0].rotate(-1)
            self.executor.encoder[0].rotate(index + 1)


class Oven_auto_bake_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_auto_bake_temperature_default(self):
        Oven_auto_bake_multifunction.test_00_auto_bake_temperature_default(self)

    def test_01_auto_bake_max_temperature(self):
        Oven_auto_bake_multifunction.test_01_auto_bake_max_temperature(self)

    def test_02_auto_bake_min_temperature(self):
        Oven_auto_bake_multifunction.test_02_auto_bake_min_temperature(self)

    def test_03_programs_time(self):
        Oven_auto_bake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_auto_bake_multifunction.test_04_programs_running(self)


class Oven_auto_bake_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_auto_bake_temperature_default(self):
        Oven_auto_bake_multifunction.test_00_auto_bake_temperature_default(self)

    def test_01_auto_bake_max_temperature(self):
        Oven_auto_bake_multifunction.test_01_auto_bake_max_temperature(self)

    def test_02_auto_bake_min_temperature(self):
        Oven_auto_bake_multifunction.test_02_auto_bake_min_temperature(self)

    def test_03_programs_time(self):
        Oven_auto_bake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_auto_bake_multifunction.test_04_programs_running(self)


class Oven_auto_bake_steam_assist(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test_00_auto_bake_temperature_default(self):
        Oven_auto_bake_multifunction.test_00_auto_bake_temperature_default(self)

    def test_01_auto_bake_max_temperature(self):
        Oven_auto_bake_multifunction.test_01_auto_bake_max_temperature(self)

    def test_02_auto_bake_min_temperature(self):
        Oven_auto_bake_multifunction.test_02_auto_bake_min_temperature(self)

    def test_03_programs_time(self):
        Oven_auto_bake_multifunction.test_03_programs_time(self)

    def test_04_programs_running(self):
        Oven_auto_bake_multifunction.test_04_programs_running(self)