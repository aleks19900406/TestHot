import os
from random import randint
from time import sleep, time
from lib.meat_probe_reading import meat_probe_after_steps, read_meat_probe_temp
from types import MethodType
from typing import Callable, cast

import numpy as np
import xlrd
from bio24.A800 import DIGITAL_BOX_PATH, PARAMETER_PATH_A800, dc, test_base_factory
from bio24.data import SUPPORTED_MODELS
from bio24.data import DATA_ROOT,SET_BRAND,SELECT_EXECUTOR, TEMP_RANGE,SKIP_MODEL
from tester._device._bio24._device import _Bio24Base
from tester._doc._bio24 import Bio24
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from tester.helpers.unittest_addons import (
    TestCase,
    create_test_case,
    get_module,
    get_parametrized_methods_array,
    register_module_class,
)

OVEN_TYPE = dc.Type.A800
OVEN_BRAND = getattr(dc.Brand,SET_BRAND)
OVEN_MODEL = dc.Model.MF_60
AllLevels = ["normal", "minus", "plus"]
doc = Bio24(OVEN_TYPE, OVEN_MODEL, OVEN_BRAND)
doc.configure(DATA_ROOT)
power_meddle = ["180", "360", "600", "750"]


def digital_box_heaters_A800():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "A800"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def program_proBake(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(PARAMETER_PATH_A800, "Pro_menu", "xlsx")
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def program_meat_probe(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(PARAMETER_PATH_A800, "meat_probe", "xlsx")
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "probe"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def program_extraBake(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(PARAMETER_PATH_A800, "Extras", "xlsx")
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def program_cleaning(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(PARAMETER_PATH_A800, "cleaning", "xlsx")
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def program_steam(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(PARAMETER_PATH_A800, "steam", "xlsx")
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def program_microwave(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(PARAMETER_PATH_A800, "Microwave", "xlsx")
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


from bio24.data import NO_MEAT_PROBE_MODEL

def model_has_meat_probe(self):
    return self.model not in NO_MEAT_PROBE_MODEL

class Temperature_check:  # compere readed temperature with documentation
    def power_middle(self, program_doc, set_temp, image_area):
        for change_power in power_meddle:
            self.tester.device.button[12].push()
            im = self.grab_image(set_exposure=-5)
            self.compare_text(
                f"Power meddle {change_power}W",
                self.crop_image(im, ["manual_menu", image_area]),
                change_power,
                program_doc,
            )

    def power_middle_combo(self, program_doc, set_temp, image_area):
        for change_power in power_meddle[:3]:
            self.tester.device.button[12].push()
            im = self.grab_image(set_exposure=-5)
            self.compare_text(
                f"Power meddle {change_power}W",
                self.crop_image(im, ["manual_menu", image_area]),
                change_power,
                program_doc,
            )

    def proposed_MW(self, program_doc, set_temp, image_area):
        im = self.grab_image(set_exposure=-5)
        t_proposed_MW = str(int(set_temp[program_doc]["power_proposed"]))
        self.compare_text(
            f"Power proposed",
            self.crop_image(im, ["manual_menu", image_area]),
            t_proposed_MW,
            program_doc,
        )

    def minimum_MW(self, program_doc, set_temp, image_area):
        im = self.grab_image(set_exposure=-5)
        t_min_MW = str(int(set_temp[program_doc]["power_min"]))
        self.compare_text(
            f"Power minimum",
            self.crop_image(im, ["manual_menu", image_area]),
            t_min_MW,
            program_doc,
        )

    def maximum_MW(self, program_doc, set_temp, image_area):
        im = self.grab_image(set_exposure=-5)
        t_max_MW = str(int(set_temp[program_doc]["power_max"]))
        self.compare_text(
            f"Power maximum",
            self.crop_image(im, ["manual_menu", image_area]),
            t_max_MW,
            program_doc,
        )

    def proposed(self, program_doc, set_temp, image_area):
        im = self.grab_image(set_exposure=-5)
        try:
            t_proposed = int(set_temp[program_doc]["temp_proposed"])
            if program_doc == "SubSousVide1":
                self.compare_text(
                    f"Temp proposed",
                    self.crop_image(im, ["manual_menu", "temp_min_begin"]),
                    str(t_proposed),
                    program_doc,
                )
            elif t_proposed >= 100:
                self.compare_text(
                    f"Temp proposed",
                    self.crop_image(im, ["manual_menu", image_area]),
                    str(t_proposed),
                    program_doc,
                )
            else:
                self.compare_text(
                    f"Temp proposed",
                    self.crop_image(im, ["manual_menu", "temp_min"]),
                    str(t_proposed),
                    program_doc,
                )
        except ValueError:
            t_proposed = str(int(set_temp[program_doc]["temp_proposed"]))
            self.compare_text(
                f"Temp proposed",
                self.crop_image(im, ["manual_menu", image_area]),
                t_proposed,
                program_doc,
            )

    def proposed_probe(self, program_doc, set_temp, image_area):
        im = self.grab_image(set_exposure=-5)
        try:
            t_proposed = int(set_temp[program_doc]["probe_proposed"])
            self.compare_text(
                f"Probe proposed",
                self.crop_image(im, ["meat_probe", image_area]),
                str(t_proposed),
                program_doc,
            )
        except ValueError:
            t_proposed = str(int(set_temp[program_doc]["temp_proposed"]))
            self.compare_text(
                f"Probe proposed",
                self.crop_image(im, ["meat_probe", image_area]),
                t_proposed,
                program_doc,
            )

    def minimum(self, program_doc, set_temp, image_area):  # compere minimum temperature
        self.tester.device.button[11].push(60)
        im = self.grab_image(set_exposure=-5)
        try:
            t_min = int(set_temp[program_doc]["temp_min"])
            if t_min >= 100:
                self.compare_text(
                    f"Temp min",
                    self.crop_image(im, ["manual_menu", "temp"]),
                    str(t_min),
                    program_doc,
                )
            else:
                self.compare_text(
                    f"Temp min",
                    self.crop_image(im, ["manual_menu", image_area]),
                    str(t_min),
                    program_doc,
                )
        except ValueError:
            t_min = str(int(set_temp[program_doc]["temp_min"]))
            self.compare_text(
                f"Temp min",
                self.crop_image(im, ["manual_menu", image_area]),
                t_min,
                program_doc,
            )

    def minimum_probe(
        self, program_doc, set_temp, image_area
    ):  # compere minimum temperature
        self.tester.device.button[14].push(60)
        im = self.grab_image(set_exposure=-5)
        try:
            t_min = int(set_temp[program_doc]["probe_min"])
            self.compare_text(
                f"Probe min",
                self.crop_image(im, ["meat_probe", image_area]),
                str(t_min),
                program_doc,
            )
        except ValueError:
            t_min = str(int(set_temp[program_doc]["probe_min"]))
            self.compare_text(
                f"Probe min",
                self.crop_image(im, ["meat_probe", image_area]),
                t_min,
                program_doc,
            )

    def maximum(self, program_doc, set_temp, image_area):  # compere maximum temperature
        self.tester.device.button[12].push(60)
        im = self.grab_image(set_exposure=-5)
        try:
            t_max = int(set_temp[program_doc]["temp_max"])
            if t_max >= 100:
                self.compare_text(
                    "Temp max",
                    self.crop_image(im, ["manual_menu", image_area]),
                    str(t_max),
                    program_doc,
                )
            else:
                self.compare_text(
                    "Temp max",
                    self.crop_image(im, ["manual_menu", "temp_min"]),
                    str(t_max),
                    program_doc,
                )
        except ValueError:
            t_max = str(int(set_temp[program_doc]["temp_max"]))
            self.compare_text(
                "Temp max",
                self.crop_image(im, ["manual_menu", image_area]),
                t_max,
                program_doc,
            )

    def maximum_probe(
        self, program_doc, set_temp, image_area
    ):  # compere maximum temperature
        self.tester.device.button[15].push(75)
        im = self.grab_image(set_exposure=-5)
        try:
            t_max = int(set_temp[program_doc]["probe_max"])
            self.compare_text(
                "Probe max",
                self.crop_image(im, ["meat_probe", image_area]),
                str(t_max),
                program_doc,
            )
        except ValueError:
            t_max = str(int(set_temp[program_doc]["probe_max"]))
            self.compare_text(
                "Probe max",
                self.crop_image(im, ["meat_probe", image_area]),
                t_max,
                program_doc,
            )

    def minimum_combo(
        self, program_doc, set_temp, image_area
    ):  # compere minimum temperature
        self.tester.device.button[14].push(60)
        im = self.grab_image(set_exposure=-5)
        t_min = str(int(set_temp[program_doc]["temp_min"]))
        self.compare_text(
            f"Temp min",
            self.crop_image(im, ["manual_menu", image_area]),
            t_min,
            program_doc,
        )

    def maximum_combo(
        self, program_doc, set_temp, image_area
    ):  # compere maximum temperature
        self.tester.device.button[15].push(60)
        im = self.grab_image(set_exposure=-5)
        t_max = str(int(set_temp[program_doc]["temp_max"]))
        self.compare_text(
            "Temp max",
            self.crop_image(im, ["manual_menu", image_area]),
            t_max,
            program_doc,
        )

    def proposed_intensity(self, nodeName, lang, image_area):
        medium_en = self.tester.doc.translation_table["strMEDIUM"]["EN"]
        im = self.grab_image(set_exposure=-5)
        self.compare_text(
            f"Temp proposed intensity",
            self.crop_image(im, [image_area, "intensity"]),
            self.tester.doc.translation_table["strMEDIUM"][lang],
            medium_en,
            lang,
            language=lang,
        )

    def minimum_intensity(
        self, nodeName, lang, image_area
    ):  # compere minimum temperature
        low_en = self.tester.doc.translation_table["strLOW"]["EN"]
        im = self.grab_image(set_exposure=-5)
        self.compare_text(
            f"Temp minimum intensity",
            self.crop_image(im, [image_area, "intensity"]),
            self.tester.doc.translation_table["strLOW"][lang],
            low_en,
            lang,
            language=lang,
        )

    def maximum_intensity(
        self, nodeName, lang, image_area
    ):  # compere maximum temperature
        high_en = self.tester.doc.translation_table["strHIGH"]["EN"]
        im = self.grab_image(set_exposure=-5)
        self.compare_text(
            f"Temp minimum intensity",
            self.crop_image(im, [image_area, "intensity"]),
            self.tester.doc.translation_table["strHIGH"][lang],
            high_en,
            lang,
            language=lang,
        )


class Time_check:
    def proposed(self, program_doc, get_time, image_area):
        im = self.grab_image(set_exposure=-5)
        proposed = str(get_time[program_doc]["proposed_time"])
        self.compare_text(
            f"Time proposed",
            self.crop_image(im, ["manual_menu", image_area]),
            proposed,
            program_doc,
        )

    def minimum(self, program_doc, get_time, image_area):
        self.tester.device.button[14].push(50)
        im = self.grab_image(set_exposure=-5)
        min = str(get_time[program_doc]["min_time"])
        self.compare_text(
            f"Time minimum",
            self.crop_image(im, ["manual_menu", image_area]),
            min,
            program_doc,
        )

    def maximum(self, program_doc, get_time, image_area):
        self.tester.device.button[15].push(50)
        im = self.grab_image(set_exposure=-5)
        max = str(get_time[program_doc]["max_time_high"])
        self.compare_text(
            f"Time maximum",
            self.crop_image(im, ["manual_menu", image_area]),
            max,
            program_doc,
        )

    def minimum_cleaning(self, program_doc, get_time, image_area):
        self.tester.device.button[11].push(5)
        im = self.grab_image(set_exposure=-5)
        min = str(get_time[program_doc]["min_time"])
        self.compare_text(
            f"Time minimum",
            self.crop_image(im, ["manual_menu", image_area]),
            min,
            program_doc,
        )

    def maximum_cleaning(self, program_doc, get_time, image_area):
        self.tester.device.button[12].push(5)
        im = self.grab_image(set_exposure=-5)
        max = str(get_time[program_doc]["max_time_low"])
        self.compare_text(
            f"Time maximum",
            self.crop_image(im, ["manual_menu", image_area]),
            max,
            program_doc,
        )

    def minimum_extra(self, program_doc, get_time, image_area):
        if program_doc == "SubAirFry" or program_doc == "SubPreserving":
            self.tester.device.button[6].push(100)
        else:
            self.tester.device.button[14].push(100)
        im = self.grab_image(set_exposure=-5)
        min = str(get_time[program_doc]["min_time"])
        self.compare_text(
            f"Time minimum",
            self.crop_image(im, ["manual_menu", image_area]),
            min,
            program_doc,
        )

    def maximum_extra(self, program_doc, get_time, image_area):
        if (
            program_doc == "SubDehydrate"
            or program_doc == "SubKeepWarm"
            or program_doc == "SubPlateWarming"
        ):
            self.tester.device.button[15].push(450)
        if program_doc == "SubAirFry" or program_doc == "SubPreserving":
            self.tester.device.button[7].push(200)
        else:
            self.tester.device.button[15].push(200)
        im = self.grab_image(set_exposure=-5)
        max = str(get_time[program_doc]["max_time"])
        self.compare_text(
            f"Time maximum",
            self.crop_image(im, ["manual_menu", image_area]),
            max,
            program_doc,
        )

    def max_time_low(self, program_doc, get_time, image_area):
        self.tester.device.button[14].push(10)
        self.tester.device.button[15].push(20)
        im = self.grab_image(set_exposure=-5)
        t_max = int(get_time[program_doc]["temp_max"])
        time_max_high = str(get_time[program_doc]["max_time_high"])
        time_max_low = str(get_time[program_doc]["max_time_low"])
        try:
            if t_max > TEMP_RANGE:
                self.compare_text(
                    f"Time max temp > {TEMP_RANGE}",
                    self.crop_image(im, ["manual_menu", image_area]),
                    time_max_low,
                    program_doc,
                )
            else:
                self.compare_text(
                    f"Time max temp > {TEMP_RANGE}",
                    self.crop_image(im, ["manual_menu", image_area]),
                    time_max_high,
                    program_doc,
                )
        except ValueError:
            self.compare_text(
                f"Time max temp > {TEMP_RANGE}",
                self.crop_image(im, ["manual_menu", image_area]),
                time_max_low,
                program_doc,
            )

    def max_time_high(self, program_doc, get_time, image_area):
        self.tester.device.button[8].push()
        self.tester.device.button[12].push(30)
        self.tester.device.button[16].push()
        sleep(0.5)
        im = self.grab_image(set_exposure=-5)
        time_max_low = str(get_time[program_doc]["max_time_low"])
        time_max_high = str(get_time[program_doc]["max_time_high"])
        try:
            t_min = int(get_time[program_doc]["temp_min"])
            if t_min > TEMP_RANGE:
                self.compare_text(
                    f"Time max temp min > {TEMP_RANGE}",
                    self.crop_image(im, ["manual_menu", image_area]),
                    time_max_low,
                    program_doc,
                )
            else:
                self.compare_text(
                    f"Time max temp < {TEMP_RANGE}",
                    self.crop_image(im, ["manual_menu", image_area]),
                    time_max_high,
                    program_doc,
                )
        except ValueError:
            t_min = str(get_time[program_doc]["temp_min"])
            self.compare_text(
                f"Time max temp < {TEMP_RANGE}",
                self.crop_image(im, ["manual_menu", image_area]),
                time_max_high,
                program_doc,
            )



class AutoTestIdleMenuRunning:
    model: str

    def manual_mode_heaters_max_min_temperature(self):
        if self.model not in ["MW"]:
            #self.device_off()
            self.standby_mode()
            all_programs = program_proBake(self)
            system_heaters = digital_box_heaters_A800()
            self.tester.das.set_pwm2 = (200, 50)
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree
            [
                self.w.walk(node)
                for node in self.tester.doc.menu_tree["strMainSettings", 0]
                if "strSettingsHeatingSystems" in node.name
            ]
            self.t.device.button[7].push()
            self.t.device.button[0].push()
            self.set_languages("EN")
            self.tester.walker.current = self.tester.doc.menu_tree
            for index, node in enumerate(
                self.tester.doc.menu_tree["strMainManual", 0].children
            ):
                self.w.walk(node)
                if node.name.replace("str", "") == "MainAuto":
                    break
                self.text_name(
                    f"Manual check system default,min and max temperature and time prerunning {node.name}",
                    report_create=10,
                )
                if node.name.replace("str", "") == "SubLargeGrill1":
                    for lang in self.tester.doc.languages:
                        self.tester.device.setLanguages(
                            self.tester.doc.languages.index(lang)
                        )
                        Temperature_check.proposed_intensity(
                            self,
                            node.name.replace("str", ""),
                            lang=lang,
                            image_area="manual_menu",
                        )
                    self.tester.device.button[6].push(3)
                    for lang in self.tester.doc.languages:
                        self.tester.device.setLanguages(
                            self.tester.doc.languages.index(lang)
                        )
                        Temperature_check.minimum_intensity(
                            self,
                            node.name.replace("str", ""),
                            lang=lang,
                            image_area="manual_menu",
                        )
                    self.tester.device.button[7].push(3)
                    for lang in self.tester.doc.languages:
                        self.tester.device.setLanguages(
                            self.tester.doc.languages.index(lang)
                        )
                        Temperature_check.maximum_intensity(
                            self,
                            node.name.replace("str", ""),
                            lang=lang,
                            image_area="manual_menu",
                        )
                    self.tester.device.setLanguages(
                        self.tester.doc.languages.index("EN")
                    )
                    self.tester.device.button[6].push()  # one step back from the maximum: the program is started on medium
                    Time_check.max_time_high(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    im = self.grab_image(set_exposure=-5)
                    setTemperature = self.get_text(
                        self.crop_image(im, ["manual_menu", "temp"])
                    )
                    setTime = self.get_text(
                        self.crop_image(im, ["manual_menu", "time"])
                    )

                elif node.name.replace("str", "") == "SubMicrowave1":
                    Temperature_check.proposed_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    Time_check.proposed(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[11].push(5)
                    Temperature_check.minimum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power_min",
                    )
                    Time_check.minimum(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    Temperature_check.power_middle(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    self.tester.device.button[12].push(5)
                    Temperature_check.maximum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power_max",
                    )
                    self.tester.device.button[15].push(40)
                    Time_check.maximum(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[11].push(randint(1, 3))
                    self.tester.device.button[14].push(randint(3, 10))
                    im = self.grab_image(set_exposure=-5)
                    setTemperature = self.get_text(
                        self.crop_image(im, ["manual_menu", "power"])
                    )
                    setTime = self.get_text(
                        self.crop_image(im, ["manual_menu", "time"])
                    )
                elif (
                    node.name.replace("str", "") == "SubHotAirMicrowave1"
                    or node.name.replace("str", "") == "SubMicroLargeGrillFan1"
                ):
                    Temperature_check.proposed_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    Temperature_check.proposed(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_mw",
                    )
                    self.tester.device.button[11].push(5)
                    Temperature_check.minimum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power_min",
                    )
                    Temperature_check.minimum_combo(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_min_mw",
                    )
                    Temperature_check.power_middle_combo(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    self.tester.device.button[12].push(5)
                    Temperature_check.maximum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    Temperature_check.maximum_combo(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_mw",
                    )
                    self.tester.device.button[11].push(randint(0, 2))
                    self.tester.device.button[14].push(randint(3, 20))
                    im = self.grab_image(set_exposure=-5)
                    setTemperature = self.get_text(
                        self.crop_image(im, ["manual_menu", "temp_mw"])
                    )
                    setPower = self.get_text(
                        self.crop_image(im, ["manual_menu", "power"])
                    )
                    Time_check.max_time_high(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[14].push(randint(3, 20))
                    im = self.grab_image(set_exposure=-5)
                    setTime = self.get_text(
                        self.crop_image(im, ["manual_menu", "time"])
                    )

                else:
                    Temperature_check.proposed(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_begin",
                    )
                    self.set_temperature(TEMP_RANGE, node.name)
                    Time_check.max_time_high(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[12].push(1)
                    Time_check.max_time_low(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    if node.name.replace("str", "") == "SubECOHotAir1":
                        Temperature_check.minimum(
                            self,
                            node.name.replace("str", ""),
                            all_programs,
                            image_area="temp",
                        )
                    else:
                        Temperature_check.minimum(
                            self,
                            node.name.replace("str", ""),
                            all_programs,
                            image_area="temp_min",
                        )
                    Temperature_check.maximum(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp",
                    )
                    self.tester.device.button[11].push(randint(3, 20))
                    self.tester.device.button[14].push(randint(3, 20))
                    im = self.grab_image(set_exposure=-5)
                    setTemperature = self.get_text(
                        self.crop_image(im, ["manual_menu", "temp"])
                    )
                    setTime = self.get_text(
                        self.crop_image(im, ["manual_menu", "time"])
                    )

                ################################# running mode #####################################
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(5)
                self.text_name(
                    f"Manual check system default,min and max temperature and time running {node.name}",
                    report_create=10,
                )
                if node.name.replace("str", "") == "SubLargeGrill1":
                    self.check_all_heaters(
                        node.name.replace("str", ""), system_heaters
                    )  # check preheat heaters
                    self.tester.device.button[11].push(4)
                    for lang in self.tester.doc.languages:
                        self.tester.device.setLanguages(
                            self.tester.doc.languages.index(lang)
                        )
                        Temperature_check.minimum_intensity(
                            self,
                            node.name.replace("str", ""),
                            lang=lang,
                            image_area="running_menu",
                        )
                    self.tester.device.button[12].push()
                    for lang in self.tester.doc.languages:
                        self.tester.device.setLanguages(
                            self.tester.doc.languages.index(lang)
                        )
                        Temperature_check.proposed_intensity(
                            self,
                            node.name.replace("str", ""),
                            lang=lang,
                            image_area="running_menu",
                        )
                    self.tester.device.button[12].push()
                    for lang in self.tester.doc.languages:
                        self.tester.device.setLanguages(
                            self.tester.doc.languages.index(lang)
                        )
                        Temperature_check.maximum_intensity(
                            self,
                            node.name.replace("str", ""),
                            lang=lang,
                            image_area="running_menu",
                        )
                    self.tester.device.setLanguages(
                        self.tester.doc.languages.index("EN")
                    )

                if node.name.replace("str", "") == "SubMicrowave1":
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Power running mode",
                        self.crop_image(im, ["running_menu", "power"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        setTime,
                        node.name.replace("str", ""),
                    )

                elif (
                    node.name.replace("str", "") == "SubHotAirMicrowave1"
                    or node.name.replace("str", "") == " SubMicroLargeGrillFan1"
                ):
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Temp running mode",
                        self.crop_image(im, ["running_menu", "temp"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                    self.tester.device.button[18].push()
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Power running mode",
                        self.crop_image(im, ["running_menu", "power"]),
                        setPower,
                        node.name.replace("str", ""),
                    )
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        setTime,
                        node.name.replace("str", ""),
                    )
                elif node.name.replace("str", "") == "SubSousVide1":
                    self.compare_text(
                        "Temp running mode",
                        self.crop_image(im, ["running_menu", "temp_min"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        setTime,
                        node.name.replace("str", ""),
                    )
                else:
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Temp running mode",
                        self.crop_image(im, ["running_menu", "temp"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                    # SubLargeGrill1 already counts down when the display is read
                    running_time = "2:59" if node.name.replace("str", "") == "SubLargeGrill1" else setTime
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        running_time,
                        node.name.replace("str", ""),
                    )
                self.check_all_heaters(
                    node.name.replace("str", ""), system_heaters
                )  # check preheat heaters
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(1)
                self.tester.device.button[21].push()
                sleep(1)
            self.tester.device.button[0].push()
            self.tester.das.set_pwm2 = (0, 50)
        else:
            self.text_name("MW_45 not have manual mode", report_create=30)

    def extra_menu_heaters_max_min_temperature(self):
        #self.device_off()
        self.standby_mode()
        self.set_temp_PT1000(25)
        all_programs = program_extraBake(self)
        system_heaters = digital_box_heaters_A800()
        self.tester.das.set_pwm2 = (200, 50)
        self.w = self.tester.walker
        self.set_languages("EN")
        self.tester.walker.current = self.tester.doc.menu_tree
        for index, node in enumerate(
            self.tester.doc.menu_tree["strMainExtra", 0].children
        ):
            self.text_name(
                f"Extra check system default,min and max temperature and time prerunning {node.name}",
                report_create=10,
            )
            self.w.walk(node)
            if (
                node.name.replace("str", "") == "SubAirFry"
                or node.name.replace("str", "") == "SubPreserving"
            ):
                # check time
                Time_check.proposed(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area="time_begin",
                )
                Time_check.minimum_extra(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area="time_begin",
                )
                Time_check.maximum_extra(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area="time_begin",
                )
                self.tester.device.button[6].push(randint(3, 40))
                im = self.grab_image(set_exposure=-5)
                setTime = self.get_text(
                    self.crop_image(im, ["manual_menu", "temp_begin"])
                )
            else:
                Temperature_check.proposed(
                    self, node.name.replace("str", ""), all_programs, image_area="temp"
                )
                Temperature_check.minimum(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area="temp_min",
                )
                Temperature_check.maximum(
                    self, node.name.replace("str", ""), all_programs, image_area="temp"
                )
                if node.name.replace("str", "") == "SubSabbath":
                    time_area = "time_min"
                else:
                    time_area = "time"
                Time_check.proposed(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area=time_area,
                )
                Time_check.minimum_extra(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area=time_area,
                )
                Time_check.maximum_extra(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area=time_area,
                )
                self.tester.device.button[11].push(randint(1, 3))
                self.tester.device.button[14].push(randint(3, 40))
                im = self.grab_image(set_exposure=-5)
                setTemperature = self.get_text(
                    self.crop_image(im, ["manual_menu", "temp"])
                )
                setTime = self.get_text(self.crop_image(im, ["manual_menu", time_area]))

            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
            sleep(5)
            self.text_name(
                f"Extra check system default,min and max temperature and time running {node.name}",
                report_create=10,
            )
            ################################# running mode #####################################
            if (
                node.name.replace("str", "") == "SubAirFry"
                or node.name.replace("str", "") == "SubPreserving"
            ):
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    "Time running mode",
                    self.crop_image(im, ["running_menu", "time"]),
                    setTime,
                    node.name.replace("str", ""),
                )
                self.check_all_heaters(
                    node.name.replace("str", ""), system_heaters
                )  # check preheat heaters

            else:
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    "Temp running mode",
                    self.crop_image(im, ["running_menu", "temp"]),
                    setTemperature,
                    node.name.replace("str", ""),
                )
                if node.name.replace("str", "") == "SubSabbath":
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        f"{setTime}:00",
                        node.name.replace("str", ""),
                    )
                else:
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        setTime,
                        node.name.replace("str", ""),
                    )

                if node.name.replace("str", "") == "SubDefrost":
                    if self.tester.device.model_str in [
                        "CMW_60",
                        "CMW_45",
                        "CMWPY_60",
                        "CMWPY_45",
                    ]:
                        self.check_all_heaters(
                            "SubDefrostMW", system_heaters
                        )  # check preheat heaters
                    else:
                        self.check_all_heaters(
                            node.name.replace("str", ""), system_heaters
                        )  # check preheat heaters

            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
            sleep(1)
        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0, 50)
        self.set_languages("EN")

    def cleaning_menu_heaters_max_min_temperature(self):
        #self.device_off()
        self.standby_mode()
        self.set_temp_PT1000(25)
        all_programs = program_cleaning(self)
        system_heaters = digital_box_heaters_A800()
        self.tester.das.set_pwm2 = (200, 50)
        self.w = self.tester.walker
        self.set_languages("EN")
        self.tester.walker.current = self.tester.doc.menu_tree
        for node in self.tester.doc.menu_tree["strMainCleaning", 0].children:
            self.w.walk(node)
            self.text_name(
                f"Cleaning check system default,min and max temperature and time prerunning {node.name}",
                report_create=10,
            )
            # check time
            Time_check.proposed(
                self, node.name.replace("str", ""), all_programs, image_area="time"
            )
            Time_check.minimum_cleaning(
                self, node.name.replace("str", ""), all_programs, image_area="time"
            )
            Time_check.maximum_cleaning(
                self, node.name.replace("str", ""), all_programs, image_area="time"
            )
            self.tester.device.button[11].push(randint(1, 3))
            im = self.grab_image(set_exposure=-5)
            setTime = self.get_text(self.crop_image(im, ["manual_menu", "time"]))
            if node.name.replace("str", "") != "Descale":
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(15)
                self.text_name(
                    f"Cleaning check system default,min and max temperature and time running {node.name}",
                    report_create=10,
                )
                ################################# running mode #####################################
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    "Time running mode",
                    self.crop_image(im, ["running_menu", "time"]),
                    setTime,
                    node.name.replace("str", ""),
                )
                self.check_all_heaters(
                    node.name.replace("str", ""), system_heaters
                )  # check preheat heaters
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(1)
        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0, 50)
        self.set_languages("EN")

    def steam_menu(self):
        self.tester.das.set_pwm2 = (200, 50)
        if self.model in ["CST_45","T3v1_45","CST_60"]:
            #self.device_off()
            self.standby_mode()
            all_programs = program_steam(self)
            system_heaters = digital_box_heaters_A800()
            self.tester.das.set_pwm2 = (200, 50)
            self.w = self.tester.walker
            self.set_languages("EN")
            self.tester.walker.current = self.tester.doc.menu_tree
            for node in self.tester.doc.menu_tree["strSubSteam", 0].children:
                self.w.walk(node)
                self.text_name(
                    f"Steam check system default,min and max temperature and time prerunning {node.name}",
                    report_create=10,
                )
                Temperature_check.proposed(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area="temp_begin",
                )
                self.set_temperature(TEMP_RANGE, node.name)
                Time_check.max_time_high(
                    self, node.name.replace("str", ""), all_programs, image_area="time"
                )
                self.tester.device.button[12].push(1)
                Time_check.max_time_low(
                    self, node.name.replace("str", ""), all_programs, image_area="time"
                )
                Temperature_check.minimum(
                    self,
                    node.name.replace("str", ""),
                    all_programs,
                    image_area="temp_min",
                )
                Temperature_check.maximum(
                    self, node.name.replace("str", ""), all_programs, image_area="temp"
                )
                self.tester.device.button[11].push(randint(3, 20))
                self.tester.device.button[14].push(randint(3, 20))
                im = self.grab_image(set_exposure=-5)
                setTemperature = self.get_text(
                    self.crop_image(im, ["manual_menu", "temp"])
                )
                setTime = self.get_text(self.crop_image(im, ["manual_menu", "time"]))
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(15)
                self.text_name(
                    f"Steam check system default,min and max temperature and time running {node.name}",
                    report_create=10,
                )
                ################################# running mode #####################################
                im = self.grab_image(set_exposure=-5)
                if node.name.replace("str", "") == "SubSousVide1":
                    self.compare_text(
                        "Temp running mode",
                        self.crop_image(im, ["running_menu", "temp_min"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                else:
                    self.compare_text(
                        "Temp running mode",
                        self.crop_image(im, ["running_menu", "temp"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                self.compare_text(
                    "Time running mode",
                    self.crop_image(im, ["running_menu", "time"]),
                    setTime,
                    node.name.replace("str", ""),
                )
                self.check_all_heaters(
                    node.name.replace("str", ""), system_heaters
                )  # check preheat heaters

                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(1)
                self.tester.device.button[21].push()
                sleep(1)
            self.tester.device.button[0].push()
            self.tester.das.set_pwm2 = (0, 50)
        else:
            self.text_name(f"Model {self.model} not have steam menu ", report_create=30)

    def microwave_menu(self):
        if (
            self.model == "CMW_60"
            or self.model == "CMWPY_60"
            or self.model == "CMW_45"
            or self.model == "CMWPY_45"
            or self.model == "T3IN1_45"
            or self.model == "MW"
        ):
            #self.device_off()
            self.standby_mode()
            all_programs = program_microwave(self)
            system_heaters = digital_box_heaters_A800()
            self.tester.das.set_pwm2 = (200, 50)
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree
            self.set_languages("EN")
            self.tester.walker.current = self.tester.doc.menu_tree
            for node in self.tester.doc.menu_tree["strMainMW", 0].children:
                self.text_name(
                    f"Microwave check system default,min and max temperature and time prerunning {node.name}",
                    report_create=10,
                )
                self.w.walk(node)
                if node.name.replace("str", "") == "SubMicrowave1":
                    Temperature_check.proposed_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    Time_check.proposed(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[11].push(5)
                    Temperature_check.minimum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power_min",
                    )
                    Time_check.minimum(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    Temperature_check.power_middle(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    self.tester.device.button[12].push(5)
                    Temperature_check.maximum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power_max",
                    )
                    self.tester.device.button[15].push(40)
                    Time_check.maximum(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[11].push(randint(1, 3))
                    self.tester.device.button[14].push(randint(3, 10))
                    im = self.grab_image(set_exposure=-5)
                    setTemperature = self.get_text(
                        self.crop_image(im, ["manual_menu", "power"])
                    )
                    setTime = self.get_text(
                        self.crop_image(im, ["manual_menu", "time"])
                    )
                elif (
                    node.name.replace("str", "") == "SubHotAirMicrowave1"
                    or node.name.replace("str", "") == "SubMicroLargeGrillFan1"
                ):
                    Temperature_check.proposed_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    Temperature_check.proposed(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_mw",
                    )
                    self.tester.device.button[11].push(5)
                    Temperature_check.minimum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power_min",
                    )
                    Temperature_check.minimum_combo(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_min_mw",
                    )
                    Temperature_check.power_middle_combo(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    self.tester.device.button[12].push(5)
                    Temperature_check.maximum_MW(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="power",
                    )
                    Temperature_check.maximum_combo(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_mw",
                    )
                    self.tester.device.button[11].push(randint(0, 2))
                    self.tester.device.button[14].push(randint(3, 20))
                    im = self.grab_image(set_exposure=-5)
                    setTemperature = self.get_text(
                        self.crop_image(im, ["manual_menu", "temp_mw"])
                    )
                    setPower = self.get_text(
                        self.crop_image(im, ["manual_menu", "power"])
                    )
                    Time_check.max_time_high(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[14].push(randint(3, 20))
                    im = self.grab_image(set_exposure=-5)
                    setTime = self.get_text(
                        self.crop_image(im, ["manual_menu", "time"])
                    )

                else:
                    Temperature_check.proposed(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp_begin",
                    )
                    self.set_temperature(TEMP_RANGE, node.name)
                    Time_check.max_time_high(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    self.tester.device.button[12].push(1)
                    Time_check.max_time_low(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="time",
                    )
                    if node.name.replace("str", "") == "SubECOHotAir1":
                        Temperature_check.minimum(
                            self,
                            node.name.replace("str", ""),
                            all_programs,
                            image_area="temp",
                        )
                    else:
                        Temperature_check.minimum(
                            self,
                            node.name.replace("str", ""),
                            all_programs,
                            image_area="temp_min",
                        )
                    Temperature_check.maximum(
                        self,
                        node.name.replace("str", ""),
                        all_programs,
                        image_area="temp",
                    )
                    self.tester.device.button[11].push(randint(3, 20))
                    self.tester.device.button[14].push(randint(3, 20))
                    im = self.grab_image(set_exposure=-5)
                    setTemperature = self.get_text(
                        self.crop_image(im, ["manual_menu", "temp"])
                    )
                    setTime = self.get_text(
                        self.crop_image(im, ["manual_menu", "time"])
                    )

                ################################# running mode #####################################
                self.text_name(
                    f"Microwave check system default,min and max temperature and time running {node.name}",
                    report_create=10,
                )
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(5)
                if node.name.replace("str", "") == "SubMicrowave1":
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Power running mode",
                        self.crop_image(im, ["running_menu", "power"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        setTime,
                        node.name.replace("str", ""),
                    )

                elif (
                    node.name.replace("str", "") == "SubHotAirMicrowave1"
                    or node.name.replace("str", "") == " SubMicroLargeGrillFan1"
                ):
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Temp running mode",
                        self.crop_image(im, ["running_menu", "temp"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                    self.tester.device.button[18].push()
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Power running mode",
                        self.crop_image(im, ["running_menu", "power"]),
                        setPower,
                        node.name.replace("str", ""),
                    )
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        setTime,
                        node.name.replace("str", ""),
                    )
                else:
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        "Temp running mode",
                        self.crop_image(im, ["running_menu", "temp"]),
                        setTemperature,
                        node.name.replace("str", ""),
                    )
                    self.compare_text(
                        "Time running mode",
                        self.crop_image(im, ["running_menu", "time"]),
                        setTime,
                        node.name.replace("str", ""),
                    )
                self.check_all_heaters(
                    node.name.replace("str", ""), system_heaters
                )  # check preheat heaters
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()
                sleep(1)
                self.tester.device.button[21].push()
                sleep(1)
            self.tester.device.button[0].push()
        else:
            self.text_name(
                f"Model {self.model} not have microwave menu ", report_create=30
            )
        self.set_languages("EN")

    def meat_probe_mode_heaters_max_min_temperature_manual(self):
        self.standby_mode()
        all_programs = program_meat_probe(self)
        system_heaters = digital_box_heaters_A800()
        self.set_languages("EN")
        if model_has_meat_probe(self):
            all_programs = program_meat_probe(self)
            self.set_temp_meat_probe_pt1000(30)
            self.set_temp_PT1000(25)
            self.meat_probe_activate()
            self.tester.device.button[0].push()
            self.tester.device.button[16].push()
            self.tester.das.set_pwm2 = (200, 50)
            for index, program in enumerate(all_programs.keys()):
                self.text_name(
                    f"Manual check system {program} default,min and max temp and meat probe temp prerunning program",
                    report_create=10,
                )
                self.tester.device.button[3].push(index)
                Temperature_check.proposed_probe(
                    self, program, all_programs, image_area="temp_meat_idle"
                )
                Temperature_check.proposed(
                    self, program, all_programs, image_area="temp"
                )
                Temperature_check.minimum_probe(
                    self, program, all_programs, image_area="temp_meat_idle"
                )
                Temperature_check.minimum(
                    self, program, all_programs, image_area="temp"
                )
                Temperature_check.maximum_probe(
                    self, program, all_programs, image_area="temp_meat_idle"
                )
                Temperature_check.maximum(
                    self, program, all_programs, image_area="temp"
                )
                self.tester.device.button[11].push(randint(3, 20))
                probe_steps = randint(20, 30)
                self.tester.device.button[14].push(probe_steps)
                im = self.grab_image(set_exposure=-5)
                set_oven_temp = self.get_text(
                    self.crop_image(im, ["manual_menu", "temp"])
                )
                set_meat_probe = meat_probe_after_steps(all_programs[program], probe_steps)
                self.compare_text(
                    "Temp meat probe set idle mode",
                    self.crop_image(im, ["meat_probe", "temp_meat_idle"]),
                    set_meat_probe,
                    program,
                )
                self.tester.device.button[17].push()
                self.text_name(
                    f"Manual check system {program} default,min and max temp and meat probe temp running program",
                    report_create=10,
                )
                sleep(1)
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    "Temp set running mode",
                    self.crop_image(im, ["running_menu", "temp"]),
                    set_oven_temp,
                    program,
                )
                self.compare_text(
                    "Temp meat probe set running mode",
                    self.crop_image(im, ["meat_probe", "temp_meat"]),
                    set_meat_probe,
                    program,
                )
                try:
                    temp = int(set_meat_probe)
                except ValueError:
                    temp = 99
                for temp_probe in range(30, temp + 10):
                    self.set_temp_meat_probe_pt1000(temp_probe)
                    sleep(0.5)
                self.check_all_heaters(program, system_heaters)  # check preheat heaters
                sleep(40)
                self.set_languages("EN")
                finish = self.tester.doc.translation_table["strFinish1"]["EN"]
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    "baking stopped meat probe reach the temperature",
                    self.crop_image(im, ["finish_menu", "text"]),
                    finish,
                    program,
                )
                self.set_temp_meat_probe_pt1000(30)
                self.standby_mode()
                self.tester.device.button[0].push()
                self.tester.device.button[16].push()
            self.tester.device.button[0].push()
            self.meat_probe_deactivate()
        else:
            self.text_name(
                f"Model {self.model} not have meat probe program", report_create=20
            )

    def meat_probe_mode_auto(self):
        if model_has_meat_probe(self):
            system_heaters = digital_box_heaters_A800()
            self.set_temp_meat_probe_pt1000(30)
            self.meat_probe_activate()
            self.tester.device.button[0].push()
            self.tester.device.button[7].push()
            self.tester.device.button[16].push()
            menu_meat_probe = self.tester.doc.dish_parameters_meat_probe().keys()
            for index, menuWalk in enumerate(menu_meat_probe):
                for index_level, level in enumerate(range(10)):
                    try:
                        self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                            "levels"
                        ][level]
                    except IndexError:
                        break
                    self.tester.device.button[3].push(index)
                    self.tester.device.button[12].push(level)
                    self.tester.device.button[17].push()
                    sleep(5)
                    if (
                        self.tester.doc.dish_parameters_meat_probe()[menuWalk]["name_2"]
                        != None
                    ):
                        meat_auto_head_1_EN = self.tester.doc.translation_table[
                            menuWalk
                        ]["EN"]
                        meat_auto_head_2_EN = self.tester.doc.translation_table[
                            self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                                "name_2"
                            ]
                        ]["EN"]
                        meat_auto_head_EN = (
                            f"{meat_auto_head_1_EN} {meat_auto_head_2_EN}"
                        )
                    else:
                        meat_auto_head_EN = self.tester.doc.translation_table[menuWalk][
                            "EN"
                        ]
                    meat_auto_level_EN = self.tester.doc.translation_table[
                        self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                            "levels"
                        ][level]["level"]
                    ]["EN"]
                    tempPt1000 = str(
                        int(
                            self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                                "levels"
                            ][level]["reg_temp"]
                        )
                    )
                    temp_meat_prob = str(
                        int(
                            self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                                "levels"
                            ][level]["meat_temp"]
                        )
                    )
                    if level == 0:
                        self.text_name(
                            f"Meat probe running program {meat_auto_head_EN} ",
                            report_create=20,
                        )
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Meat probe temperature oven {meat_auto_level_EN}",
                        self.crop_image(im, ["meat_probe", "temp"]),
                        tempPt1000,
                        language="EN",
                    )
                    self.compare_text(
                        f"Meat probe temperature meat probe {meat_auto_level_EN}",
                        self.crop_image(im, ["meat_probe", "temp_meat"]),
                        temp_meat_prob,
                        language="EN",
                    )
                    self.check_all_heaters(
                        self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                            "levels"
                        ][level]["heater"],
                        system_heaters,
                    )  # check preheat heaters
                    self.tester.device.button[0].push()
                    self.standby_mode()
                    self.tester.device.button[0].push()
                    self.tester.device.button[7].push()
                    self.tester.device.button[16].push()
            self.tester.device.button[0].push()
            self.meat_probe_deactivate()
        else:
            self.text_name(
                f"Model {self.model} not have meat probe program", report_create=20
            )


def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: AutoTestIdleMenuRunning) -> None:
        if function_name == "manual_mode_heaters_max_min_temperature":
            obj.manual_mode_heaters_max_min_temperature()
        elif function_name == "extra_menu_heaters_max_min_temperature":
            obj.extra_menu_heaters_max_min_temperature()
        elif function_name == "cleaning_menu_heaters_max_min_temperature":
            obj.cleaning_menu_heaters_max_min_temperature()
        elif function_name == "steam_menu":
            obj.steam_menu()
        elif function_name == "microwave_menu":
            obj.microwave_menu()
        elif function_name == "meat_probe_mode_heaters_max_min_temperature_manual":
            obj.meat_probe_mode_heaters_max_min_temperature_manual()
        elif function_name == "meat_probe_mode_auto":
            obj.meat_probe_mode_auto()

    return cast(MethodType, auto_test)


def set_up_test_classes(all_models, function_name, class_name):
    module = get_module(__name__)
    for index, models in enumerate(all_models):
        if models not in SUPPORTED_MODELS:
            continue
        attributes = {
            "model": models,
            **get_parametrized_methods_array(
                method_generator, function_name, [[s.strip()] for s in function_name]
            ),
        }
        if index >= 10:
            index = f"_{index}"
        test_case = create_test_case(
            f"M{index}_{models}",
            attributes,
            (
                class_name,
                test_base_factory(eval(f"dc.Model.{models}"), getattr(dc.Brand, SET_BRAND)),
            ),
        )
        register_module_class(test_case, module)



set_up_test_classes(
    [model.name for model in _Bio24Base.Model],
    [
        "manual_mode_heaters_max_min_temperature",
        "extra_menu_heaters_max_min_temperature",
        "cleaning_menu_heaters_max_min_temperature",
        "steam_menu",
        "microwave_menu",
        "meat_probe_mode_heaters_max_min_temperature_manual",
        "meat_probe_mode_auto",
    ],
    AutoTestIdleMenuRunning,
)
