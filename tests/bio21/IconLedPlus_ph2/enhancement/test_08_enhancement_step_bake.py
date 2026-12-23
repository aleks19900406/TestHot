import os
import sys
from unittest.case import skip
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph2 import (
    dc,
    test_base_factory,
    PARAMETER_PATH_PHASE_2,
)
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep, time
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH
from bio21.IconLedPlus_ph2.enhancement.test_00_enhancement_probake import (
    Temperature_check,
    Time_check,
    Power,
)
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION
BAKE_STEP = 10



def auto_recipes(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_2, "auto_recipes", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,  self.tester.doc.model_str))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def digital_box_heaters_PHASE_2():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase2"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def program_temperature_1(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_2, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "ALL_MODELS"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def program_temperature_2(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_2, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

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

def coutdownHourAndMinute(time1: str, time2: str):
    hour0 = time1[0:2]
    minute0 = time1[3:5]
    hour1 = time2[0:2]
    minute1 = time2[3:5]
    hour01 = str(int(hour0) - int(hour1))
    minute01 = str(int(minute0) - int(minute1))

    houradd, minuteadd = divmod(int(minute01), 60)

    hour = int(hour01) + int(houradd)
    minute = minuteadd + (hour * 60)
    min = abs(int(minute))
    return min

def sumHourAndMinute(time1: str, time2: str = "00:00"):
    hour0 = time1[0:2]
    minute0 = time1[3:5]
    hour1 = time2[0:2]
    minute1 = time2[3:5]
    hour01 = str(int(hour0) + int(hour1))
    minute01 = str(int(minute0) + int(minute1))

    houradd, minuteadd = divmod(int(minute01), 60)

    hour = int(hour01) + int(houradd)
    minute = minuteadd + (hour * 60)
    min = abs(int(minute))
    return min


def coutdowMinuteAndSecond(time1: str, time2: str):
    minute0 = time1[0:2]
    second0 = time1[3:5]
    minute1 = time2[0:2]
    second1 = time2[3:5]
    minute01 = str(int(minute0) - int(minute1))
    second01 = str(int(second0) - int(second1))
    if int(minute01) < 10:
        addmin0 = 0
    else:
        addmin0 = ""
    if int(second01) < 0:
        minute = str(int(minute01) - 1)
        second = str(60 + int(second01))
    else:
        minute = minute01
        second = second01

    if int(second) < 10:
        addsecond0 = 0

    else:
        addsecond0 = ""
    addhourMinute = f"{addmin0}{str(int(minute))}:{addsecond0}{str(int(second))}"
    return addhourMinute


