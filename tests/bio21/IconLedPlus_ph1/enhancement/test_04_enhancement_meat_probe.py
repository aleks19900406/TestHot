import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph1 import dc, test_base_factory, PARAMETER_PATH_PHASE_1
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION

FOOD_PROBE_TEMP_MAX = 210
FOOD_PROBE_TEMP_MIN = 100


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


def check_meat_probe(self):
    sleep(2)
    im = self.tester.device.display[0].grab()
    food_probe_text = "5E n5"
    self.compare_text("Meat probe text", im, food_probe_text)
    # Meat probe
    self.executor.encoder[0].rotate(-1)
    im = self.tester.device.display[1].grab()
    self.compare_text("Meat probe state", im, self.convert_readed_temperature("0FF"))
    self.executor.encoder[0].rotate(-1)
    im = self.tester.device.display[1].grab()
    self.compare_text("Meat probe state", im, self.convert_readed_temperature("0n"))
    self.executor.encoder[0].push(1)
    icon_food_probe = self.executor.icon[13].grab()  # food probe icon
    self.compare_icons(
        "Icon meat probe",
        icon_food_probe.state.name,
        "ON",
        "ON",
    )


def check_meat_probe_running(self):
    self.set_temp_meat_probe(30)
    self.executor.button[5].push()
    sleep(5)
    self.meat_probe_activate()
    sleep(5)
    self.executor.encoder[0].push(2)
    self.executor.encoder[0].rotate(10)
    sleep(5)
    im = self.tester.device.display[0].grab()
    food_probe_text = "5E n5"
    if im.read_text(MY_LOOKUP_TABLE) == food_probe_text:
        self.true_icon(
            "Meat probe is activated",
            False,
        )
    else:
        self.true_icon(
            "Meat probe is not activated",
            True,
        )
    self.executor.button[0].push()
    self.tester.das.digital_out[2] = 0  # food probe switch


def check_meat_probe_other(self):
    self.set_temp_meat_probe(30)
    sleep(5)
    self.meat_probe_activate()
    check_meat_probe(self)
    self.tester.das.digital_out[2] = 0  # food probe switch


class Temperature_check(
    test_base_factory(SET_MODEL, SET_BRAND)
):  # compere readed temperature with documentation
    def proposed(self, program_doc):
        im = self.executor.display[1].grab()
        set_temp = program_temperature(self)
        t_proposed = str(int(set_temp[program_doc]["temp_proposed"]))
        if t_proposed >= str(FOOD_PROBE_TEMP_MAX):
            t_proposed = str(FOOD_PROBE_TEMP_MAX)
        t_proposed_convert = self.convert_readed_temperature(t_proposed)
        self.compare_text(
            "Temp proposed",
            im,
            t_proposed_convert,
            program_doc,
        )

    def minimum(self, program_doc):  # compere minimum temperature
        self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(2, -500)
        else:
            self.executor.encoder[0].rotate(20)
            self.executor.encoder[0].rotate(-30)
        self.executor.encoder[0].push()
        im = self.executor.display[1].grab()
        set_temp = program_temperature(self)
        t_min = str(int(set_temp[program_doc]["temp_min"]))
        if t_min >= str(FOOD_PROBE_TEMP_MIN):
            t_min = str(FOOD_PROBE_TEMP_MIN)
        t_min_convert = self.convert_readed_temperature(t_min)
        self.compare_text("Temp min", im, t_min_convert, program_doc)

    def maximum(self, program_doc):  # compere maximum temperature
        self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(3, 500)
        else:
            self.executor.encoder[0].rotate(-20)
            self.executor.encoder[0].rotate(30)
        self.executor.encoder[0].push()
        im = self.executor.display[1].grab()
        set_temp = program_temperature(self)
        t_max = str(int(set_temp[program_doc]["temp_max"]))
        if t_max >= str(FOOD_PROBE_TEMP_MAX):
            t_max = str(FOOD_PROBE_TEMP_MAX)
        t_max_convert = self.convert_readed_temperature(t_max)
        self.compare_text("Temp max", im, t_max_convert, program_doc)


