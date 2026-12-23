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
from threading import Timer

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION


class RepeatedTimer(object):
    def __init__(self, interval, function, *args, **kwargs):
        self._timer = None
        self.interval = interval
        self.function = function
        self.args = args
        self.kwargs = kwargs
        self.is_running = False
        self.start()

    def _run(self):
        self.is_running = False
        self.start()
        self.function(*self.args, **self.kwargs)

    def start(self):
        if not self.is_running:
            self._timer = Timer(self.interval, self._run)
            self._timer.start()
            self.is_running = True

    def stop(self):
        self._timer.cancel()
        self.is_running = False


def program_temperature(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "ALL_MODELS"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def settings_menu(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "settings_menu", "xlsx"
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


def settings_main_text(self, settings_text):
    im = self.executor.display[0].grab()
    settings_text_convert = self.convert_display_0(settings_text)
    self.compare_text("Settings main", im, settings_text_convert, report_create=30)
    ic = self.executor.icon[11].grab()
    self.compare_icons(
        "Settings icon",
        ic.state.name,
        "ON",
    )


def settings_menu_child(self, settings_menu, settings_text):
    if settings_text == "CLoc":
        im = self.executor.display[0].grab()
        settings_text_convert = self.convert_display_0(settings_menu)
        self.compare_text("Settings menu", im, settings_text_convert)
    else:
        im = self.executor.display[1].grab()
        if im.read_text(MY_LOOKUP_TABLE).strip() == "_ ―‾":
            self.compare_icons(
                "Settings menu",
                self.read_text_select_state(im, state="ON"),
                self.convert_level_intensity(settings_menu),
                settings_menu,
            )
        else:
            settings_menu_convert = self.convert_readed_temperature(settings_menu)
            self.compare_text("Settings menu", im, settings_menu_convert)
    ic = self.executor.icon[11].grab()
    self.compare_icons("Settings menu icon", ic.state.name, "ON")


def clock_settings(self):
    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(-1)
    im = self.executor.display[0].grab()
    self.compare_text("Clock set 12-hour", im, "12 hr")
    self.executor.encoder[0].push(1)
    minute = SetTime.minute(self)
    self.executor.encoder[0].push()
    hour = SetTime.hour(self)
    im = self.executor.display[1].grab()
    ic = self.executor.icon[11].grab()
    self.compare_icons("Settings menu icon ON", ic.state.name, "ON")
    if im.read_text(MY_LOOKUP_TABLE) == " A |`´|":
        convert_am = self.convert_readed_temperature("A|`´|")
        self.compare_text("Check AM", im, convert_am)
    else:
        convert_am = self.convert_readed_temperature("P|`´|")
        self.compare_text("Check PM", im, convert_am)
    self.executor.encoder[0].push()
    self.executor.button[0].push()
    sleep(3)
    im = self.executor.display[0].grab()

    self.compare_text("Check the set time", im, f"{hour}:{minute}")
    ic = self.executor.icon[11].grab()
    self.compare_icons("Settings menu icon OFF", ic.state.name, "OFF")

    self.settings_enter()
    sleep(3)
    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(1)
    im = self.executor.display[0].grab()
    self.compare_text("Clock set 24-hour", im, "24 hr")
    self.executor.encoder[0].push(1)
    self.executor.encoder[0].rotate(1)
    minute = SetTime.minute(self)
    self.executor.encoder[0].push()
    hour = SetTime.hour(self)
    ic = self.executor.icon[11].grab()
    self.compare_icons("Settings menu icon ON", ic.state.name, "ON")

    self.executor.encoder[0].push()
    self.executor.button[0].push()
    sleep(3)
    im = self.executor.display[0].grab()
    self.compare_text("Check the set time", im, f"{hour}:{minute}")
    ic = self.executor.icon[11].grab()
    self.compare_icons("Settings menu icon OFF", ic.state.name, "OFF")


def check_clock(self, settings_state):
    # time is not visible
    im = self.executor.display[0].grab()
    if settings_state == "ON":
        # print('Settings state',settings_state)
        state_display = 0
        for digit in range(0, 5, 1):
            for led in range(0, 7, 1):
                if digit == 2:
                    continue
                if im.state[digit][led].name == "ON":
                    self.compare_icons(
                        "Display state is OFF",
                        im.state[digit][led].name,
                        "OFF",
                        im.state[digit][led].name,
                    )  # all other digit
                    state_display += 1
        if im.state[digit][led].name == "ON":
            self.compare_icons(
                "Display state is OFF", im.state[2][0].name, "OFF"
            )  # check digit 2
            state_display += 1

        if state_display == 0:
            self.false_icon("All led on display is OFF", False)  # check digit 2

    elif settings_state == "OFF":
        # print('Settings state',settings_state)
        # time is visible
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE) != "     ":
            self.true_icon("Display is ON", True)  # check digit 2
        else:
            self.true_icon("Display is ON", False)  # check digit 2


def check_fast_preheat(self, fast_preheat_state):
    # time is not visible
    all_programs = program_temperature(self)
    if fast_preheat_state == "ON":
        self.executor.button[1].push()
        sleep(3)
        for index, program_doc in enumerate(all_programs):
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(index)
            self.executor.button[5].push()
            sleep(2)
            ###################################################
            im = self.executor.display[0].grab()
            start_text = self.convert_display_0("Prht")
            self.compare_text("Check text preheat", im, start_text, program_doc)
            ####################################################
            ic = self.executor.icon[19].grab()
            self.compare_icons("Preheat icon ON", ic.state.name, "ON")
            ####################################################
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[1].push()
            sleep(3)
    elif fast_preheat_state == "OFF":
        self.executor.button[1].push()
        sleep(3)
        for index, program_doc in enumerate(all_programs):
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(index)
            self.executor.button[5].push()
            sleep(2)
            ###################################################
            im = self.executor.display[0].grab()
            start_text = self.convert_display_0("Prht")
            if im.read_text(MY_LOOKUP_TABLE) == start_text:
                self.compare_text(
                    "Check text preheat text must be OFF", im, "00:00", program_doc
                )
            else:
                self.false_icon(
                    "Check text preheat text must be OFF", False, program_doc
                )
            ####################################################
            ic = self.executor.icon[19].grab()
            self.compare_icons("Preheat icon OFF", ic.state.name, "OFF")
            ####################################################
            sleep(2)
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[1].push()
            sleep(3)
    self.executor.button[0].push()
    sleep(3)


class Oven_settings_menu_multifunction(
    test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)
):
    # check settings text
    # clock settings 12-hr and 24-hr set time and check in standby mode if clock is corrected
    # check settings icon
    # check fast preheat function
    def test_00_settings_main(self):
        self.device_off()
        self.settings_enter()
        sleep(3)
        settings_table = settings_menu(self)
        for index, settings_text in enumerate(settings_table):
            # print(settings_table[settings_text]["Text"])
            settings_main_text(self, settings_table[settings_text]["Text"])
            self.executor.encoder[0].push(1)
            for index in range(4):
                if settings_table[settings_text][f"Settings_menu{index}"] == "":
                    break
                self.executor.encoder[0].rotate(-5)
                self.executor.encoder[0].rotate(index)
                settings_menu_child(
                    self,
                    settings_table[settings_text][f"Settings_menu{index}"],
                    settings_table[settings_text]["Text"],
                )
            self.executor.button[0].push(1)
            sleep(3)
            self.executor.encoder[0].rotate(1)
        self.executor.button[0].push(2)
        sleep(3)

    def test_01_clock_settings(self):
        self.device_off()
        for _ in range(30):
            self.settings_enter()
            sleep(3)
            clock_settings(self)
        self.executor.button[0].push(2)
        sleep(3)
    
    def test_02_display_ON_OFF_state(self):
        # If hide clock is ON the UI must transition to deep sleep mode after 1h,
        # to be compliant with below 450 mW consumption.
        # If hide clock is OFF the UI must transition to a low power stand-by state,
        # to be compliant with below 900 mW consumption.
        self.device_off()
        for repeat in range(6):
            self.settings_enter()
            sleep(3)
            settings_table = settings_menu(self)
            for index, settings_text in enumerate(settings_table):
                if settings_text == "Display ON/OFF state":
                    self.executor.encoder[0].push(1)
                    im = self.executor.display[1].grab()
                    if im.read_text(MY_LOOKUP_TABLE) == self.convert_readed_temperature(
                        "0FF"
                    ):
                        self.executor.encoder[0].rotate(1)
                        self.executor.encoder[0].push(1)
                        self.executor.button[0].push(1)
                        sleep(3)
                        check_clock(self, settings_state="ON")
                    else:
                        self.executor.encoder[0].rotate(-1)
                        self.executor.encoder[0].push(1)
                        self.executor.button[0].push(1)
                        sleep(3)
                        check_clock(self, settings_state="OFF")
                self.executor.encoder[0].rotate(1)
            self.executor.button[0].push(2)
            sleep(3)

    def test_03_auto_fast_preheat(self):
        self.device_off()
        for repeat in range(6):
            self.settings_enter()
            sleep(3)
            settings_table = settings_menu(self)
            for index, settings_text in enumerate(settings_table):
                if settings_text == "Auto Fast-preheat state":
                    self.executor.encoder[0].push(1)
                    im = self.executor.display[1].grab()
                    if im.read_text(MY_LOOKUP_TABLE) == self.convert_readed_temperature(
                        "0FF"
                    ):
                        self.executor.encoder[0].rotate(1)
                        self.executor.encoder[0].push(1)
                        self.executor.button[0].push(1)
                        sleep(3)
                        check_fast_preheat(self, fast_preheat_state="ON")
                    else:
                        self.executor.encoder[0].rotate(-1)
                        self.executor.encoder[0].push(1)
                        self.executor.button[0].push(1)
                        sleep(3)
                        check_fast_preheat(self, fast_preheat_state="OFF")
                self.executor.encoder[0].rotate(1)
            self.executor.button[0].push(2)
            sleep(3)

    def test_04_check_default_value(self):
        self.factory_reset()
        sleep(5)
        self.executor.encoder[0].push(5)
        self.settings_enter()
        sleep(3)
        settings_table = settings_menu(self)
        for index, settings_text in enumerate(settings_table):
            # print(settings_table[settings_text]["Text"])
            settings_main_text(self, settings_table[settings_text]["Text"])
            if settings_table[settings_text][f"Default"] == "":
                self.executor.encoder[0].rotate(1)
            else:
                settings_menu_child(
                    self,
                    settings_table[settings_text][f"Default"],
                    settings_table[settings_text]["Text"],
                )
                self.executor.encoder[0].rotate(1)
        self.executor.button[0].push(2)
        sleep(3)
        self.mute_sound_enhancement()