def check_system(self, text, program_doc, report_create=0):
    try:
        system_name = self.executor.icon[0].grab().system.name
        self.compare_icons(
            f"System heaters {text}",
            system_name,
            program_doc,
            program_doc,
            report_create,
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
    random_time = randint(-2, 10)
    return random_program, random_system, random_temp, random_time


def check_icon(self, number, name=str, state=str):
    icon_grab = self.executor.icon[number].grab().state.name
    self.compare_icons(
        name,
        icon_grab,
        state,
        state,
    )


def set_time(self, rotate):
    self.executor.encoder[0].push(2)
    check_icon(self, 14, "Check icon time", "ON")
    self.executor.encoder[0].rotate(random_parameter()[3])
    # self.executor.encoder[0].rotate(-1)
    self.executor.encoder[0].push()
    display1 = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    return display1


def set_temp(self, rotate,system):
    self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(random_parameter()[2])
    if system[0:10] == 'MICROWAVE_':
        self.executor.encoder[0].push(2)
    else:
        self.executor.encoder[0].push()
    display2 = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    return display2


def set_preheat(self, rotate):
    self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(rotate)
    self.executor.encoder[0].push()
    icon_prehat = self.executor.icon[19].grab().state.name
    return icon_prehat


def grab_display(self, number, text, parameter_temp):
    im = self.executor.display[number].grab()
    # print("T_proposed", t_proposed, t_proposed_convert)

    self.compare_text(
        text,
        im,
        parameter_temp,
    )


def time_min(self, program_doc,programs):
    if SELECT_EXECUTOR == 1:  # UIM
        self.tester.uim.encoder[0].spin(2, 500)
        self.tester.uim.encoder[0].spin(3, -500)
    else:
        self.executor.encoder[0].rotate(15)
        self.executor.encoder[0].rotate(-120)
    self.executor.encoder[0].push()
    im = self.executor.display[0].grab()
    time_min = str(programs[program_doc]["min_time"])
    self.compare_text("Time min", im, time_min, program_doc)

def MW_time_max(self, program_doc,programs,power):
    if SELECT_EXECUTOR == 1:  # UIM
        self.tester.uim.encoder[0].spin(2, -500)
        self.tester.uim.encoder[0].spin(5, 500)
    else:
        self.executor.encoder[0].rotate(-15)
        self.executor.encoder[0].rotate(120)
    self.executor.encoder[0].push()
    im = self.executor.display[0].grab()
    if power < 750:
        time_min = str(programs[program_doc]["max_time_0"])
    else: 
        time_min = str(programs[program_doc][f"max_time_{power}"])
    self.compare_text(f"Time max ", im, time_min, program_doc)

def set_system(self, rotate):
    self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(random_parameter()[2])
    self.executor.encoder[0].push()
    system = self.executor.icon[0].grab().system.name
    return system


def set_step1(self, repeat):
    # random set time,preheat,temperature and system and check icon status
    check_icon(self, 5, "Check icon step1 idle mode", "ON")
    check_icon(self, 3, "Check icon step2 idle mode", "HALF_ON")
    system = set_system(self, repeat)
    self.executor.encoder[0].rotate(1)
    time = set_time(self, repeat)
    self.executor.encoder[0].rotate(1)
    if system != 'MICROWAVE':
        preheat_state = set_preheat(self, repeat)
        self.executor.encoder[0].rotate(1)
    else:
        preheat_state = 'OFF'
    temp = set_temp(self, repeat,system)
    if system[0:10] == 'MICROWAVE_':
        self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(1)
    
    return [time, preheat_state, temp, system]


def set_step2(self, repeat):
    # random set time,preheat,temperature and system and check icon status
    check_icon(self, 5, "Check icon step1 idle mode", "HALF_ON")
    check_icon(self, 3, "Check icon step2 idle mode", "ON")
    system = set_system(self, repeat)
    self.executor.encoder[0].rotate(1)
    time = set_time(self, repeat)
    self.executor.encoder[0].rotate(1)
    temp = set_temp(self, repeat,system)
    if system[0:10] == 'MICROWAVE_':
        self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(1)
    return [time, temp, system]


def check_parameter_step1(self, parameters_step1):
    # In running mode in step 1 check all parameters system,time,temperature and icon
    system_heaters = digital_box_heaters_PHASE_2()
    self.text_name("Running state step1", report_create=30)
    if parameters_step1[1] == "ON":  # set parameters preheat
        grab_display(self, 0, "Preheat started", "Pr ht")  ## grab display0
        # print(parameters_step1[2])
        for temp in range(
            30,
            int(parameters_step1[2].replace(" ", "")) + 50,
            10,
        ):
            self.set_temp_PT1000(temp)
            sleep(0.5)
        sleep(40)
        grab_display(self, 0, "Preheat finish", "do or")  ## grab display0
        self.open_door()
        self.close_door()
        sleep(0.5)
        time_start = time()
        if parameters_step1[3] == 'MICROWAVE':
            time_to_int = sumHourAndMinute(parameters_step1[0]) / 60
        else:
            time_to_int = sumHourAndMinute(parameters_step1[0])
        if time_to_int <= 10:
            # print("ok_preheat")
            run_parameter = f"{parameters_step1[0][3:5]}:{parameters_step1[0][0:2]}"  ## 00:06-->06:00
            check_time = coutdowMinuteAndSecond(run_parameter, "00:05")
            for count in range(10):
                if check_time == self.executor.display[0].grab().read_text(
                    MY_LOOKUP_TABLE
                ):
                    grab_display(
                        self, 0, "Time running mode", check_time
                    )  ## grab display0
                    break
                elif count >= 9:
                    grab_display(
                        self, 0, "Time running mode", check_time
                    )  ## grab display0
                    break
                sleep(0.5)
        else:
            grab_display(
                self, 0, "Time running mode", parameters_step1[0]
            )  ## grab display0
    else:
        time_start = time()
        time_to_int = sumHourAndMinute(parameters_step1[0])
        if time_to_int <= 10:
            run_parameter = f"{parameters_step1[0][3:5]}:{parameters_step1[0][0:2]}"  ## 00:06-->06:00
            check_time = coutdowMinuteAndSecond(run_parameter, "00:05")
            for count in range(10):
                if check_time == self.executor.display[0].grab().read_text(
                    MY_LOOKUP_TABLE
                ):
                    grab_display(
                        self, 0, "Time running mode", check_time
                    )  ## grab display0
                    break
                elif count >= 9:
                    grab_display(
                        self, 0, "Time running mode", check_time
                    )  ## grab display0
                    break
                sleep(0.5)
        else:
            grab_display(
                self, 0, "Time running mode", parameters_step1[0]
            )  ## grab display0

        if time_to_int > 2:
            sleep(5)
            self.check_heaters_ON(system_heaters, parameters_step1[3])
            self.check_heaters_OFF(system_heaters, parameters_step1[3])
        if parameters_step1[3] != 'MICROWAVE':
            for temp in range(30, int(parameters_step1[2].replace(" ", "")) + 50, 10):
                self.set_temp_PT1000(temp)
                sleep(0.5)
            sleep(40)
            grab_display(
                self, 1, "Temperature running mode", parameters_step1[2]
            )  ## grab display1
        else:
            grab_display(
                self, 1, "Microwave power running mode", parameters_step1[2]
            )  ## grab display1
    check_system(
        self,
        "step1",
        parameters_step1[3],
    )
    check_icon(self, 5, "Check icon step1", "ON")
    check_icon(self, 3, "Check icon step2", "HALF_ON")
    time_stop = time()
    try:
        sleep((time_to_int * 60) - (time_stop - time_start))
        # print("###############################")
        # print("step1", (time_to_int * 60) - (time_stop - time_start))
        # print("time", time_to_int)
    except ValueError:
        print("sleep negative", (time_to_int * 60) - (time_stop - time_start))
        sleep(0.1)


def check_parameter_step2(self, parameters_step2):
    # In running mode in step 1 check all parameters system,time,temperature and icon
    system_heaters = digital_box_heaters_PHASE_2()
    time_start = time()
    self.text_name("Running state step2", report_create=30)
    if parameters_step2[2] == 'MICROWAVE':
        time_to_int = sumHourAndMinute(parameters_step2[0])/ 60
    else:
        time_to_int = sumHourAndMinute(parameters_step2[0])
    if time_to_int <= 10:
        # print("ok_step2")
        run_parameter = (
            f"{parameters_step2[0][3:5]}:{parameters_step2[0][0:2]}"  ## 00:06-->06:00
        )
        check_time = coutdowMinuteAndSecond(run_parameter, "00:10")
        count = 0
        while True:
            count += 1
            if check_time == self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE):
                grab_display(self, 0, "Time running mode", check_time)  ## grab display0
                break
            elif count >= 150:
                grab_display(self, 0, "Time running mode", check_time)  ## grab display0
                break
            sleep(0.5)
    else:
        sleep(10)
        grab_display(
            self, 0, "Time running mode", parameters_step2[0]
        )  ## grab display0
    if time_to_int > 5:
        self.set_temp_PT1000(30)
        sleep(40)
        self.check_heaters_ON(system_heaters, parameters_step2[2])
        self.check_heaters_OFF(system_heaters, parameters_step2[2])
    if parameters_step2[2] != 'MICROWAVE':
        for temp in range(30, int(parameters_step2[1].replace(" ", "")) + 50, 10):
            self.set_temp_PT1000(temp)
            sleep(0.5)
        sleep(40)
        grab_display(
            self, 1, "Temperature running mode", parameters_step2[1]
        )  ## grab display1
    else:
        grab_display(
            self, 1, "Microwave power running mode", parameters_step2[1]
        )  ## grab display1
    check_system(self, "step2", parameters_step2[2])
    check_icon(self, 5, "Check icon step1", "HALF_ON")
    check_icon(self, 3, "Check icon step2", "ON")
    time_stop = time()
    try:
        sleep((time_to_int * 60) - (time_stop - time_start))
        # print("time", time_to_int)
        # print("step2", (time_to_int * 60) - (time_stop - time_start))
        # print("###############################")
    except ValueError:
        print("sleep negative", (time_to_int * 60) - (time_stop - time_start))
        sleep(0.1)