class Meat_prob_temperature(
    test_base_factory(SET_MODEL, SET_BRAND)
):  # compare meat probe temperature with the documentation
    def proposed(self, program_doc):
        im = self.executor.display[0].grab()
        set_temp = program_temperature(self)
        t_proposed = str(int(set_temp[program_doc]["food_probe_temp_proposed"]))
        t_proposed_convert = self.convert_meat_probe_temp(t_proposed)
        self.compare_text(
            "Food probe temp proposed",
            im,
            t_proposed_convert,
            program_doc,
        )

    def minimum(self, program_doc):  # compere minimum temperature
        self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, 500)
            self.tester.uim.encoder[0].spin(3, -500)
        else:
            self.executor.encoder[0].rotate(20)
            self.executor.encoder[0].rotate(-70)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        set_temp = program_temperature(self)
        t_min = str(int(set_temp[program_doc]["food_probe_temp_min"]))
        t_min_convert = self.convert_meat_probe_temp(t_min)
        self.compare_text("Food probe temp min", im, t_min_convert, program_doc)

    def maximum(self, program_doc):  # compere maximum temperature
        self.executor.encoder[0].push()
        if SELECT_EXECUTOR == 1:  # UIM
            self.tester.uim.encoder[0].spin(1, -500)
            self.tester.uim.encoder[0].spin(4, 500)
        else:
            self.executor.encoder[0].rotate(-20)
            self.executor.encoder[0].rotate(70)
        self.executor.encoder[0].push()
        im = self.executor.display[0].grab()
        set_temp = program_temperature(self)
        t_max = str(int(set_temp[program_doc]["food_probe_temp_max"]))
        t_max_convert = self.convert_meat_probe_temp(t_max)
        self.compare_text("Food probe temp max", im, t_max_convert, program_doc)


class Meat_probe_mode(
    test_base_factory(SET_MODEL, SET_BRAND)
):  # go to the meat probe mode in different state
    def standby(self):
        self.text_name(Meat_probe_mode.standby.__name__, report_create=40)
        self.executor.button[2].push()
        sleep(3)
        self.executor.button[0].push()
        check_meat_probe_other(self)

    def proBake(self):
        self.text_name(Meat_probe_mode.proBake.__name__, report_create=40)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[1].push()
        check_meat_probe_other(self)

    def autoBake(self):
        self.text_name(Meat_probe_mode.autoBake.__name__, report_create=40)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        check_meat_probe_other(self)

    def extraBake(self):
        self.text_name(Meat_probe_mode.extraBake.__name__, report_create=40)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[3].push()
        self.set_temp_meat_probe(30)
        check_meat_probe_other(self)

    def autoRecipes(self):
        self.text_name(Meat_probe_mode.autoRecipes.__name__, report_create=40)
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push(1)
        sleep(3)
        self.buttonLongPress('T3')
        check_meat_probe_other(self)

    def runningMode(self):
        ### ProBake ####
        self.text_name(
            f"{Meat_probe_mode.proBake.__name__} {Meat_probe_mode.runningMode.__name__}",
            report_create=40,
        )
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[1].push()
        check_meat_probe_running(self)
        sleep(10)
        ### autoBake ####
        self.text_name(
            f"{Meat_probe_mode.autoBake.__name__} {Meat_probe_mode.runningMode.__name__}",
            report_create=40,
        )
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        check_meat_probe_running(self)
        sleep(10)
        ### extraBake ####
        self.text_name(
            f"{Meat_probe_mode.extraBake.__name__} {Meat_probe_mode.runningMode.__name__}",
            report_create=40,
        )
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[3].push()
        check_meat_probe_running(self)
        sleep(10)
        ### auto recipes ###
        self.text_name(
            f"{Meat_probe_mode.autoRecipes.__name__} {Meat_probe_mode.runningMode.__name__}",
            report_create=40,
        )
      
        self.executor.button[0].push()
        self.buttonLongPress('T3')
        check_meat_probe_running(self)

