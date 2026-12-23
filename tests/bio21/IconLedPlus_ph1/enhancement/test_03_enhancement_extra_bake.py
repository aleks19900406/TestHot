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


def digital_box_heaters_PHASE_1():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase1"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def program_extra_bake_temperature_PHASE_1(
    self,
):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "program_extra_bake", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


class Temperature_check:  # compere readed temperature with documentation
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
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(2, -500)
        else:
            self.executor.encoder[0].rotate(10)
            self.executor.encoder[0].rotate(-20)
        self.executor.encoder[0].push()
        im = self.executor.display[1].grab()
        t_min = str(int(set_temp[program_doc]["temp_min"]))
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Temp min", im, t_min_convert, program_doc)

    def maximum(self, program_doc, set_temp):  # compere maximum temperature
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(5, 500)
        else:
            self.executor.encoder[0].rotate(-20)
            self.executor.encoder[0].rotate(30)
        self.executor.encoder[0].push()
        im = self.executor.display[1].grab()
        t_max = str(int(set_temp[program_doc]["temp_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp max", im, t_max_convert, program_doc)

    def level_default(self, program_doc, set_temp):
        im = self.executor.display[1].grab()
        L_default = str(set_temp[program_doc]["Level2"])

        L_proposed_convert = self.convert_level_intensity(L_default)
        self.compare_icons(
            "Level_default",
            self.read_text_select_state(im, "ON"),
            L_proposed_convert,
            program_doc,
        )


class Time_check:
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
            self.tester.uim.encoder[0].spin(5, 500)
        else:
            self.executor.encoder[0].rotate(-15)
            self.executor.encoder[0].rotate(100)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        time_max = str(get_time[program_doc]["max_time_high"])
        self.compare_text("Time max", im, time_max, program_doc)


def check_system(self, program_doc):
    system_name = self.executor.icon[0].grab().system.name
    self.compare_icons(
        "System heaters",
        system_name,
        program_doc,
        program_doc,
        report_create=25,
    )


def extras_bake(self):
    self.executor.button[1].push()
    sleep(3)
    self.executor.button[0].push()
    sleep(3)
    self.executor.button[3].push()
    sleep(3)


def check_pyro_level(self, program_doc, parameters):

    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(-3)
    for index in range(1, 4):
        im = self.executor.display[1].grab()

        L_default = str(parameters[program_doc][f"Level{index}"])
        L_proposed_convert = self.convert_level_intensity(L_default)
        self.compare_icons(
            f"Level_{index}",
            self.read_text_select_state(im, "ON"),
            L_proposed_convert,
            program_doc,
        )
        if index == 1:
            im = self.executor.display[0].grab()
            time_min = str(parameters[program_doc]["min_time"])
            self.compare_text("Time min", im, time_min, program_doc)
        elif index == 2:
            im = self.executor.display[0].grab()
            time_min = str(parameters[program_doc]["proposed_time"])
            self.compare_text("Time proposed", im, time_min, program_doc)
        elif index == 3:
            im = self.executor.display[0].grab()
            time_min = str(parameters[program_doc]["max_time_high"])
            self.compare_text("Time max", im, time_min, program_doc)
        self.executor.encoder[0].rotate(1)
        sleep(2)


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
        "HALF_ON",
        "HALF_ON",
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


def check_icons(self, number, name=str, state=str):
    groop_icons = self.tester.device.icon[number].grab()
    icons = [groop_icons[i].brightness_level for i in sorted(map(int, groop_icons))]
    self.compare_icons(
        name,
        icons,
        state,
        state,
    )


def check_icon(self, number, name=str, state=str):
    groop_icon = self.tester.device.icon[number].grab().name
    self.compare_icons(
        name,
        groop_icon,
        state,
        state,
    )


def extra_bake_running(self, program_doc, index, get_extra_bake, system_heaters):
    self.text_name(f"Program {program_doc}", report_create=30)
    icon_list = [1, 1, 1, 1]
    set_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    if (
        self.tester.doc.model_str == "PYRO_STEAM_ASSIST"
        or self.tester.doc.model_str == "PYRO"
    ):
        set_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
        icon_list[index] = -1
        check_icons(self, 33, "Program extra state idle mode[Pyro,Defrost,Warming,Plate warming]", icon_list)
    else:
        icon_list[index] = -1
        check_icons(self, 34, "Program extra state idle mode[Clean,Defrost,Warming,Plate warming]", icon_list)
    
    set_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.button[5].push()
    sleep(5)
    if (
        get_extra_bake[program_doc]["System"] == "MICROWAVE"
        or coutdownHourAndMinute(set_time, "00:00") <= 10
    ):
        timeMW = oddminMW(set_time, "00:10")
        for _ in range(30):
            read_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
            if timeMW == read_time:
                check_set_time(self, timeMW, program_doc)
                break
            sleep(0.2)
    else:
        check_set_time(self, set_time, program_doc)
    if (
        self.tester.doc.model_str == "PYRO_STEAM_ASSIST"
        or self.tester.doc.model_str == "PYRO"
    ):
        icon_list[index] = 2
        check_icons(self, 33, "Program extra state running mode[Pyro,Defrost,Warming,Plate warming]", icon_list)
    else:
        icon_list[index] = 2
        check_icons(self, 34, "Program extra state running mode[Clean,Defrost,Warming,Plate warming]", icon_list)
    check_heaters(self, get_extra_bake[program_doc]["System"], system_heaters)
    if get_extra_bake[program_doc]["temp_proposed"] != "":
        for temp in range(
            20, int(float(str(get_extra_bake[program_doc]["temp_proposed"]))) + 80, 10
        ):
            self.set_temp_PT1000(temp)
            sleep(0.5)
        sleep(90)
        check_set_temp(self, set_temp, program_doc)
    self.set_temp_PT1000(20)


class Oven_extra_bake_multifunction(
    test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)
):
    def test_00_extra_bake_temperature_default(self):
        self.device_off()
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for program_doc in all_programs_auto_bake:
            if program_doc != "Defrost":
                check_icon_temp(self)
                Temperature_check.proposed(self, program_doc, all_programs_auto_bake)
            self.executor.encoder[0].rotate(1)

    def test_01_extra_bake_temperature_min(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            self.executor.encoder[0].rotate(index)
            if all_programs_auto_bake[program_doc]["temp_min"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.minimum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["min_time"] != "":
                check_icon_time(self)
                self.executor.encoder[0].push(3)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)
    
    def test_02_extra_bake_temperature_max(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            self.executor.encoder[0].rotate(index)
            if all_programs_auto_bake[program_doc]["temp_max"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.maximum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["max_time_high"] != "":
                check_icon_time(self)
                self.executor.encoder[0].push(3)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)


    def test_03_extra_bake_running_mode(self):
        self.device_off()
        extras_bake(self)
        self.set_temp_PT1000(20)

        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        system_heaters = digital_box_heaters_PHASE_1()
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.encoder[0].rotate(index)
            extra_bake_running(
                self, program_doc, index, all_programs_auto_bake, system_heaters
            )
            extras_bake(self)


class Oven_extra_bake_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_extra_bake_temperature_default(self):
        self.device_off()
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for program_doc in all_programs_auto_bake:
            if program_doc == "Pyro":
                Temperature_check.level_default(
                    self, program_doc, all_programs_auto_bake
                )
            elif program_doc != "Defrost":
                Temperature_check.proposed(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
            Time_check.proposed(self, program_doc, all_programs_auto_bake)
            self.executor.encoder[0].rotate(1)

    def test_01_extra_bake_temperature_min(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            sleep(3)
            self.executor.encoder[0].rotate(index)
            if program_doc == "Pyro":
                check_pyro_level(self, program_doc, all_programs_auto_bake)
                continue
            if all_programs_auto_bake[program_doc]["temp_min"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.minimum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                check_icon_time(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["min_time"] != "":
                self.executor.encoder[0].push(3)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)

    def test_02_extra_bake_temperature_max(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            sleep(3)
            self.executor.encoder[0].rotate(index)
            if program_doc == "Pyro":
                continue
            if all_programs_auto_bake[program_doc]["temp_max"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.maximum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                check_icon_time(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["max_time_high"] != "":
                check_icon_time(self)
                self.executor.encoder[0].push(3)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)

    def test_03_extra_bake_running_mode(self):
        Oven_extra_bake_multifunction.test_03_extra_bake_running_mode(self)


class Oven_extra_bake_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_extra_bake_temperature_default(self):
        self.device_off()
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for program_doc in all_programs_auto_bake:
            if program_doc == "Pyro":
                Temperature_check.level_default(
                    self, program_doc, all_programs_auto_bake
                )
            elif program_doc != "Defrost":
                Temperature_check.proposed(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
            Time_check.proposed(self, program_doc, all_programs_auto_bake)
            self.executor.encoder[0].rotate(1)

    def test_01_extra_bake_temperature_min(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            sleep(3)
            self.executor.encoder[0].rotate(index)
            if program_doc == "Pyro":
                check_pyro_level(self, program_doc, all_programs_auto_bake)
                continue
            if all_programs_auto_bake[program_doc]["temp_min"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.minimum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                check_icon_time(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["min_time"] != "":
                check_icon_time(self)
                self.executor.encoder[0].push(3)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)

    def test_02_extra_bake_temperature_max(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            sleep(3)
            self.executor.encoder[0].rotate(index)
            if program_doc == "Pyro":
                continue
            if all_programs_auto_bake[program_doc]["temp_max"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.maximum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                check_icon_time(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["max_time_high"] != "":
                check_icon_time(self)
                self.executor.encoder[0].push(3)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)

    def test_03_extra_bake_running_mode(self):
        Oven_extra_bake_multifunction.test_03_extra_bake_running_mode(self)


class Oven_extra_bake_steam_assist(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test_00_extra_bake_temperature_default(self):
        self.device_off()
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for program_doc in all_programs_auto_bake:
            if program_doc != "Defrost":
                check_icon_temp(self)
                Temperature_check.proposed(self, program_doc, all_programs_auto_bake)
            Time_check.proposed(self, program_doc, all_programs_auto_bake)
            self.executor.encoder[0].rotate(1)

    def test_01_extra_bake_temperature_min(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            sleep(3)
            self.executor.encoder[0].rotate(index)
            if all_programs_auto_bake[program_doc]["temp_min"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.minimum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                check_icon_time(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["min_time"] != "":
                check_icon_time(self)
                self.executor.encoder[0].push(3)
                Time_check.minimum(self, program_doc, all_programs_auto_bake)

    def test_02_extra_bake_temperature_max(self):
        extras_bake(self)
        all_programs_auto_bake = program_extra_bake_temperature_PHASE_1(self)
        for index, program_doc in enumerate(all_programs_auto_bake):
            self.executor.button[3].push()
            sleep(3)
            self.executor.encoder[0].rotate(index)
            if all_programs_auto_bake[program_doc]["temp_max"] != "":
                self.executor.encoder[0].push(2)
                Temperature_check.maximum(self, program_doc, all_programs_auto_bake)
                check_icon_temp(self)
                check_icon_time(self)
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(2)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)
                continue
            elif all_programs_auto_bake[program_doc]["max_time_high"] != "":
                check_icon_time(self)
                self.executor.encoder[0].push(3)
                Time_check.maximum(self, program_doc, all_programs_auto_bake)

    def test_03_extra_bake_running_mode(self):
        Oven_extra_bake_multifunction.test_03_extra_bake_running_mode(self)
