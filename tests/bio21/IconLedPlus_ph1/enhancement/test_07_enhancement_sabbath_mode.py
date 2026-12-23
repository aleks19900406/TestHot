import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph1 import dc, test_base_factory, PARAMETER_PATH_PHASE_1
from lib.helpers import MY_LOOKUP_TABLE
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randrange
from random import *
from bio21 import RepeatedTimer

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION
time_sabbath_24h = (24 * 60 * 60) + 120  # sabbath mode 24ur
time_sabbath_72h = (72 * 60 * 60) + 120  # sabbath mode 72ur
########################time parameter treading #########################
time_change_temp = 250
time_different_combination = 1200
check_time_display = (1 * 60 * 60) + 60

###################################for test#################################
"""
time_sabbath_24h = 120
time_sabbath_72h = 120
time_change_temp = 50
time_different_combination = 70
check_time_display = 100
"""

def settings_menu(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "settings_menu", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def sabbath_mode(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "sabbath_mode", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "ALL_MODELS"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def set_random_temperature(self, settings_text):
    # set random temperature before you start the sabbath mode
    random_temp = randint(0, 15)
    self.executor.encoder[0].rotate(random_temp)


def regulate_temperature_and_open_door(self, temp_doc, light_state):
    # change temperature nad open an close the door
    for change_temp_down in range(int(float(temp_doc)), int(float(temp_doc)) - 50, -5):
        self.set_temp_PT1000(change_temp_down)
        # print("regdown", change_temp_down)
        sleep(1)
    sleep(10)
    for change_temp_up in range(change_temp_down, int(float(temp_doc)) + 10, 5):
        self.set_temp_PT1000(change_temp_up)
        # print("regup", change_temp_up)
        sleep(1)

    for time in range(0, 5):
        # print(f"open/close door{time}")
        self.tester.das.digital_out[1] = 0
        sleep(time)
        if self.tester.das.digital_in[11] != light_state:
            self.compare_icons(
                "Door open light state change",
                self.tester.das.digital_in[11],
                light_state,
            )
        else:
            self.compare_icons(
                "Door open status light not change",
                self.tester.das.digital_in[11],
                light_state,
            )
        self.tester.das.digital_out[1] = 1
        sleep(time)


def different_combination_reset(self, light_state):
    # random push and rotate encoder
    # push all button except button on/off
    ########### push button and encoder ##########
    check_icon(self,'Check wifi icon Sabbath running',1,'OFF')
    for button_number in range(1, 6):  ####### skip button T6
        # print(f"button push{button_number}")
        self.buttonLongPress("T2")
        self.buttonLongPress("T3")
        self.buttonLongPress("T4")
        self.executor.button[button_number].push()
        rand_push = randrange(1, 20, 1)
        self.executor.encoder[0].push(rand_push)
        rand_rotate = randrange(-30, 30, 1)
        self.executor.encoder[0].rotate(rand_rotate)
        if self.tester.das.digital_in[11] != light_state:
            self.compare_icons(
                "Button push rotate encoder light state change",
                self.tester.das.digital_in[11],
                light_state,
            )
        else:
            self.compare_icons(
                "Button push rotate encoder status light not change",
                self.tester.das.digital_in[11],
                light_state,
            )
        sleep(1)


def check_display_time_24hr(self):
    # Check if time counting down when sabbath mode working
    global sabbath_24h
    im = self.executor.display[0].grab()
    if sabbath_24h < 10:
        sabbath_24h_convert = f"0{str(sabbath_24h)}"
        self.compare_text(
            "Check time sabbath",
            im,
            f"{str(sabbath_24h_convert)}:hr",
        )

    else:
        self.compare_text(
            "Check time sabbath",
            im,
            f"{str(sabbath_24h)}:hr",
        )
    sabbath_24h -= 1


def check_display_time_72hr(self):
    # Check if time counting down when sabbath mode working
    global sabbath_72h
    im = self.executor.display[0].grab()
    if sabbath_72h < 10:
        sabbath_72h_convert = f"0{str(sabbath_72h)}"
        self.compare_text(
            "Check time sabbath",
            im,
            f"{str(sabbath_72h_convert)}:hr",
        )

    else:
        self.compare_text(
            "Check time sabbath",
            im,
            f"{str(sabbath_72h)}:hr",
        )
    # print("check time")
    sabbath_72h -= 1

def wifi_on(self):
    self.settings_enter()
    self.executor.encoder[0].rotate(9)
    self.executor.encoder[0].push(2)
    self.executor.encoder[0].rotate(1)
    self.executor.encoder[0].push(1)
    self.executor.button[0].push(2)
    check_icon(self,'Set wifi icon ON',1,'ON')
    sleep(5)
    
def check_icon(self,text,icon_number,state):
    icon_wifi = self.executor.icon[icon_number].grab()
    self.compare_icons(
        text,
        icon_wifi.state.name,
        state,
        state,
    )
class Temperature_check(
    test_base_factory(SET_MODEL, SET_BRAND)
):  # compere readed temperature with documentation
    def set_random_temperature(self, settings_text):
        random_temp = randint(0, 15)
        self.executor.encoder[0].rotate(random_temp)
        im = self.executor.display[1].grab()
        return im.read_text(MY_LOOKUP_TABLE).replace(" ", "")

    def minimum(self, settings_text):  # compere minimum temperature
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(2, -500)
        else:
            self.executor.encoder[0].rotate(20)
            self.executor.encoder[0].rotate(-30)
        im = self.executor.display[1].grab()
        t_min = str(int(settings_text["temp_min"]))
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Temp min", im, t_min_convert, "Sabbath mode")

    def maximum(self, settings_text):  # compere maximum temperature
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(3, 500)
        else:
            self.executor.encoder[0].rotate(-20)
            self.executor.encoder[0].rotate(30)
        im = self.executor.display[1].grab()
        t_max = str(int(settings_text["temp_max"]))
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp max", im, t_max_convert, "Sabbath mode")


class Time_check(test_base_factory(SET_MODEL, SET_BRAND)):
    # compere readed time with documentation
    def minimum(self, program_doc):

        self.executor.encoder[0].rotate(-5)
        im = self.executor.display[0].grab()
        time_min = str(program_doc["min_time"])
        self.compare_text("Time min", im, time_min, "Sabbath mode")

    def maximum(self, program_doc):
        self.executor.encoder[0].rotate(5)
        im = self.executor.display[0].grab()
        max_time_low = str(program_doc["max_time"])
        self.compare_text(
            f"Max time",
            im,
            max_time_low,
            "Sabbath mode",
        )


class Settings_Sabbath_menu_multifunction(
    test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)
):
    # set to settings and set sabbath mode
    # check max and min time an temperature
    # when sabbath mode is activated check time every 1h
    # when sabbath mode running every few minutes push button,
    # rotate and push encoder
    # check end time when program is finish
    def test_00_sabbath_mode_24hr_light_ON(self):
        global sabbath_24h
        sabbath_24h = 24
        self.device_off()
        self.settings_enter()
        settings_table = settings_menu(self)
        sabbath_table = sabbath_mode(self)
        if self.tester.das.digital_in[11] == False:
            self.executor.button[4].push()
            light_state = True
        else:
            light_state = True
        for index, settings_text in enumerate(settings_table):
            if settings_text == "Sabbath state":
                self.executor.encoder[0].push(1)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
                im = self.executor.display[1].grab()
                self.compare_text(
                    "Check text sabbath",
                    im,
                    self.convert_readed_temperature(
                        sabbath_table["Sabbath mode"]["Text"]
                    ),
                )
                Time_check.minimum(self, sabbath_table["Sabbath mode"])
                Time_check.maximum(self, sabbath_table["Sabbath mode"])
                self.executor.encoder[0].rotate(-2)
                self.executor.encoder[0].push(2)  # set 24ur
                Temperature_check.maximum(self, sabbath_table["Sabbath mode"])
                Temperature_check.minimum(self, sabbath_table["Sabbath mode"])
                Temperature_set = Temperature_check.set_random_temperature(
                    self, sabbath_table["Sabbath mode"]
                )
                self.executor.encoder[0].push(1)
                self.executor.button[5].push()
                break

            self.executor.encoder[0].rotate(1)
        check_display_time_24hr(self)
        check_time_sabbath = RepeatedTimer(
            check_time_display, check_display_time_24hr, self
        )
        check_time_sabbath.start()
        change_PT1000 = RepeatedTimer(
            time_change_temp,
            regulate_temperature_and_open_door,
            self,
            Temperature_set,
            light_state,
        )
        change_PT1000.start()
        try_reset_sabbath = RepeatedTimer(
            time_different_combination, different_combination_reset, self, light_state
        )
        try_reset_sabbath.start()
        for clock_time in range(time_sabbath_24h):
            # print(clock_time)
            if clock_time == (time_sabbath_24h - 1200):
                change_PT1000.stop()
                try_reset_sabbath.stop()
                check_time_sabbath.stop()
            sleep(1)
        self.check_program_end()
        self.executor.button[0].push(3)

    def test_01_sabbath_mode_24hr_light_OFF(self):
        global sabbath_24h
        sabbath_24h = 24
        self.device_off()
        self.settings_enter()
        settings_table = settings_menu(self)
        sabbath_table = sabbath_mode(self)
        if self.tester.das.digital_in[11] == True:
            self.executor.button[4].push()
            light_state = False
        else:
            light_state = False
        for index, settings_text in enumerate(settings_table):
            if settings_text == "Sabbath state":
                self.executor.encoder[0].push(1)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
                im = self.executor.display[1].grab()
                self.compare_text(
                    "Check text sabbath",
                    im,
                    self.convert_readed_temperature(
                        sabbath_table["Sabbath mode"]["Text"]
                    ),
                )
                Time_check.minimum(self, sabbath_table["Sabbath mode"])
                Time_check.maximum(self, sabbath_table["Sabbath mode"])
                self.executor.encoder[0].rotate(-2)
                self.executor.encoder[0].push(2)  # set 24ur
                Temperature_check.maximum(self, sabbath_table["Sabbath mode"])
                Temperature_check.minimum(self, sabbath_table["Sabbath mode"])
                Temperature_set = Temperature_check.set_random_temperature(
                    self, sabbath_table["Sabbath mode"]
                )
                self.executor.encoder[0].push(1)
                self.executor.button[5].push()
                break
            self.executor.encoder[0].rotate(1)
        check_display_time_24hr(self)
        check_time_sabbath = RepeatedTimer(
            check_time_display, check_display_time_24hr, self
        )
        check_time_sabbath.start()
        change_PT1000 = RepeatedTimer(
            time_change_temp,
            regulate_temperature_and_open_door,
            self,
            Temperature_set,
            light_state,
        )
        change_PT1000.start()
        try_reset_sabbath = RepeatedTimer(
            time_different_combination, different_combination_reset, self, light_state
        )
        try_reset_sabbath.start()
        for clock_time in range(time_sabbath_24h):
            # print(clock_time)
            if clock_time == (time_sabbath_24h - 1200):
                change_PT1000.stop()
                try_reset_sabbath.stop()
                check_time_sabbath.stop()
            sleep(1)
        self.check_program_end()
        self.executor.button[0].push(3)

    def test_02_sabbath_mode_72hr_light_ON(self):
        global sabbath_72h
        sabbath_72h = 72
        self.device_off()
        self.settings_enter()
        settings_table = settings_menu(self)
        sabbath_table = sabbath_mode(self)
        if self.tester.das.digital_in[11] == False:
            self.executor.button[4].push()
            light_state = True
        else:
            light_state = True
        for index, settings_text in enumerate(settings_table):
            if settings_text == "Sabbath state":
                self.executor.encoder[0].push(1)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
                im = self.executor.display[1].grab()
                self.compare_text(
                    "Check text sabbath",
                    im,
                    self.convert_readed_temperature(
                        sabbath_table["Sabbath mode"]["Text"]
                    ),
                )
                Time_check.minimum(self, sabbath_table["Sabbath mode"])
                Time_check.maximum(self, sabbath_table["Sabbath mode"])
                self.executor.encoder[0].rotate(2)
                self.executor.encoder[0].push(2)  # set 24ur
                Temperature_check.maximum(self, sabbath_table["Sabbath mode"])
                Temperature_check.minimum(self, sabbath_table["Sabbath mode"])
                Temperature_set = Temperature_check.set_random_temperature(
                    self, sabbath_table["Sabbath mode"]
                )
                self.executor.encoder[0].push(1)
                self.executor.button[5].push()
                break
            self.executor.encoder[0].rotate(1)
        check_display_time_72hr(self)
        check_time_sabbath = RepeatedTimer(
            check_time_display, check_display_time_72hr, self
        )
        check_time_sabbath.start()
        change_PT1000 = RepeatedTimer(
            time_change_temp,
            regulate_temperature_and_open_door,
            self,
            Temperature_set,
            light_state,
        )
        change_PT1000.start()
        try_reset_sabbath = RepeatedTimer(
            time_different_combination, different_combination_reset, self, light_state
        )
        try_reset_sabbath.start()
        for clock_time in range(time_sabbath_72h):
            # print(clock_time)
            if clock_time == (time_sabbath_72h - 1200):
                change_PT1000.stop()
                try_reset_sabbath.stop()
                check_time_sabbath.stop()
            sleep(1)
        self.check_program_end()
        self.executor.button[0].push(3)

    def test_03_sabbath_mode_72hr_light_OFF(self):
        global sabbath_72h
        sabbath_72h = 72
        self.device_off()
        self.settings_enter()
        settings_table = settings_menu(self)
        sabbath_table = sabbath_mode(self)
        if self.tester.das.digital_in[11] == True:
            self.executor.button[4].push()
            light_state = False
        else:
            light_state = False
        for index, settings_text in enumerate(settings_table):
            if settings_text == "Sabbath state":
                self.executor.encoder[0].push(1)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
                im = self.executor.display[1].grab()
                self.compare_text(
                    "Check text sabbath",
                    im,
                    self.convert_readed_temperature(
                        sabbath_table["Sabbath mode"]["Text"]
                    ),
                )
                Time_check.minimum(self, sabbath_table["Sabbath mode"])
                Time_check.maximum(self, sabbath_table["Sabbath mode"])
                self.executor.encoder[0].rotate(2)
                self.executor.encoder[0].push(2)  # set 24ur
                Temperature_check.maximum(self, sabbath_table["Sabbath mode"])
                Temperature_check.minimum(self, sabbath_table["Sabbath mode"])
                Temperature_set = Temperature_check.set_random_temperature(
                    self, sabbath_table["Sabbath mode"]
                )
                self.executor.encoder[0].push(1)
                self.executor.button[5].push()
                break
            self.executor.encoder[0].rotate(1)
        check_display_time_72hr(self)
        check_time_sabbath = RepeatedTimer(
            check_time_display, check_display_time_72hr, self
        )
        check_time_sabbath.start()
        change_PT1000 = RepeatedTimer(
            time_change_temp,
            regulate_temperature_and_open_door,
            self,
            Temperature_set,
            light_state,
        )
        change_PT1000.start()
        try_reset_sabbath = RepeatedTimer(
            time_different_combination, different_combination_reset, self, light_state
        )
        try_reset_sabbath.start()
        for clock_time in range(time_sabbath_72h):
            # print(clock_time)
            if clock_time == (time_sabbath_72h - 1200):
                change_PT1000.stop()
                try_reset_sabbath.stop()
                check_time_sabbath.stop()
            sleep(1)
        self.check_program_end()
        self.executor.button[0].push(3)


class Settings_Sabbath_menu_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_sabbath_mode_24hr_light_ON(self):
        Settings_Sabbath_menu_multifunction.test_00_sabbath_mode_24hr_light_ON(self)

    def test_01_sabbath_mode_24hr_light_OFF(self):
        Settings_Sabbath_menu_multifunction.test_01_sabbath_mode_24hr_light_OFF(self)

    def test_02_sabbath_mode_72hr_light_ON(self):
        Settings_Sabbath_menu_multifunction.test_02_sabbath_mode_72hr_light_ON(self)

    def test_03_sabbath_mode_72hr_light_OFF(self):
        Settings_Sabbath_menu_multifunction.test_03_sabbath_mode_72hr_light_OFF(self)


class Settings_Sabbath_menu_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_sabbath_mode_24hr_light_ON(self):
        Settings_Sabbath_menu_multifunction.test_00_sabbath_mode_24hr_light_ON(self)

    def test_01_sabbath_mode_24hr_light_OFF(self):
        Settings_Sabbath_menu_multifunction.test_01_sabbath_mode_24hr_light_OFF(self)

    def test_02_sabbath_mode_72hr_light_ON(self):
        Settings_Sabbath_menu_multifunction.test_02_sabbath_mode_72hr_light_ON(self)

    def test_03_sabbath_mode_72hr_light_OFF(self):
        Settings_Sabbath_menu_multifunction.test_03_sabbath_mode_72hr_light_OFF(self)


class Settings_Sabbath_menu_steam_assist(
    test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)
):
    def test_00_sabbath_mode_24hr_light_ON(self):
        Settings_Sabbath_menu_multifunction.test_00_sabbath_mode_24hr_light_ON(self)

    def test_01_sabbath_mode_24hr_light_OFF(self):
        Settings_Sabbath_menu_multifunction.test_01_sabbath_mode_24hr_light_OFF(self)

    def test_02_sabbath_mode_72hr_light_ON(self):
        Settings_Sabbath_menu_multifunction.test_02_sabbath_mode_72hr_light_ON(self)

    def test_03_sabbath_mode_72hr_light_OFF(self):
        Settings_Sabbath_menu_multifunction.test_03_sabbath_mode_72hr_light_OFF(self)