def default_parameters_MW_step1_step2(self, index, all_programs, program_doc, bake_step):
    if index != 0:
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(1)
    self.check_system(program_doc)
    Power.proposed(self, program_doc, all_programs)
    ########set MW min ##############
    self.executor.encoder[0].rotate(2)
    self.executor.encoder[0].push(1)
    Power.minimum(self, program_doc, all_programs)
    Power.maximum(self, program_doc, all_programs)
    self.executor.encoder[0].rotate(-10)
    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(-1)
    ##################################
    for _ in range(10):
        self.executor.encoder[0].push(2)
        time_min(self, program_doc,all_programs)
        self.executor.encoder[0].push(2)
        im_power = int(self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE).replace(' ', ''))
        MW_time_max(self, program_doc,all_programs,im_power)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(-1)
        if im_power >= 1000:
            break
    self.executor.encoder[0].rotate(2)
def default_parameters_step1_step2(self, index, all_programs, program_doc, bake_step):
    if bake_step == "STEP1":
        ROTATE = 2
        PREHEAT = "HALF_ON"
    elif bake_step == "STEP2":
        ROTATE = 1
        PREHEAT = "OFF"
    if index != 0:
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(1)
    self.check_system(program_doc)
    self.executor.encoder[0].rotate(1)
    self.executor.encoder[0].push(2)
    time_min(self, program_doc,all_programs)
    self.executor.encoder[0].rotate(ROTATE)
    Time_check.find_minimum(self)
    if program_doc[0:10] == 'MICROWAVE_':
        self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(-ROTATE)
    self.executor.encoder[0].push(2)
    Time_check.max_time_high(self, program_doc, all_programs)
    self.executor.encoder[0].rotate(ROTATE)
    check_icon(self, 19, "Preheat icon", PREHEAT)
    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(1)
    self.executor.encoder[0].push(1)
    if program_doc[0:10] == 'MICROWAVE_':
        self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(-ROTATE)
    self.executor.encoder[0].push(1)
    Time_check.max_time_low(self, program_doc, all_programs)
    self.executor.encoder[0].rotate(ROTATE)
    if program_doc[0:10] == 'MICROWAVE_':
        Temperature_check.minimum_MW(self, program_doc, all_programs)
        Temperature_check.maximum_MW(self, program_doc, all_programs)
    else:
        Temperature_check.minimum(self, program_doc, all_programs)
        Temperature_check.maximum(self, program_doc, all_programs)
    check_icon_temp(self)
    self.executor.encoder[0].rotate(1)