class Oven_settings_menu_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_settings_main(self):
        Oven_settings_menu_multifunction.test_00_settings_main(self)

    def test_01_clock_settings(self):
        Oven_settings_menu_multifunction.test_01_clock_settings(self)

    def test_02_display_ON_OFF_state(self):
        Oven_settings_menu_multifunction.test_02_display_ON_OFF_state(self)

    def test_03_auto_fast_preheat(self):
        Oven_settings_menu_multifunction.test_03_auto_fast_preheat(self)

    def test_04_check_default_value(self):
        Oven_settings_menu_multifunction.test_04_check_default_value(self)


class Oven_settings_menu_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_settings_main(self):
        Oven_settings_menu_multifunction.test_00_settings_main(self)

    def test_01_clock_settings(self):
        Oven_settings_menu_multifunction.test_01_clock_settings(self)

    def test_02_display_ON_OFF_state(self):
        Oven_settings_menu_multifunction.test_02_display_ON_OFF_state(self)

    def test_03_auto_fast_preheat(self):
        Oven_settings_menu_multifunction.test_03_auto_fast_preheat(self)

    def test_04_check_default_value(self):
        Oven_settings_menu_multifunction.test_04_check_default_value(self)


class Oven_settings_menu_steam_assist(
    test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)
):
    def test_00_settings_main(self):
        Oven_settings_menu_multifunction.test_00_settings_main(self)

    def test_01_clock_settings(self):
        Oven_settings_menu_multifunction.test_01_clock_settings(self)

    def test_02_display_ON_OFF_state(self):
        Oven_settings_menu_multifunction.test_02_display_ON_OFF_state(self)

    def test_03_auto_fast_preheat(self):
        Oven_settings_menu_multifunction.test_03_auto_fast_preheat(self)

    def test_04_check_default_value(self):
        Oven_settings_menu_multifunction.test_04_check_default_value(self)