def check_temperature_meat_probe(self, program_doc, set_temp_meat):
    for find_temp_meat in range(10):
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE) == set_temp_meat:
            self.compare_text(
                "Meat probe temperature running mode", im, set_temp_meat, program_doc
            )
            break
        elif im.read_text(MY_LOOKUP_TABLE) != set_temp_meat and find_temp_meat >= 9:
            im = self.executor.display[0].grab()
            self.compare_text(
                "Meat probe temperature running mode", im, set_temp_meat, program_doc
            )
            break
        sleep(0.2)


def check_temperature_oven(self, program_doc, set_temp):
    im = self.executor.display[1].grab()
    self.compare_text("Oven temperature running mode", im, set_temp, program_doc)


def temp_meat_probe(self):
    self.executor.encoder[0].push(1)
    random_meat = randint(-20, 10)
    self.executor.encoder[0].rotate(random_meat)
    self.executor.encoder[0].push(1)
    temp_meat = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
    return temp_meat


def set_temp_oven(self):
    self.executor.encoder[0].push(1)
    random_temp = randint(-20, 20)
    self.executor.encoder[0].rotate(random_temp)
    self.executor.encoder[0].push(1)
    temp = self.executor.display[1].grab().read_text(MY_LOOKUP_TABLE)
    return temp


def check_program_end_meat_probe(self, set_temp_meat):
    for find_end in range(10):
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE) == " E nd":
            self.compare_text(
                "Program finish ",
                im,
                " E nd",
            )
            sleep(2)
            im = self.executor.display[0].grab()
            self.compare_text(
                "Program finish ",
                im,
                set_temp_meat,
            )
            break
        elif im.read_text(MY_LOOKUP_TABLE) != " E nd" and find_end >= 9:
            im = self.executor.display[0].grab()
            self.compare_text(
                f"Program not finish corrected {im.read_text(MY_LOOKUP_TABLE)}",
                im,
                "00:00 or E nd",
            )
            break
        sleep(0.2)


def meat_probe_running(self, program_doc, index):
    system_heaters = digital_box_heaters_PHASE_1()
    self.executor.encoder[0].rotate(1)
    set_temp_meat = temp_meat_probe(self)
    self.executor.encoder[0].rotate(1)
    set_temp = set_temp_oven(self)
    # print(set_temp_meat, set_temp)
    self.executor.button[5].push(1)
    sleep(3)
    self.check_system(program_doc)
    self.check_heaters_ON(system_heaters, program_doc)
    self.check_heaters_OFF(system_heaters, program_doc)
    check_temperature_meat_probe(self, program_doc, set_temp_meat)
    for temp in range(30, int(set_temp.replace(" ", "")) + 80, 10):
        self.set_temp_PT1000(temp)
        sleep(0.5)
    sleep(10)
    for temp in range(30, int(set_temp_meat.replace(" ", "")) + 10, 5):
        self.set_temp_meat_probe(temp)
        sleep(0.5)
    sleep(90)
    check_temperature_oven(self, program_doc, set_temp)
    #check_program_end_meat_probe(self, set_temp_meat)
    self.check_program_end()
    self.check_icon(13, "Meat probe icon running mode", "BLINKING_05")
    self.executor.encoder[0].push(1)
    self.set_temp_meat_probe(30)
    self.set_temp_PT1000(30)
    self.tester.das.digital_out[2] = 0
    sleep(10)