def check_begin_parameters_running(self):
    all_programs = program_temperature_1(self)
    all_programs_MW = program_temperature_2(self)
    system_heaters = digital_box_heaters_PHASE_2()
    time_start = time()
    for index, program in enumerate(all_programs_MW):
        if index == 0:
            system = program
            time_doc = all_programs_MW[program]["default_time"]
            temp = all_programs_MW[program]["power_proposed"]
    if system == 'MICROWAVE':
        time_to_int = sumHourAndMinute(str(time_doc))/60
    else:
        time_to_int = sumHourAndMinute(str(time_doc))
    print(int(time_to_int * 60))
    check_system(self, "Check system running mode", system)
    sleep(15)
    self.check_heaters_ON(system_heaters, system)
    self.check_heaters_OFF(system_heaters, system)
    self.set_temp_PT1000(230)
    sleep(30)
    grab_display(
        self, 1, "Check temperature step1", self.convert_readed_temperature(str(int(temp)))
    )
    time_stop = time()
    sleep((int(time_to_int) * 60) - (time_stop - time_start))
    time_start = time()
    for index, program in enumerate(all_programs):
        if index == 0:
            step2_program = all_programs[program]["step2"]
        if step2_program == program:
            system = program
            time_doc = all_programs[program]["default_time"]
            temp = all_programs[program]["temp_proposed"]
    time_to_int = sumHourAndMinute(str(time_doc))
    self.set_temp_PT1000(150)
    sleep(50)
    self.check_heaters_ON(system_heaters, system)
    self.check_heaters_OFF(system_heaters, system)
    self.set_temp_PT1000(230)
    sleep(30)
    grab_display(
        self, 1, "Check temperature step2", self.convert_readed_temperature(str(int(temp)))
    )
    time_stop = time()
    sleep((int(time_to_int) * 60) - (time_stop - time_start))
    sleep(30)
    self.check_program_end()



