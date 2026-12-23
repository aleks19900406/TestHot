import os
from bio21.IconLedPlus_ph2.enhancement import (
    test_00_enhancement_probake as test_00_probake,
    test_01_enhancement_auto_bake as test_01_auto_bake,
    test_03_enhancement_extra_bake as test_03_extra_bake,
)
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph2 import dc, test_base_factory, PARAMETER_PATH_PHASE_2
from lib.helpers import MY_LOOKUP_TABLE
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randrange
from threading import Timer

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.COMBI_MICROWAVE
from random import *

ADAPTIVE_REPEAT = 5
running_time = 75
progExtradict = {
    0: "AquaCleaning",
    1: "Pyro",
    2: "Defrost",
    3: "KeepWarm",
    4: "PlateWarm",
}


def random_parameter():
    random_program = randint(-3, 3)
    random_system = randint(-11, 11)
    random_temp = randint(-20, 20)
    random_time = randint(0, 30)
    return random_program, random_system, random_temp, random_time


def program_extra_bake_temperature(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_2, "program_extra_bake", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def settings_menu(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_2, "settings_menu", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


class SetTime(test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)):
    def minutefix(self):
        im = self.executor.device.display[0].grab()
        minute = im.read_text()[3:5]
        self.executor.encoder[0].rotate(-int(minute))

    def minute(self):
        setMin = randrange(-30, 30, 1)
        self.executor.encoder[0].rotate(setMin)
        im = self.executor.display[0].grab()
        ic = self.executor.icon[11].grab()
        self.compare_icons("Settings menu icon", ic.state.name, "ON")
        return im.read_text(MY_LOOKUP_TABLE)[3:6]

    def hour(self):
        sethour = randrange(-30, 30, 1)
        self.executor.encoder[0].rotate(sethour)
        im = self.executor.display[0].grab()
        ic = self.executor.icon[11].grab()
        self.compare_icons("Settings menu icon", ic.state.name, "ON")
        return im.read_text(MY_LOOKUP_TABLE)[0:2]


def check_begin_text(self):
    im = self.executor.display[0].grab()
    start_text = self.convert_display_0("5Ett")
    self.compare_text("Start settings text", im, start_text)


def check_system(self, system_set):
    try:
        system = self.executor.icon[0].grab().system.name
        self.compare_icons(
            "Check set system heaters",
            system,
            system_set,
            system_set,
        )
    except ValueError:
        print("Display is OFF!! For check system heaters display must bi ON!!")


def check_temperature(self, random_temp):  # compere maximum temperature
    im = self.executor.display[1].grab()
    self.compare_text("Compare the set temperature", im, random_temp, random_temp)


def check_time(self, random_time):  # compere maximum temperature
    im = self.executor.display[0].grab()
    self.compare_text("Compare set time", im, random_time, random_time)


def alarm_time(self, random_time, AdaptSense):  # compere maximum temperature
    im = self.executor.display[0].grab()
    if AdaptSense == "ON":
        self.compare_text("Compare set alarm", im, random_time, random_time)
    else:
        self.compare_text("Compare set alarm", im, "00:00", "00:00")


def check_icon_AutoBake(self, random_AutoBake_system):
    icon_AutoBake = self.tester.device.icon[31].grab()
    icons = [icon_AutoBake[i].brightness_level for i in sorted(map(int, icon_AutoBake))]
    self.compare_icons(
        "Compare group icon AutoBake[FrozenBake,Pizza,GentleBake,AirFry]",
        icons,
        random_AutoBake_system,
        random_AutoBake_system,
    )


def check_icon_ExtraBake(self, random_ExtraBake_system):
    icon_AutoBake = self.tester.device.icon[32].grab()
    icons = [icon_AutoBake[i].brightness_level for i in sorted(map(int, icon_AutoBake))]
    self.compare_icons(
        "Compare group icon ExtraBake[Clean,Pyro,Defrost,Warming,PlateWarming]",
        icons,
        random_ExtraBake_system,
        random_ExtraBake_system,
    )


def check_pyro(self, random_level):
    im = self.executor.display[1].grab()
    self.compare_text("Compare set pyro level", im, random_level, random_level)


def mute_sound(self):
    self.settings_enter()
    self.executor.encoder[0].rotate(1)
    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(-3)
    self.executor.encoder[0].push(1)
    self.executor.button[0].push()
    sleep(3)


def pro_bake(self, AdaptSense, deviceOFF=0):
    self.text_name(
        "Pro bake",
        report_create=30,
    )
    self.executor.button[1].push()
    sleep(3)
    self.executor.button[0].push()
    sleep(3)
    self.executor.button[1].push()
    sleep(3)
    self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(random_parameter()[1])
    self.executor.encoder[0].push()
    sleep(0.2)
    system_name = self.executor.icon[0].grab().system.name
    self.executor.encoder[0].rotate(random_parameter()[2])
    self.executor.encoder[0].push()
    if system_name[:10] == 'MICROWAVE_':
        self.executor.encoder[0].push()
        display_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    else:
        display_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.encoder[0].rotate(random_parameter()[3])
    self.executor.encoder[0].push()
    sleep(0.2)
    display_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.button[5].push()
    sleep(running_time)
    if (deviceOFF % 2) == 0:
        self.device_off()
    self.executor.button[0].push()
    sleep(3)
    self.executor.button[1].push()
    sleep(3)
    if AdaptSense == "ON":
        # print(system_name,display_temp,display_time)
        check_system(self, system_name)
        check_temperature(self, display_temp)
        check_time(self, display_time)


def auto_bake(self, AdaptSense, deviceOFF=1):
    self.text_name(
        "Auto bake",
        report_create=30,
    )
    self.executor.button[1].push()
    sleep(3)
    self.executor.button[0].push()
    sleep(3)
    self.executor.button[2].push()
    sleep(3)
    self.executor.encoder[0].rotate(random_parameter()[0])
    self.executor.encoder[0].push(2)
    self.executor.encoder[0].rotate(random_parameter()[2])
    self.executor.encoder[0].push()
    self.executor.encoder[0].rotate(1)
    self.executor.encoder[0].push(2)
    self.executor.encoder[0].rotate(random_parameter()[3])
    self.executor.encoder[0].push()
    sleep(0.2)
    system_name = self.executor.icon[0].grab().system.name
    bake_system = self.tester.device.icon[31].grab()
    icons_bake = [
        bake_system[i].brightness_level for i in sorted(map(int, bake_system))
    ]
    display_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    display_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.button[5].push()
    # print(system_name,display_time,display_temp,icons_bake)
    sleep(running_time)
    if (deviceOFF % 2) == 0:
        self.device_off()
    self.executor.button[0].push()
    sleep(3)
    self.executor.button[2].push()
    sleep(3)
    self.executor.encoder[0].push()
    if AdaptSense == "ON":
        check_system(self, system_name)
        check_temperature(self, display_temp)
        check_time(self, display_time)
        check_icon_AutoBake(self, icons_bake)


def extra_bake(self, AdaptSense, deviceOFF=1):
    self.text_name(
        "Extra bake",
        report_create=30,
    )
    self.executor.button[1].push()
    sleep(3)
    self.executor.button[0].push()
    sleep(3)
    self.executor.button[3].push()
    sleep(3)
    self.executor.encoder[0].rotate(random_parameter()[0])
    self.executor.encoder[0].push()
    sleep(0.2)
    all_programs_auto_bake = program_extra_bake_temperature(self)
    extraBake_system = self.tester.device.icon[32].grab()  # group icon extra bake
    icons_ExtraBake = [
        extraBake_system[i].brightness_level for i in sorted(map(int, extraBake_system))
    ]
    count_icon = 0
    for index, icon_state in enumerate(icons_ExtraBake):
        if icon_state == 2:
            count_icon += 1
            if count_icon == 1:
                selected_extra_bake = str(progExtradict[index])
            else:
                selected_extra_bake = "Pyro"
    all_programs_auto_bake = program_extra_bake_temperature(self)
    temp = all_programs_auto_bake[selected_extra_bake]["temp_min"]
    time = all_programs_auto_bake[selected_extra_bake]["min_time"]
    if selected_extra_bake == "Pyro":
        random_level = randint(-2, 2)
        self.executor.encoder[0].rotate(random_level)
        self.executor.encoder[0].push(1)
    elif temp == "" and time == "" and selected_extra_bake != "Pyro":
        self.executor.encoder[0].push(2)
        self.executor.encoder[0].rotate(random_parameter()[2])
        self.executor.encoder[0].push(1)
    elif temp == "":
        self.executor.encoder[0].push(2)
        self.executor.encoder[0].rotate(random_parameter()[3])
        self.executor.encoder[0].push(1)
    elif time == "":
        self.executor.encoder[0].rotate(random_parameter()[2])
        self.executor.encoder[0].push(1)
    else:
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(random_parameter()[2])
        self.executor.encoder[0].push(1)
        self.executor.encoder[0].rotate(1)
        self.executor.encoder[0].push(2)
        self.executor.encoder[0].rotate(random_parameter()[3])
        self.executor.encoder[0].push(1)
    display_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    display_temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.button[5].push()
    sleep(running_time)
    if (deviceOFF % 2) == 0:
        self.device_off()
    self.executor.button[0].push()
    sleep(3)
    self.executor.button[3].push()
    sleep(3)
    self.executor.encoder[0].push()
    if AdaptSense == "ON":
        if selected_extra_bake == "Pyro":
            check_pyro(self, display_temp)
        else:
            check_temperature(self, display_temp)
        check_time(self, display_time)
        check_icon_ExtraBake(self, icons_ExtraBake)


def alarm(self, AdaptSense, deviceOFF=1):
    self.text_name(
        "Alarm",
        report_create=30,
    )
    self.executor.button[1].push()
    sleep(3)
    self.executor.button[0].push()
    sleep(3)
    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(-60)
    self.executor.encoder[0].push(2)
    self.executor.encoder[0].rotate(random_parameter()[3])
    display_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    if display_time == "00:00":
        random_time_up = randint(1, 20)
        self.executor.encoder[0].rotate(random_time_up)
    elif display_time == "29:59":
        random_time_down = randint(-1, -20)
        self.executor.encoder[0].rotate(random_time_down)
    display_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    self.executor.encoder[0].push(1)
    sleep(running_time)
    if (deviceOFF % 2) == 0:
        self.device_off()
    self.executor.encoder[0].push(2)
    self.executor.encoder[0].rotate(-60)
    self.executor.encoder[0].push(2)
    alarm_time(self, display_time, AdaptSense)
    self.executor.button[0].push()
    sleep(3)


def adaptive_sense_reset(self):
    self.tester.device.factory_reset()
    self.executor.encoder[0].push(5)
    mute_sound(self)
    self.settings_enter()
    settings_table = settings_menu(self)
    for index, settings_text in enumerate(settings_table):
        if settings_text == "Adaptive sense setting":
            self.executor.encoder[0].push(1)
            im = self.executor.display[1].grab()
            if im.read_text(MY_LOOKUP_TABLE) == self.convert_readed_temperature("0FF"):
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
                break
            else:
                self.executor.encoder[0].push(1)
                break
        self.executor.encoder[0].rotate(1)
    self.executor.button[0].push()
    sleep(3)
    self.tester.das.digital_out[1] = 1  # door close


def set_adaptive_sense_default(self):
    self.settings_enter()
    settings_table = settings_menu(self)
    for index, settings_text in enumerate(settings_table):
        if settings_text == "Adaptive sense setting":
            self.executor.encoder[0].push(1)
            im = self.executor.display[1].grab()
            if im.read_text(MY_LOOKUP_TABLE) == self.convert_readed_temperature("0FF"):
                self.executor.button[0].push()
                sleep(3)
                break
            else:
                self.executor.encoder[0].rotate(-1)
                self.executor.encoder[0].push(1)
                self.executor.button[0].push()
                sleep(3)
                break
        self.executor.encoder[0].rotate(1)


class Adaptive_sense_state_combi_microwave(
    test_base_factory(dc.Model.COMBI_MICROWAVE, dc.Brand.DEFAULT)
):
    # got to settings and set adaptive sense ON
    # got to pro bake,auto bake,extra bake and set different system time and temperature
    # after one minute device must to save settings
    # check if all settings is default mode when adaptive sense turn OFF
    # check if all settings is default mode when reset the device
    def test_00_adaptive_sense_ON(self):
        self.device_off()
        self.executor.encoder[0].push(2)
        self.executor.encoder[0].rotate(-40)
        self.executor.encoder[0].push(1)
        # sleep(15)
        self.settings_enter()
        settings_table = settings_menu(self)
        AdaptSense = "ON"
        for index, settings_text in enumerate(settings_table):
            if settings_text == "Adaptive sense setting":
                self.executor.encoder[0].push(1)
                im = self.executor.display[1].grab()
                if im.read_text(MY_LOOKUP_TABLE) == self.convert_readed_temperature(
                    "0FF"
                ):
                    self.executor.encoder[0].rotate(1)
                    self.executor.encoder[0].push(1)
                    break
                else:
                    self.executor.encoder[0].push(1)
                    break
            self.executor.encoder[0].rotate(1)
        self.executor.button[0].push()
        sleep(3)
        self.tester.das.digital_out[1] = 1  # door close
        for repeat in range(ADAPTIVE_REPEAT):
            if (repeat % 2) == 0:
                self.text_name(f"Repeat {repeat} device OFF ", report_create=40)
            else:
                self.text_name(f"Repeat {repeat} device stay ON", report_create=40)
            pro_bake(self, AdaptSense, repeat)
            auto_bake(self, AdaptSense, repeat)
            extra_bake(self, AdaptSense, repeat)
            # step_bake(self) # to do
            alarm(self, AdaptSense, repeat)

    def test_01_adaptive_sense_OFF(self):
        self.device_off()
        self.executor.encoder[0].push(2)
        self.executor.encoder[0].rotate(-60)
        self.executor.encoder[0].push(1)
        # sleep(15)
        self.settings_enter()
        settings_table = settings_menu(self)
        AdaptSense = "OFF"
        for index, settings_text in enumerate(settings_table):
            if settings_text == "Adaptive sense setting":
                self.executor.encoder[0].push(1)
                im = self.executor.display[1].grab()
                if im.read_text(MY_LOOKUP_TABLE) == self.convert_readed_temperature(
                    "0FF"
                ):
                    self.executor.encoder[0].push(1)
                    break
                else:
                    self.executor.encoder[0].rotate(-1)
                    self.executor.encoder[0].push(1)
                    break
            self.executor.encoder[0].rotate(1)
        self.executor.button[0].push()
        sleep(3)
        self.tester.das.digital_out[1] = 1  # door close
        pro_bake(self, AdaptSense)
        test_00_probake.Oven_Probake_combi_microwave.test_00_programs_default_temperature(
            self
        )
        auto_bake(self, AdaptSense)
        test_01_auto_bake.Oven_auto_bake_combi_microwave.test_00_auto_bake_temperature_default(
            self
        )
        extra_bake(self, AdaptSense)
        test_03_extra_bake.Oven_extra_bake_combi_microwave.test_00_extra_bake_temperature_default(
            self
        )
        alarm(self, AdaptSense="OFF")

    def test_02_reset_settings_adaptive_sense_ON(self):
        adaptive_sense_reset(self)
        
        test_00_probake.Oven_Probake_combi_microwave.test_00_programs_default_temperature(
            self
        )
        test_01_auto_bake.Oven_auto_bake_combi_microwave.test_00_auto_bake_temperature_default(
            self
        )
        test_03_extra_bake.Oven_extra_bake_combi_microwave.test_00_extra_bake_temperature_default(
            self
        )
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.encoder[0].push()
        im_alarm = self.tester.device.display[0].grab()
        self.compare_text("Compare alarm after reset ", im_alarm, "00:00", "00:00")
        self.executor.button[0].push()
        sleep(3)
        set_adaptive_sense_default(self)