########################## MULTIFUNCTION ###############################################
class Oven_meat_probe_multifunction(
    test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)
):
    def test_00_temperature_default(self):
        self.device_off()
        self.set_temp_meat_probe(30)
        self.set_temp_PT1000(30)
        self.meat_probe_activate()
        check_meat_probe(self)
        self.executor.encoder[0].rotate(-1)
        all_programs = program_temperature(self)
        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            Meat_prob_temperature.proposed(self, program_doc)
            Temperature_check.proposed(self, program_doc)
            self.executor.encoder[0].push(1)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
        self.tester.das.digital_out[2] = 0  # food probe switch

    def test_01_temperature_min(self):
        self.set_temp_meat_probe(30)
        self.meat_probe_activate()
        check_meat_probe(self)
        self.executor.encoder[0].rotate(-1)
        all_programs = program_temperature(self)
        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            self.executor.encoder[0].rotate(1)
            Meat_prob_temperature.minimum(self, program_doc)
            self.executor.encoder[0].rotate(1)
            Temperature_check.minimum(self, program_doc)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
        self.tester.das.digital_out[2] = 0  # food probe switch

    def test_02_temperature_max(self):
        self.set_temp_meat_probe(30)
        self.meat_probe_activate()
        check_meat_probe(self)
        self.executor.encoder[0].rotate(-1)
        all_programs = program_temperature(self)
        for index, program_doc in enumerate(all_programs):
            check_system(self, program_doc)
            self.executor.encoder[0].rotate(1)
            Meat_prob_temperature.maximum(self, program_doc)
            self.executor.encoder[0].rotate(1)
            Temperature_check.maximum(self, program_doc)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
        self.tester.das.digital_out[2] = 0  # food probe switch

    def test_03_meat_probe_different_mode(self):
        # If the food probe is plugged in an unsupported program
        # (AutoBake programs, Fast preheat or ExtraBake programs),
        # the UI will transition to ProBake - Food probe state.
        # Also, the UI will prevent any transitions from food probe state
        # while the probe is plugged in (buzzer warning sound played).
        # If a program is already running, the program is stopped and overridden
        # by food probe state
        # Go to the meat probe in different state
        self.device_off()
        Meat_probe_mode.standby(self)
        sleep(10)
        Meat_probe_mode.proBake(self)
        sleep(10)
        Meat_probe_mode.autoBake(self)
        sleep(10)
        Meat_probe_mode.extraBake(self)
        sleep(10)
        Meat_probe_mode.autoRecipes(self)
        sleep(10)
        Meat_probe_mode.runningMode(self)
        sleep(10)

    def test_04_meat_probe_running_mode(self):
        self.device_off()
        self.set_temp_PT1000(30)
        self.set_temp_meat_probe(30)
        all_programs = program_temperature(self)
        for index, program_doc in enumerate(all_programs):
            self.meat_probe_activate()
            sleep(5)
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(-1)
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(index)
            self.executor.encoder[0].push()
            meat_probe_running(self, program_doc, index)


########################### PYRO #######################################################
class Oven_meat_probe_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_temperature_default(self):
        Oven_meat_probe_multifunction.test_00_temperature_default(self)

    def test_01_temperature_min(self):
        Oven_meat_probe_multifunction.test_01_temperature_min(self)

    def test_02_temperature_max(self):
        Oven_meat_probe_multifunction.test_02_temperature_max(self)

    def test_03_meat_probe_different_mode(self):
        Oven_meat_probe_multifunction.test_03_meat_probe_different_mode(self)

    def test_04_meat_probe_running_mode(self):
        Oven_meat_probe_multifunction.test_04_meat_probe_running_mode(self)


########################### PYRO STEAM ASSIST ##########################################
class Oven_meat_probe_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_temperature_default(self):
        Oven_meat_probe_multifunction.test_00_temperature_default(self)

    def test_01_temperature_min(self):
        Oven_meat_probe_multifunction.test_01_temperature_min(self)

    def test_02_temperature_max(self):
        Oven_meat_probe_multifunction.test_02_temperature_max(self)

    def test_03_meat_probe_different_mode(self):
        Oven_meat_probe_multifunction.test_03_meat_probe_different_mode(self)

    def test_04_meat_probe_running_mode(self):
        Oven_meat_probe_multifunction.test_04_meat_probe_running_mode(self)


############################### STEAM ASSIST ###########################################
class Oven_meat_probe_steam_assist(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test_00_temperature_default(self):
        Oven_meat_probe_multifunction.test_00_temperature_default(self)

    def test_01_temperature_min(self):
        Oven_meat_probe_multifunction.test_01_temperature_min(self)

    def test_02_temperature_max(self):
        Oven_meat_probe_multifunction.test_02_temperature_max(self)

    def test_03_meat_probe_different_mode(self):
        Oven_meat_probe_multifunction.test_03_meat_probe_different_mode(self)

    def test_04_meat_probe_running_mode(self):
        Oven_meat_probe_multifunction.test_04_meat_probe_running_mode(self)