def copy_auto_recipes_step1(self, rotateEncoder, parameters_step1):
    self.executor.encoder[0].rotate(rotateEncoder)
    self.executor.encoder[0].push()
    self.tester.das.digital_out[4] = 1
    sleep(2)
    grab_display(self, 0, "Check text copy recipes", "C0 PY")
    sleep(5)
    self.tester.das.digital_out[4] = 0
    check_system(self, "Check copy system from auto recipes", parameters_step1[0])
    grab_display(self, 0, "Check copy time from auto recipes", parameters_step1[1])
    if parameters_step1[3] == "P":
        check_icon(self, 19, "Check icon preheat", "ON")
    else:
        check_icon(self, 19, "Check icon preheat", "HALF_ON")
    grab_display(
        self,
        1,
        "Check copy temperature from auto recipes",
        self.convert_readed_temperature(str(int(parameters_step1[2]))),
    )
    self.executor.button[0].push()
    sleep(3)

def copy_auto_recipes_step1_step2(
    self, rotateEncoder, parameters_step1, parameters_step2
):
    self.executor.encoder[0].rotate(rotateEncoder)
    self.executor.encoder[0].push()
    self.tester.das.digital_out[4] = 1
    sleep(2)
    grab_display(self, 0, "Check text copy recipes", "C0 PY")
    sleep(5)
    self.tester.das.digital_out[4] = 0
    check_system(self, "Check copy system step1", parameters_step1[0])
    grab_display(self, 0, "Check copy time step1", parameters_step1[1])
    if parameters_step1[3] == "P":
        check_icon(self, 19, "Check icon preheat", "ON")
    elif parameters_step1[0] == 'MICROWAVE':
        check_icon(self, 19, "Check icon preheat", "OFF")
    else:
        check_icon(self, 19, "Check icon preheat", "HALF_ON")
    grab_display(
        self,
        1,
        "Check copy temperature step1",
        self.convert_readed_temperature(str(int(parameters_step1[2]))),
    )
    sleep(2)
    self.executor.button[1].push(1)  # running start
    sleep(3)
    check_system(self, "Check copy system step2", parameters_step2[0])
    grab_display(self, 0, "Check copy time step2", parameters_step2[1])
    grab_display(
        self,
        1,
        "Check copy temperature step2",
        self.convert_readed_temperature(str(int(parameters_step2[2]))),
    )
    self.executor.button[0].push()
    sleep(3)


