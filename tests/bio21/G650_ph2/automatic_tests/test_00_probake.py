import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.G650_ph2 import (
    dc,
    test_base_factory,
    PARAMETER_PATH_G650_PH2,
)
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH
from random import random
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.COMBI_MICROWAVE


def digital_box_heaters_PHASE_2():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase2"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def program_temperature_PHASE_2_1(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G650_PH2, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "ALL_MODELS"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def program_temperature_PHASE_2_2(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G650_PH2, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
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
        self.tester.device.button[11].push(5)
        self.tester.device.button[9].push(55)
        im = self.executor.display[1].grab()
        t_min = str(int(set_temp[program_doc]["temp_min"]))
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Temp min", im, t_min_convert, program_doc)

    def maximum(self, program_doc, set_temp):  # compere maximum temperature
        self.tester.device.button[9].push(5)
        self.tester.device.button[11].push(55)
        im = self.executor.display[1].grab()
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
        self.tester.device.button[11].push(5)
        self.tester.device.button[9].push(55)
        im = self.executor.display[1].grab()
        t_min = str(int(set_temp[program_doc]["power_min"]))
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Power min", im, t_min_convert, program_doc)

    def minimum_temp(self, program_doc, set_temp):
        self.tester.device.button[11].push(5)
        self.tester.device.button[9].push(55)
        im = self.tester.device.display[1].grab()
        t_max = str(int(set_temp[program_doc]["temp_min"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp min", im, t_max_convert, program_doc)
        self.executor.encoder[0].push()

    def maximum(self, program_doc, set_temp):  # compere maximum temperature
        self.tester.device.button[9].push(5)
        self.tester.device.button[11].push(55)
        im = self.executor.display[1].grab()
        t_max = str(int(set_temp[program_doc]["power_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Power max", im, t_max_convert, program_doc)

    def maximum_temp(self, program_doc, set_temp):
        self.tester.device.button[9].push(5)
        self.tester.device.button[11].push(55)
        im = self.tester.device.display[1].grab()
        t_max = str(int(set_temp[program_doc]["temp_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp max", im, t_max_convert, program_doc)
        self.executor.encoder[0].push()

class Time_check(test_base_factory(SET_MODEL, SET_BRAND)):
    # compere readed time with documentation
    def maxMW(self, program_doc, get_time, power):
        if power == 750:
            time_max = str(get_time[program_doc]["max_time_750"])
        elif power == 1000:
            time_max = str(get_time[program_doc]["max_time_1000"])
        else:
            time_max = str(get_time[program_doc]["max_time_0"])
        im = self.executor.display[0].grab()
        self.compare_text("Max time ", im, time_max, f"{program_doc} {power}W")

    def minimumMW(self, program_doc, get_time):
        self.tester.device.button[5].push(20)
        self.tester.device.button[7].push(30)
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["min_time"])
        #print(time_min)
        self.compare_text("Min time ", im, time_min, program_doc)

    def default(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        time_default = str(get_time[program_doc]["default_time"])
        self.compare_text("Default time ", im, time_default, program_doc)

    def minimum(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        time_min = str(get_time[program_doc]["min_time"])
        self.compare_text("Time min", im, time_min, program_doc)

    def max_time_low(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        max_time_low = str(get_time[program_doc]["max_time_low"])
        self.compare_text(
            f"Max time low temperature >= {TEMP_RANGE} ",
            im,
            max_time_low,
            program_doc,
        )

    def max_time_low_MW(self, program_doc, get_time):
        im = self.executor.display[0].grab()
        max_time_low = str(get_time[program_doc]["max_time_low"])
        self.compare_text(
            f"Max time low temperature >= {TEMP_RANGE} ",
            im,
            max_time_low,
            program_doc,
        )

    def max_time_high(self, program_doc, get_time):
       
        im = self.executor.display[0].grab()
        max_time_low = str(get_time[program_doc]["max_time_high"])
        self.compare_text(
            f"Max time temperature<{TEMP_RANGE}",
            im,
            max_time_low,
            program_doc,
        )
    def max_time_high_G650(self, program_doc, get_time):
        max_time_high = str(get_time[program_doc]["max_time_high"])
        for repeat in range(150):
            im = self.executor.display[0].grab()
            if im.read_text(MY_LOOKUP_TABLE).replace(" ","") == max_time_high:
                self.compare_text(
                    f"Max time temperature<{TEMP_RANGE}",
                    im,
                    max_time_high,
                    program_doc,
                )
                break
            else:
                self.tester.device.button[5].push(1)
            if repeat == 148:
                im = self.executor.display[0].grab()
                self.compare_text(
                    f"Max time temperature<{TEMP_RANGE}",
                    im,
                    max_time_high,
                    program_doc,
                )
    def max_time_low_G650(self, program_doc, get_time):
            max_time_low = str(get_time[program_doc]["max_time_low"])
            for repeat in range(150):
                im = self.executor.display[0].grab()
                if im.read_text(MY_LOOKUP_TABLE).replace(" ","") == max_time_low:
                    self.compare_text(
                        f"Max time low temperature >= {TEMP_RANGE} ",
                        im,
                        max_time_low,
                        program_doc,
                    )
                    break
                else:
                    self.tester.device.button[5].push(1)
                if repeat == 148:
                    self.compare_text(
                                f"Max time low temperature >= {TEMP_RANGE} ",
                                im,
                                max_time_low,
                                program_doc,
                            )
               
                


    def find_minimum(self):
        self.display_1_set_temperature_G650(str(TEMP_RANGE))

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
    if program_doc == "MICROWAVE":
        self.tester.device.button[11].push(randint(0, 2))
        sleep(0.5)
        set_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
        self.tester.device.button[7].push(randint(5, 25))
        sleep(0.5)
        set_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
        self.tester.device.button[12].push(1)
        sleep(5)
        check_system(self, program_doc)
        check_set_time(self, set_time, program_doc)
        check_heaters(self, program_doc, system_heaters)
        self.set_temp_PT1000(30)
        sleep(5)
    
    else:
        self.tester.device.button[11].push(random_parameter()[2])
        sleep(0.5)
        set_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
        self.tester.device.button[7].push(random_parameter()[3])
        sleep(0.5)
        set_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
        self.tester.device.button[12].push(1)
        sleep(5)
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

def check_time_microwave(self, program_doc, all_programsMW):
    self.tester.device.button[9].push(10)
    self.tester.device.button[5].push(6)
    for _ in range(10):
        power = int(
            self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE).replace(" ", "")
        )
        check_icon(self, 14, "Check icon time", "ON")
        Time_check.maxMW(self, program_doc, all_programsMW, power)
        self.tester.device.button[11].push(1)
        if power >= 1000:
            break


class Oven_Probake_combi_microwave(
    test_base_factory(dc.Model.COMBI_MICROWAVE, SET_BRAND)
):
    def test_00_programs_default_temperature(self):
        self.device_off_G650()
        self.set_program('pro')
        all_programs = program_temperature_PHASE_2_1(self)
        all_programsMW = program_temperature_PHASE_2_2(self)
        for index_MW, program_doc in enumerate(all_programsMW):
            check_system(self, program_doc)
            if program_doc != "MICROWAVE":
                check_icon(self, 24, "Check icon temp", "ON")
                Temperature_check.proposed(self, program_doc, all_programsMW)
                self.tester.device.button[8].push(1)
                check_icon(self, 25, "Check icon power", "ON")
                Power.proposed(self, program_doc, all_programsMW)
                self.tester.device.button[8].push(1)
            else:
                check_icon(self, 25, "Check icon power", "ON")
                Power.proposed(self, program_doc, all_programsMW)
            self.tester.device.button[3].push(1)
        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            Temperature_check.proposed(self, program_doc, all_programs)
            check_icon_temp(self)
            self.tester.device.button[3].push(1)
        self.tester.device.button[0].push(1)  
    
    def test_01_programs_max_temperature(self):
        self.device_off_G650()
        self.set_program('pro')
        all_programs = program_temperature_PHASE_2_1(self)
        all_programsMW = program_temperature_PHASE_2_2(self)
        for index_MW, program_doc in enumerate(all_programsMW):
            check_system(self, program_doc)
            if program_doc != "MICROWAVE":
                check_icon(self, 24, "Check icon temp", "ON")
                Power.maximum_temp(self, program_doc, all_programsMW)
                self.tester.device.button[8].push(1)
                check_icon(self, 25, "Check icon power", "ON")
                Power.maximum(self, program_doc, all_programsMW)
                self.tester.device.button[8].push(1)
            else:
                check_icon(self, 25, "Check icon power", "ON")
                Power.maximum(self, program_doc, all_programsMW)
            self.tester.device.button[3].push(1)
        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            Temperature_check.maximum(self, program_doc, all_programs)
            check_icon_temp(self)
            self.tester.device.button[3].push(1)
        self.tester.device.button[0].push(1)  

    def test_02_programs_min_temperature(self):
        self.device_off_G650()
        self.set_program('pro')
        all_programs = program_temperature_PHASE_2_1(self)
        all_programsMW = program_temperature_PHASE_2_2(self)
        for index_MW, program_doc in enumerate(all_programsMW):
            check_system(self, program_doc)
            if program_doc != "MICROWAVE":
                check_icon(self, 24, "Check icon temp", "ON")
                Power.minimum_temp(self, program_doc, all_programsMW)
                self.tester.device.button[8].push(1)
                check_icon(self, 25, "Check icon power", "ON")
                Power.minimum(self, program_doc, all_programsMW)
                self.tester.device.button[8].push(1)
            else:
                check_icon(self, 25, "Check icon power", "ON")
                Power.minimum(self, program_doc, all_programsMW)
            self.tester.device.button[3].push(1)
            
        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            Temperature_check.minimum(self, program_doc, all_programs)
            check_icon_temp(self)
            self.tester.device.button[3].push(1)
            
        self.tester.device.button[0].push(1) 
     
    def test_03_programs_time(self):
        self.device_off_G650()
        self.set_program('pro')
        all_programs = program_temperature_PHASE_2_1(self)
        all_programsMW = program_temperature_PHASE_2_2(self)
        for index_MW, program_doc in enumerate(all_programsMW):
            check_system(self, program_doc)
            if program_doc != "MICROWAVE":
                Time_check.default(self, program_doc, all_programsMW)
                self.display_1_set_temperature_G650(str(TEMP_RANGE))
                Time_check.max_time_high_G650(self, program_doc, all_programsMW)
                self.tester.device.button[1].push(1)
                self.tester.device.button[3].push(1)
                self.display_1_set_temperature_G650(str(TEMP_RANGE))
                self.tester.device.button[11].push(1)
                Time_check.max_time_low_G650(self, program_doc, all_programsMW)
                check_icon_time(self)
            else:
                Time_check.default(self, program_doc, all_programsMW)
                check_time_microwave(self, program_doc, all_programsMW)
            self.tester.device.button[3].push(1)

        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            Time_check.minimum(self, program_doc, all_programs)
            self.display_1_set_temperature_G650(str(TEMP_RANGE))
            self.tester.device.button[5].push(1)
            Time_check.max_time_high_G650(self, program_doc, all_programs)
            self.tester.device.button[1].push(1)
            self.tester.device.button[3].push(1)
            self.display_1_set_temperature_G650(str(TEMP_RANGE))
            self.tester.device.button[11].push(1)
            self.tester.device.button[5].push(1)
            Time_check.max_time_low_G650(self, program_doc, all_programs)
            check_icon_time(self)
            self.tester.device.button[3].push(1)
        self.tester.device.button[0].push(1)  
            

    def test_04_programs_running(self):
        self.device_off_G650()
        system_heaters = digital_box_heaters_PHASE_2()
        all_programs = program_temperature_PHASE_2_1(self)
        all_programsMW = program_temperature_PHASE_2_2(self)
        for indexMW, program_doc in enumerate(all_programsMW):
            self.set_program('pro')
            self.tester.device.button[3].push(indexMW)
            self.tester.device.button[10].push(1)
            pro_bake_running(self, program_doc, system_heaters, indexMW)
            self.tester.device.button[0].push(1)
            sleep(3)
        for index, program_doc in enumerate(all_programs):
            self.set_program('pro')
            self.tester.device.button[3].push(index + indexMW + 1)
            self.tester.device.button[10].push(1)
            pro_bake_running(self, program_doc, system_heaters)
            self.tester.device.button[0].push(1)
            sleep(3)
    
    def test_05_system_change_running(self):
        self.device_off_G650()
        for repeat in range(200):
            system_heaters = digital_box_heaters_PHASE_2()
            self.tester.device.button[0].push(1)
            sleep(1)
            self.set_program('pro')
            randIdle =randint(0,10)
            sleep(1)
            #self.tester.device.button[3].push(randIdle)
            self.tester.device.button[3].push(randIdle)
            system_idle = self.executor.icon[0].grab().system.name
            self.tester.device.button[10].push(1)
            self.tester.device.button[12].push(1)
            sleep(5)
            randRunning = randint(1,20)
            if (repeat % 2) == 0:
                self.tester.device.button[3].push(randRunning)
            else:
                self.tester.device.button[1].push(randRunning)
            sleep(3)
            system_name = self.executor.icon[0].grab().system.name
            self.text_name(f"repeat {repeat}/{randRunning}, random system idle {system_idle}, random system running {system_name}",report_create=10)
            self.check_system(system_name)
            #check_heaters(self, system_name, system_heaters)
            self.check_heaters_OFF(system_heaters, system_name)