class Settings_Sabbath_menu_steam_assist_WIFI(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    
    def test_00_sabbath_mode_24hr_light_ON(self):
        global sabbath_24h
        sabbath_24h = 24
        self.device_off()
        ##### wifi ON#######
        wifi_on(self)
        self.settings_enter()
        settings_table = settings_menu(self)
        sabbath_table = sabbath_mode(self)
        if self.tester.das.digital_in[11] == False:
            self.executor.button[4].push()
            light_state = True
        else:
            light_state = True
        for index, settings_text in enumerate(settings_table):
            if settings_text == "Sabbath state":
                self.executor.encoder[0].push(1)
                self.executor.encoder[0].rotate(1)
                self.executor.encoder[0].push(1)
                im = self.executor.display[1].grab()
                self.compare_text(
                    "Check text sabbath",
                    im,
                    self.convert_readed_temperature(
                        sabbath_table["Sabbath mode"]["Text"]
                    ),
                )
                Time_check.minimum(self, sabbath_table["Sabbath mode"])
                Time_check.maximum(self, sabbath_table["Sabbath mode"])
                self.executor.encoder[0].rotate(-2)
                self.executor.encoder[0].push(2)  # set 24ur
                Temperature_check.maximum(self, sabbath_table["Sabbath mode"])
                Temperature_check.minimum(self, sabbath_table["Sabbath mode"])
                Temperature_set = Temperature_check.set_random_temperature(
                    self, sabbath_table["Sabbath mode"]
                )
                self.executor.encoder[0].push(1)
                self.executor.button[5].push()
                break

            self.executor.encoder[0].rotate(1)
        sleep(40)
        check_icon(self,'Check wifi icon Sabbath at the beginning',1,'OFF')
        check_display_time_24hr(self)
        check_time_sabbath = RepeatedTimer(
            check_time_display, check_display_time_24hr, self
        )
        check_time_sabbath.start()
        change_PT1000 = RepeatedTimer(
            time_change_temp,
            regulate_temperature_and_open_door,
            self,
            Temperature_set,
            light_state,
        )
        change_PT1000.start()
        try_reset_sabbath = RepeatedTimer(
            time_different_combination, different_combination_reset, self, light_state
        )
        try_reset_sabbath.start()
        for clock_time in range(time_sabbath_24h):
            # print(clock_time)
            if clock_time == (time_sabbath_24h-1200): #time_sabbath_24h - 1200
                change_PT1000.stop()
                try_reset_sabbath.stop()
                check_time_sabbath.stop()
            sleep(1)
        self.check_program_end()
        sleep(10)
        check_icon(self,'Check wifi icon sabbath finish',1,'ON')
        self.executor.button[0].push(3)
        sleep(30)
        check_icon(self,'Check wifi icon sabbath finish',1,'ON')