class Oven_step_bake_combi_microwave(
    test_base_factory(dc.Model.COMBI_MICROWAVE, SET_BRAND)
):
    def test_00_random_set_step1_and_step2(self):
        self.device_off()
        self.set_temp_PT1000(30)
        for repeat in range(BAKE_STEP):
            self.text_name(f"Stap bake repeat{repeat}", report_create=40)
            self.enter_step_bake()
            parameters_step1 = set_step1(self, repeat)
            self.executor.button[1].push(1)
            sleep(3)
            parameters_step2 = set_step2(self, repeat)
            self.executor.button[5].push(1)
            check_parameter_step1(self, parameters_step1)
            check_parameter_step2(self, parameters_step2)
            self.set_temp_PT1000(30)
            sleep(10)
            self.check_program_end()
            self.executor.button[0].push(2)
            sleep(3)
            

    def test_01_default_parameters(self):
        self.device_off()
        self.set_temp_PT1000(30)
        self.enter_step_bake()
        all_programs = program_temperature_1(self)
        MW_programs = program_temperature_2(self)
        self.text_name(f"Default parameters step1", report_create=40)
        for index_MW, MW_program_doc in enumerate(MW_programs):
            if MW_program_doc == 'MICROWAVE':
                default_parameters_MW_step1_step2(self, index_MW, MW_programs, MW_program_doc, "STEP1")
            else:
               
                default_parameters_step1_step2(
                    self, index_MW, MW_programs, MW_program_doc, "STEP1"
                )
        
        for index, program_doc in enumerate(all_programs):
            default_parameters_step1_step2(
            self, index+1, all_programs, program_doc, "STEP1"
        )   
        
        self.executor.button[1].push(1)
        sleep(4)
        self.text_name(f"Default parameters step2", report_create=40)
        #################################################################################
        for index, program_doc in enumerate(all_programs):
            default_parameters_step1_step2(self, index, all_programs, all_programs[program_doc]["step2"], "STEP2")
        
        for index_MW, MW_program_doc in enumerate(MW_programs):
            if MW_program_doc == 'MICROWAVE':
                default_parameters_MW_step1_step2(self, index_MW+1, MW_programs, MW_programs[MW_program_doc]["step2"], "STEP2")
            else:
                default_parameters_step1_step2(self, index_MW, MW_programs, MW_programs[MW_program_doc]["step2"], "STEP2")
    

    def test_03_copy_avto_recipes_to_stap_bake(self):
        self.device_off()
        sleep(3)
        all_recipes = auto_recipes(self)
        rotateEncoder = 0
        for index, main_auto in enumerate(all_recipes):
            #print(index,main_auto)
            self.set_temp_PT1000(30)
            self.enter_auto_recipes()
            sleep(1)
            if all_recipes[main_auto]["Mark"] != "":
                self.text_name(
                    f'Copy program {all_recipes[main_auto]["Mark"]}', report_create=40
                )
            if main_auto[-1] == "0":
                # print(main_auto[-1])
                time_step1 = all_recipes[main_auto]["Time"]
                system_step1 = all_recipes[main_auto]["System"]
                temp_step1 = all_recipes[main_auto]["Temp_proposed"]
                preheat_step1 = all_recipes[main_auto]["Preheat"]
                steam_step1 = all_recipes[main_auto]["Steam"]
                parameters_step1 = [
                    system_step1,
                    time_step1,
                    temp_step1,
                    preheat_step1,
                    steam_step1,
                ]
                # print("0step1", main_auto, system_step1, time_step1, temp_step1)
            elif all_recipes[main_auto]["Mark"] != "" and main_auto[-1] != "0":
                time_step1 = all_recipes[main_auto]["Time"]
                system_step1 = all_recipes[main_auto]["System"]
                temp_step1 = all_recipes[main_auto]["Temp_proposed"]
                preheat_step1 = all_recipes[main_auto]["Preheat"]
                steam_step1 = all_recipes[main_auto]["Steam"]
                parameters_step1 = [
                    system_step1,
                    time_step1,
                    temp_step1,
                    preheat_step1,
                    steam_step1,
                ]
                # print("Onestep1", main_auto, system_step1, time_step1, temp_step1)
                copy_auto_recipes_step1(self, rotateEncoder, parameters_step1)
                rotateEncoder += 1
            elif all_recipes[main_auto]["Mark"] == "" and main_auto[-1] == "1":
                system_step2 = all_recipes[main_auto]["System"]
                time_step2 = all_recipes[main_auto]["Time"]
                temp_step2 = all_recipes[main_auto]["Temp_proposed"]
                # print("step2", main_auto, system_step2, time_step2, temp_step2)
                parameters_step2 = [system_step2, time_step2, temp_step2]
                if time_step2 == "00:00":
                    copy_auto_recipes_step1(self, rotateEncoder, parameters_step1)
                else:
                    copy_auto_recipes_step1_step2(
                        self, rotateEncoder, parameters_step1, parameters_step2
                    )
                rotateEncoder += 1


