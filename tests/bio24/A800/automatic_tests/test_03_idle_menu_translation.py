import os
from difflib import SequenceMatcher
from random import randint
from time import sleep, time
from types import MethodType
from typing import Callable, cast

import numpy as np
import xlrd
from bio24.A800 import dc, test_base_factory
from bio24.data import SUPPORTED_MODELS
from bio24.data import DATA_ROOT,SET_BRAND, SELECT_EXECUTOR, TEMP_RANGE,SKIP_MODEL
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
from bio24.A800 import DIGITAL_BOX_PATH, PARAMETER_PATH_A800

AllLevels = ["normal", "minus", "plus"]
doc = Bio24(OVEN_TYPE, OVEN_MODEL, OVEN_BRAND)
doc.configure(DATA_ROOT)


def digital_box_heaters_A800():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "A800"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def program_meat_probe(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(PARAMETER_PATH_A800, "meat_probe", "xlsx")
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "probe"))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


from bio24.data import NO_MEAT_PROBE_MODEL

def model_has_meat_probe(self):
    return self.model not in NO_MEAT_PROBE_MODEL


class AutoTestIdleMenuTranslation:
    model: str

    def standby_mode_menu(self):
        #self.device_off()
        self.standby_mode()
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree
        for node in self.tester.doc.menu_tree["Standby", 0].children:
            self.text_name(f"Standby menu {node.name}", report_create=30)
            self.w.walk(node)
            #lang = 'EN'
            for lang in self.tester.doc.languages:
                self.set_languages(lang)
                if node.name == "strSubSteam":
                    nodeChange = node.name + "1"
                    string = self.tester.doc.translation_table[nodeChange]["EN"]
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Read standby mode node {node.name}",
                        self.crop_image(im, ["auto_menu", "body"]),
                        self.tester.doc.translation_table[nodeChange][lang],
                        string,
                        lang,
                        language=lang,
                    )
                else:
                    string = self.tester.doc.translation_table[node.name]["EN"]
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Read standby mode node {node.name}",
                        self.crop_image(im, ["auto_menu", "body"]),
                        self.tester.doc.translation_table[node.name][lang],
                        string,
                        lang,
                        language=lang,
                    )

        self.tester.device.button[0].push()
        self.set_languages("EN")

    def manual_mode(self):
        if self.model not in ["MW"]:
            #self.device_off()
            self.standby_mode()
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
            self.tester.walker.current = self.tester.doc.menu_tree
            for node in self.tester.doc.menu_tree["strMainManual", 0].children:
                self.text_name(f"Manual menu prerunning {node.name}", report_create=30)
                self.w.walk(node)
                for lang in self.tester.doc.languages:
                    try:
                        if (
                            self.tester.doc.translation_table[node.name[:-1] + "2"][lang]
                            == "#"
                        ):
                            string = self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name]["EN"]
                        else:
                            string1 = self.tester.doc.translation_table[node.name][lang]
                            string_en1 = self.tester.doc.translation_table[node.name]["EN"]
                            string2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ][lang]
                            string_en2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ]["EN"]
                            string = f"{string1} {string2}"
                            string_en = f"{string_en1} {string_en2}"
                    except KeyError:
                        string = self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]["EN"]
                    self.set_languages(lang)
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(
                        f"Read manual mode prerunning system {node.name}",
                        self.crop_image(im, ["manual_menu", "system"]),
                        string,
                        string_en,
                        lang,
                        language=lang,
                    )
                #self.text_name(f"Manual menu running mode {node.name}", report_create=30)
            self.tester.device.button[0].push()
            self.tester.das.set_pwm2 = (0, 50)
            self.set_languages("EN")
        else:
            self.text_name(
                f"Model {self.model} not have manual menu ", report_create=30
            )

    def extra_menu(self):
        #self.device_off()
        self.standby_mode()
        self.tester.das.set_pwm2 = (200, 50)
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree
        count = 0
        for node in self.tester.doc.menu_tree["strMainExtra", 0].children:
            count += 1
            self.text_name(f"Extra menu prerunning {node.name}", report_create=30)
            self.w.walk(node)
            for lang in self.tester.doc.languages:
                self.set_languages(lang)
                string = self.tester.doc.translation_table[node.name]["EN"]
                sleep(0.2)
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    f"Read extra menu prerunning node {node.name}",
                    self.crop_image(im, ["auto_menu", "head"]),
                    self.tester.doc.translation_table[node.name][lang],
                    string,
                    lang,
                    language=lang,
                )
            self.text_name(f"Extra menu running {node.name}", report_create=30)
            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
            for lang in self.tester.doc.languages:
                self.set_languages(lang)
                string = self.tester.doc.translation_table[node.name]["EN"]
                im = self.grab_image(set_exposure=-4)
                self.compare_text(
                    f"Read extra menu running node {node.name}",
                    self.crop_image(im, ["running_menu", "extra"]),
                    self.tester.doc.translation_table[node.name][lang],
                    string,
                    lang,
                    language=lang,
                )
            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0, 50)
        self.set_languages("EN")

    def cleaning_menu(self):
        #self.device_off()
        self.standby_mode()
        self.tester.das.set_pwm2 = (200, 50)
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree
        for node in self.tester.doc.menu_tree["strMainCleaning", 0].children:
            self.text_name(f"Cleaning menu {node.name}", report_create=30)
            self.w.walk(node)
            for lang in self.tester.doc.languages:
                self.set_languages(lang)
                string = self.tester.doc.translation_table[node.name]["EN"]
                im = self.grab_image(set_exposure=-4)
                self.compare_text(
                    f"Read cleaning mode prerunning node {node.name}",
                    self.crop_image(im, ["cleaning_menu", "head"]),
                    self.tester.doc.translation_table[node.name][lang],
                    string,
                    lang,
                    language=lang,
                )
                if string == "OVEN DRYING":
                    im = self.grab_image(set_exposure=-5)
                    intensity_en = self.tester.doc.translation_table["strIntensity"][
                        "EN"
                    ]
                    low_en = self.tester.doc.translation_table["strLOW"]["EN"]
                    medium_en = self.tester.doc.translation_table["strMEDIUM"]["EN"]
                    high_en = self.tester.doc.translation_table["strHIGH"]["EN"]
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity node",
                        self.crop_image(im, ["cleaning_menu", "intensity_text"]),
                        self.tester.doc.translation_table["strIntensity"][lang],
                        intensity_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[11].push(3)
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings intensity prerunning low",
                        self.crop_image(im, ["cleaning_menu", "intensity_pre"]),
                        self.tester.doc.translation_table["strLOW"][lang],
                        low_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    self.close_door()
                    sleep(1)
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity running low",
                        self.crop_image(im, ["cleaning_menu", "intensity"]),
                        self.tester.doc.translation_table["strLOW"][lang],
                        low_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(0.3)
                    self.tester.device.button[16].push()
                    self.tester.device.button[12].push()
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings intensity prerunning medium",
                        self.crop_image(im, ["cleaning_menu", "intensity_pre"]),
                        self.tester.doc.translation_table["strMEDIUM"][lang],
                        medium_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    self.close_door()
                    sleep(1)
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity running medium",
                        self.crop_image(im, ["cleaning_menu", "intensity"]),
                        self.tester.doc.translation_table["strMEDIUM"][lang],
                        medium_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(0.3)
                    self.tester.device.button[16].push()
                    self.tester.device.button[12].push()
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity prerunning high",
                        self.crop_image(im, ["cleaning_menu", "intensity_pre"]),
                        self.tester.doc.translation_table["strHIGH"][lang],
                        high_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    self.close_door()
                    sleep(1)
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings intensity running high",
                        self.crop_image(im, ["cleaning_menu", "intensity"]),
                        self.tester.doc.translation_table["strHIGH"][lang],
                        high_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(0.3)
                    self.tester.device.button[16].push()
                    #self.tester.device.button[12].push()
                elif string == "PYROLYSIS":
                    intensity_en = self.tester.doc.translation_table["strIntensity"][
                        "EN"
                    ]
                    low_en = self.tester.doc.translation_table["strLOW"]["EN"]
                    medium_en = self.tester.doc.translation_table["strMEDIUM"]["EN"]
                    high_en = self.tester.doc.translation_table["strHIGH"]["EN"]
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity node",
                        self.crop_image(im, ["cleaning_menu", "intensity_text"]),
                        self.tester.doc.translation_table["strIntensity"][lang],
                        intensity_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[11].push(3)
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings intensity prerunning low",
                        self.crop_image(im, ["cleaning_menu", "intensity_pre"]),
                        self.tester.doc.translation_table["strLOW"][lang],
                        low_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(1)        
                    self.tester.device.button[16].push()
                    sleep(2)
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity running low",
                        self.crop_image(im, ["cleaning_menu", "intensity"]),
                        self.tester.doc.translation_table["strLOW"][lang],
                        low_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(1)        
                    self.tester.device.button[16].push()
                    sleep(2)
                    self.tester.device.button[12].push()
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings intensity prerunning medium",
                        self.crop_image(im, ["cleaning_menu", "intensity_pre"]),
                        self.tester.doc.translation_table["strMEDIUM"][lang],
                        medium_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(1)        
                    self.tester.device.button[16].push()
                    sleep(2)
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity running medium",
                        self.crop_image(im, ["cleaning_menu", "intensity"]),
                        self.tester.doc.translation_table["strMEDIUM"][lang],
                        medium_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(2)        
                    self.tester.device.button[16].push()
                    sleep(2)
                    self.tester.device.button[12].push()
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings intensity prerunning high",
                        self.crop_image(im, ["cleaning_menu", "intensity_pre"]),
                        self.tester.doc.translation_table["strHIGH"][lang],
                        high_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(1)        
                    self.tester.device.button[16].push()
                    sleep(2)
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings intensity running high",
                        self.crop_image(im, ["cleaning_menu", "intensity"]),
                        self.tester.doc.translation_table["strHIGH"][lang],
                        high_en,
                        lang,
                        language=lang,
                    )
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Read cleaning mode running node {node.name}",
                        self.crop_image(im, ["running_menu", "extra"]),
                        self.tester.doc.translation_table[node.name][lang],
                        string,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[17].push()
                    sleep(2)        
                    self.tester.device.button[16].push()
                else:
                    if node.name != "strDescale":
                        self.tester.device.button[17].push()
                        sleep(1)
                        self.tester.device.button[16].push()
                        sleep(1)
                        im = self.grab_image(set_exposure=-5)
                        self.compare_text(
                            f"Read cleaning mode running node {node.name}",
                            self.crop_image(im, ["auto_menu", "head"]),
                            self.tester.doc.translation_table[node.name][lang],
                            string,
                            lang,
                            language=lang,
                        )
                        self.tester.device.button[17].push()
                        sleep(1)
                        self.tester.device.button[16].push()

        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0, 50)
        self.set_languages("EN")

    def settings_menu(self):  ## to do
        #self.device_off()
        self.standby_mode()
        for lang in self.tester.doc.languages:
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree
            self.text_name(f"Settings menu languages = {lang}", report_create=30)
            for node in self.tester.doc.menu_tree["strMainSettings", 0].children:
                self.w.walk(node)
                self.set_languages(lang)
                string = self.tester.doc.translation_table[node.name]["EN"]
                if string == "CALIBRATE YOUR OVEN":    
                    image_area = ["settings_menu", "calibration_head"]
                else:
                    image_area = ["auto_menu", "head"]
                self.grab_image_and_compare(
                        f"Read settings mode node {node.name}",
                        image_area,
                        self.tester.doc.translation_table[node.name][lang],
                        string,
                        lang,
                        activate=True,
                    )    
                im = self.grab_image(set_exposure=-4)
                if string == "TIME":
                    hours_en = self.tester.doc.translation_table["strSettingsHour"][
                        "EN"
                    ]
                    clock_24_en = self.tester.doc.translation_table["strSettings24h"][
                        "EN"
                    ]
                    clock_12_en = self.tester.doc.translation_table["strSettings12h"][
                        "EN"
                    ]
                    minutes_en = self.tester.doc.translation_table["strSettingsMin"][
                        "EN"
                    ]
                    self.compare_text(
                        f"Settings check hours",
                        self.crop_image(im, ["settings_menu", "hours"]),
                        self.tester.doc.translation_table["strSettingsHour"][lang],
                        hours_en,
                        lang,
                        language=lang,
                    )
                    self.compare_text(
                        f"Settings check minutes",
                        self.crop_image(im, ["settings_menu", "min"]),
                        self.tester.doc.translation_table["strSettingsMin"][lang],
                        minutes_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[3].push()
                    self.tester.device.button[7].push()
                    self.tester.device.button[2].push()
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings check clock 24h",
                        self.crop_image(im, ["settings_menu", "clock"]),
                        self.tester.doc.translation_table["strSettings24h"][
                            lang
                        ].replace(" ", ""),
                        clock_24_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[3].push()
                    self.tester.device.button[6].push()
                    self.tester.device.button[2].push()
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings check clock 12h",
                        self.crop_image(im, ["settings_menu", "clock"]),
                        self.tester.doc.translation_table["strSettings12h"][
                            lang
                        ].replace(" ", ""),
                        clock_12_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[8].push()
                elif string == "VOLUME":
                    self.tester.device.button[6].push(5)
                    volume_off_en = self.tester.doc.translation_table["strOFF"]["EN"]
                    volume_low_en = self.tester.doc.translation_table["strLOW"]["EN"]
                    volume_menium_en = self.tester.doc.translation_table["strMEDIUM"][
                        "EN"
                    ]
                    volume_high_en = self.tester.doc.translation_table["strHIGH"]["EN"]
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings volume off",
                        self.crop_image(im, ["settings_menu", "volume_int"]),
                        self.tester.doc.translation_table["strOFF"][lang],
                        volume_off_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[7].push()
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings volume low",
                        self.crop_image(im, ["settings_menu", "volume_int"]),
                        self.tester.doc.translation_table["strLOW"][lang],
                        volume_low_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[7].push()
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings volume medium",
                        self.crop_image(im, ["settings_menu", "volume_int"]),
                        self.tester.doc.translation_table["strMEDIUM"][lang],
                        volume_menium_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[7].push()
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings volume high",
                        self.crop_image(im, ["settings_menu", "volume_int"]),
                        self.tester.doc.translation_table["strHIGH"][lang],
                        volume_high_en,
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[6].push(5)
                elif string == "NIGHT MODE":
                    night_from_en = self.tester.doc.translation_table["strFrom"]["EN"]
                    night_till_en = self.tester.doc.translation_table["strTill"]["EN"]
                    self.compare_text(
                        f"Settings night mode from",
                        self.crop_image(im, ["settings_menu", "night_mode_from"]),
                        self.tester.doc.translation_table["strFrom"][lang],
                        night_from_en,
                        lang,
                        language=lang,
                    )
                    self.compare_text(
                        f"Settings night mode till",
                        self.crop_image(im, ["settings_menu", "night_mode_till"]),
                        self.tester.doc.translation_table["strTill"][lang],
                        night_till_en,
                        lang,
                        language=lang,
                    )
                elif string == "DISPLAY":
                    self.tester.device.button[7].push()
                    display_energy_en = self.tester.doc.translation_table[
                        "strDisplayON"
                    ]["EN"]
                    self.compare_text(
                        f"Settings increase energy consumption",
                        self.crop_image(im, ["settings_menu", "display_energy"]),
                        self.tester.doc.translation_table["strDisplayON"][lang],
                        display_energy_en,
                        lang,
                        language=lang,
                    )
                elif string == "HEATING SYSTEMS":
                    heating_system_en = self.tester.doc.translation_table[
                        "strSettingsShowMoreSystems"
                    ]["EN"]
                    self.compare_text(
                        f"Settings increase energy consumption",
                        self.crop_image(im, ["settings_menu", "display_heaters"]),
                        self.tester.doc.translation_table["strSettingsShowMoreSystems"][
                            lang
                        ],
                        heating_system_en,
                        lang,
                        language=lang,
                    )
                elif string == "RESET SETTINGS TO FACTORY":
                    factory_reset_en = self.tester.doc.translation_table[
                        "strSettingsReset"
                    ]["EN"]
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Settings factory reset",
                        self.crop_image(im, ["settings_menu", "factory_reset"]),
                        self.tester.doc.translation_table["strSettingsReset"][lang],
                        factory_reset_en,
                        lang,
                        language=lang,
                    )
                elif string == "WATER HARDNESS":
                    self.tester.device.button[6].push(5)
                    for index in range(5):
                        im = self.grab_image(set_exposure=-4)
                        hardness_intensity_en = self.tester.doc.translation_table[
                            f"strSettingsWater{index}"
                        ]["EN"]
                        self.compare_text(
                            f"Settings water hardness intensity{index}",
                            self.crop_image(im, ["settings_menu", "water_hardness"]),
                            self.tester.doc.translation_table[
                                f"strSettingsWater{index}"
                            ][lang],
                            hardness_intensity_en,
                            lang,
                            language=lang,
                        )
                        self.tester.device.button[7].push()
                elif string == "CALIBRATE YOUR OVEN":
                    # infoCalibration
                    # strCalibrationProgramTime
                    # infoCalibrationPosition
                    CalibrationProgramTime_en = self.tester.doc.translation_table["strOFF"]["EN"]
                    infoCalibration_en = self.tester.doc.translation_table["strLOW"]["EN"]
                    infoCalibrationPosition_en = self.tester.doc.translation_table["strMEDIUM"][
                        "EN"
                    ]
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings calibration time",
                        self.crop_image(im, ["settings_menu", "calibration_time"]),
                        self.tester.doc.translation_table["strCalibrationProgramTime"][lang],
                        CalibrationProgramTime_en,
                        lang,
                        language=lang,
                    )
                    if (self.model == "CST_45" or self.model == "CST_60"):
                        CALIBRATION_TIME = '6'
                    else:
                        CALIBRATION_TIME = '4'
                        
                    self.compare_text(
                        f"Settings calibration max time",
                        self.crop_image(im, ["settings_menu", "calibration_number"]),
                        CALIBRATION_TIME,
                        CalibrationProgramTime_en,
                        'EN',
                        language='EN',
                    )
                    self.tester.device.button[16].push()
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings calibration info text",
                        self.crop_image(im, ["settings_menu", "calibration_text"]),
                        self.tester.doc.translation_table["infoCalibration"][lang],
                        'infoCalibration',
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[7].push()
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Settings calibration info position",
                        self.crop_image(im, ["settings_menu", "calibration_text"]),
                        self.tester.doc.translation_table["infoCalibrationPosition"][lang],
                        'infoCalibrationPosition',
                        lang,
                        language=lang,
                    )
                    self.tester.device.button[10].push()
            self.tester.device.button[0].push()
            self.standby_mode()
        self.set_languages("EN")

    def steam_menu(self):
        self.tester.das.set_pwm2 = (200, 50)
        if self.model in["CST_45","T3v1_45","CST_60"]:
            #self.device_off()
            self.standby_mode()
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree
            for node in self.tester.doc.menu_tree["strSubSteam", 0].children:
                self.text_name(f"Steam menu {node.name}", report_create=30)
                self.w.walk(node)
                for lang in self.tester.doc.languages:
                    try:
                        if (
                            self.tester.doc.translation_table[node.name[:-1] + "2"][
                                lang
                            ]
                            == "#"
                        ):
                            string = self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name][
                                "EN"
                            ]
                        else:
                            string1 = self.tester.doc.translation_table[node.name][lang]
                            string_en1 = self.tester.doc.translation_table[node.name][
                                "EN"
                            ]
                            string2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ][lang]
                            string_en2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ]["EN"]
                            string = f"{string1} {string2}"
                            string_en = f"{string_en1} {string_en2}"
                    except KeyError:
                        string = self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]["EN"]
                    self.tester.device.setLanguages(
                        self.tester.doc.languages.index(lang)
                    )
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Read microwave mode running node {node.name}",
                        self.crop_image(im, ["manual_menu", "system"]),
                        string,
                        string_en,
                        lang,
                        language=lang,
                    )
                """self.tester.device.button[17].push()
                if string_en == "Sous vide" or string_en == "Steam":
                    self.tester.device.button[16].push()
                sleep(1)
                for lang in self.tester.doc.languages:
                    try:
                        if (
                            self.tester.doc.translation_table[node.name[:-1] + "2"][
                                lang
                            ]
                            == "#"
                        ):
                            string = self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name][
                                "EN"
                            ]
                        else:
                            string1 = self.tester.doc.translation_table[node.name][lang]
                            string_en1 = self.tester.doc.translation_table[node.name][
                                "EN"
                            ]
                            string2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ][lang]
                            string_en2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ]["EN"]
                            string = f"{string1} {string2}"
                            string_en = f"{string_en1} {string_en2}"
                    except KeyError:
                        string = self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]["EN"]
                    self.tester.device.setLanguages(
                        self.tester.doc.languages.index(lang)
                    )
                    im = self.grab_image(set_exposure=-4)
                    self.compare_text(
                        f"Read steam mode running node {node.name}",
                        self.crop_image(im, ["running_menu", "system"]),
                        string,
                        string_en,
                        lang,
                        language=lang,
                    )
                self.tester.device.button[17].push()
                self.tester.device.button[16].push()"""
            self.tester.device.button[0].push()
        else:
            self.text_name(f"Model {self.model} not have steam menu ", report_create=30)
        self.set_languages("EN")
        self.tester.das.set_pwm2 = (0, 50)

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
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree
            for node in self.tester.doc.menu_tree["strMainMW", 0].children:
                self.text_name(f"Microwave prerunning menu {node.name}", report_create=30)
                self.w.walk(node)
                for lang in self.tester.doc.languages:
                    try:
                        if (
                            self.tester.doc.translation_table[node.name[:-1] + "2"][
                                lang
                            ]
                            == "#"
                        ):
                            string = self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name][
                                "EN"
                            ]
                        else:
                            string1 = self.tester.doc.translation_table[node.name][lang]
                            string_en1 = self.tester.doc.translation_table[node.name][
                                "EN"
                            ]
                            string2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ][lang]
                            string_en2 = self.tester.doc.translation_table[
                                node.name[:-1] + "2"
                            ]["EN"]
                            string = f"{string1} {string2}"
                            string_en = f"{string_en1} {string_en2}"
                    except KeyError:
                        string = self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]["EN"]
                    if node.name == "strSubMicrowave1":
                        system_view = ["manual_menu", "microwave"]
                        self.tester.device.button[15].push(10)
                    else:
                        system_view = ["manual_menu", "system"]
                    self.tester.device.setLanguages(
                        self.tester.doc.languages.index(lang)
                    )
                    # self.grab_image_and_compare(f'Read microwave mode prerunning node {node.name}',system_view,string,string_en,lang,activate=True)
                    im = self.grab_image(set_exposure=-5)
                    self.compare_text(
                        f"Read microwave mode prerunning node {node.name}",
                        self.crop_image(im, system_view),
                        string,
                        string_en,
                        lang,
                        language=lang,
                    )
            self.tester.device.button[0].push()
        else:
            self.text_name(
                f"Model {self.model} not have microwave menu ", report_create=30
            )
        self.set_languages("EN")

    def finish_menu(self):
        # path to finish menu
        self.standby_mode()
        self.tester.device.button[0].push()
        self.tester.device.button[16].push()
        self.tester.device.button[17].push()
        sleep(5)
        self.tester.device.button[17].push()
        # Finish menu - BAKING FINISHED
        nodeName_baking = "strBakingFinished"
        nodeName_finish = "strFinish1"
        self.text_name(f"Check finish menu {nodeName_baking}", report_create=30)
        for lang in self.tester.doc.languages:
            self.set_languages(lang)
            img = self.grab_image(set_exposure=-5)
            nodeName_EN = self.tester.doc.translation_table[nodeName_baking]["EN"]
            # text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            # print("text:", text)
            self.compare_text(
                f"Read finish menu {nodeName_baking}",
                self.crop_image(img, ["finish_menu", "head"]),
                self.tester.doc.translation_table[nodeName_baking][lang],
                nodeName_EN,
                lang,
                language=lang,
            )

            # Finish menu - FINISH?
            self.set_languages(lang)
            nodeName_EN = self.tester.doc.translation_table[nodeName_finish]["EN"]
            # text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            # print("text:", text)
            self.compare_text(
                f"Read finish menu {nodeName_finish}",
                self.crop_image(img, ["finish_menu", "text"]),
                self.tester.doc.translation_table[nodeName_finish][lang],
                nodeName_EN,
                lang,
                language=lang,
            )

        # Finish menu - CONTINUE BAKING?
        self.tester.device.button[3].push()
        nodeName = "strAddTime"
        self.text_name(f"Check finish menu {nodeName}", report_create=30)
        for lang in self.tester.doc.languages:
            self.set_languages(lang)
            img = self.grab_image(set_exposure=-5)
            nodeName_EN = self.tester.doc.translation_table[nodeName]["EN"]
            # text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            # print("text:", text)
            self.compare_text(
                f"Read finish menu {nodeName}",
                self.crop_image(img, ["finish_menu", "text"]),
                self.tester.doc.translation_table[nodeName][lang],
                nodeName_EN,
                lang,
                language=lang,
            )

        # Finish menu - ADD TO FAVORITE?
        self.tester.device.button[3].push()
        nodeName = "strAddFavorite"
        self.text_name(f"Check finish menu {nodeName}", report_create=30)
        for lang in self.tester.doc.languages:
            self.set_languages(lang)
            img = self.grab_image(set_exposure=-5)
            nodeName_EN = self.tester.doc.translation_table[nodeName]["EN"]
            # text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            # print("text:", text)
            self.compare_text(
                f"Read finish menu {nodeName}",
                self.crop_image(img, ["finish_menu", "text"]),
                self.tester.doc.translation_table[nodeName][lang],
                nodeName_EN,
                lang,
                language=lang,
            )

        # reset
        self.set_languages("EN")
        self.tester.device.button[0].push()

    def meat_probe_idle(self):
        if model_has_meat_probe(self):
            #self.device_off()
            self.standby_mode()
            self.set_temp_meat_probe_pt1000(30)
            self.meat_probe_activate()
            ####################### check idle menu translation #####################################
            self.text_name(f"Meat probe check idle menu translation", report_create=20)
            self.tester.device.button[0].push()
            for index,lang in enumerate(self.tester.doc.languages):
                self.set_languages(lang)
                meat_head = self.tester.doc.translation_table["strMainMeatprobe"][lang]
                meat_head_EN = self.tester.doc.translation_table["strMainMeatprobe"][
                    "EN"
                ]
                meat_text = self.tester.doc.translation_table["strMainManual"][lang]
                meat_text_EN = self.tester.doc.translation_table["strMainManual"]["EN"]
                meat_text_auto = self.tester.doc.translation_table["strMainAuto"][lang]
                meat_text_auto_EN = self.tester.doc.translation_table["strMainAuto"][
                    "EN"
                ]
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    f"Meat probe idle menu head node strMainMeatprobe",
                    self.crop_image(im, ["auto_menu", "head"]),
                    meat_head,
                    meat_head_EN,
                    lang,
                    language=lang,
                )
                self.compare_text(
                    f"Meat probe idle menu text node strMainManual",
                    self.crop_image(im, ["meat_probe", "body"]),
                    meat_text,
                    meat_text_EN,
                    lang,
                    language=lang,
                )
                self.tester.device.button[7].push()
                im = self.grab_image(set_exposure=-5)
                self.compare_text(
                    f"Meat probe idle menu text node strMainAuto",
                    self.crop_image(im, ["meat_probe", "body"]),
                    meat_text_auto,
                    meat_text_auto_EN,
                    lang,
                    language=lang,
                )
                self.tester.device.button[6].push()
            self.set_languages("EN")
            self.tester.device.button[0].push()
            self.meat_probe_deactivate()
        else:
            self.text_name(
                f"Model {self.model} not have meat probe program", report_create=20
            )
            self.standby_mode()
            self.set_temp_meat_probe_pt1000(30)
            self.meat_probe_activate()
            # the probe is connected, the menu must not offer it
            try:
                self.tester.device.button[0].push()
                im = self.grab_image(set_exposure=-5)
                meat_head = self.tester.doc.translation_table['strMainMeatprobe']['EN']
                read = self.get_text(self.crop_image(im,['auto_menu','head']))
                similarity = SequenceMatcher(None, ''.join(read.lower().split()), ''.join(meat_head.lower().split())).ratio()
                with self.subTest(msg=f'Model {self.model} must not show the meat probe menu'):
                    self.assertLess(similarity, 0.8, f'Meat probe menu {meat_head!r} shown, read {read!r}')
            finally:
                self.meat_probe_deactivate()

    def meat_probe_auto(self):
        if model_has_meat_probe(self):
            #self.device_off()
            self.standby_mode()
            self.set_temp_meat_probe_pt1000(30)
            self.meat_probe_activate()
            #######################check auto menu translation #####################################
            self.tester.device.button[0].push()
            self.tester.device.button[7].push()
            self.tester.device.button[16].push()
            menu_meat_probe = self.tester.doc.dish_parameters_meat_probe().keys()
            for index, menuWalk in enumerate(menu_meat_probe):
                for level in range(10):
                    try:
                        for lang in self.tester.doc.languages:
                            self.tester.device.setLanguages(
                                self.tester.doc.languages.index(lang)
                            )
                            if (
                                self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                                    "name_2"
                                ]
                                != None
                            ):
                                meat_auto_head_1 = self.tester.doc.translation_table[
                                    menuWalk
                                ][lang]
                                meat_auto_head_2 = self.tester.doc.translation_table[
                                    self.tester.doc.dish_parameters_meat_probe()[
                                        menuWalk
                                    ]["name_2"]
                                ][lang]
                                meat_auto_head_1_EN = self.tester.doc.translation_table[
                                    menuWalk
                                ]["EN"]
                                meat_auto_head_2_EN = self.tester.doc.translation_table[
                                    self.tester.doc.dish_parameters_meat_probe()[
                                        menuWalk
                                    ]["name_2"]
                                ]["EN"]
                                meat_auto_head = (
                                    f"{meat_auto_head_1} {meat_auto_head_2}"
                                )
                                meat_auto_head_EN = (
                                    f"{meat_auto_head_1_EN} {meat_auto_head_2_EN}"
                                )
                            else:
                                meat_auto_head = self.tester.doc.translation_table[
                                    menuWalk
                                ][lang]
                                meat_auto_head_EN = self.tester.doc.translation_table[
                                    menuWalk
                                ]["EN"]

                            im = self.grab_image(set_exposure=-4)
                            self.compare_text(
                                f"Auto recipes meat probe node {meat_auto_head}",
                                self.crop_image(im, ["auto_menu", "head"]),
                                meat_auto_head,
                                meat_auto_head_EN,
                                lang,
                                language=lang,
                            )
                            meat_auto_text_EN = self.tester.doc.translation_table[
                                self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                                    "levels"
                                ][level]["level"]
                            ]["EN"]
                            meat_auto_text = self.tester.doc.translation_table[
                                self.tester.doc.dish_parameters_meat_probe()[menuWalk][
                                    "levels"
                                ][level]["level"]
                            ][lang]
                            self.compare_text(
                                f"Auto recipes meat probe level {meat_auto_text}",
                                self.crop_image(im, ["auto_menu", "text"]),
                                meat_auto_text,
                                meat_auto_text_EN,
                                lang,
                                language=lang,
                            )
                        self.tester.device.button[12].push()
                    except IndexError:
                        break
                self.tester.device.button[3].push()
            self.tester.device.button[0].push()
            self.meat_probe_deactivate()
        else:
            self.text_name(
                f"Model {self.model} not have meat probe program", report_create=20
            )

    def meat_probe_manual(self):
        if model_has_meat_probe(self):
            #######################check manual menu translation #####################################
            #self.device_off()
            self.standby_mode()
            self.set_temp_meat_probe_pt1000(30)
            self.meat_probe_activate()
            self.tester.device.button[0].push()
            self.tester.device.button[16].push()
            all_programs = program_meat_probe(self)
            menu_meat_probe = ["str" + item for item in all_programs.keys()]
            for index, menuWalk in enumerate(menu_meat_probe):
                self.text_name(
                    f"Manual menu prerunning translation {menuWalk}", report_create=20
                )
                self.tester.device.button[3].push(index)
                for lang in self.tester.doc.languages:
                    try:
                        if (
                            self.tester.doc.translation_table[menuWalk[:-1] + "2"][lang]
                            == "#"
                        ):
                            string = self.tester.doc.translation_table[menuWalk][lang]
                            string_en = self.tester.doc.translation_table[menuWalk][
                                "EN"
                            ]
                        else:
                            string1 = self.tester.doc.translation_table[menuWalk][lang]
                            string_en1 = self.tester.doc.translation_table[menuWalk][
                                "EN"
                            ]
                            string2 = self.tester.doc.translation_table[
                                menuWalk[:-1] + "2"
                            ][lang]
                            string_en2 = self.tester.doc.translation_table[
                                menuWalk[:-1] + "2"
                            ]["EN"]
                            string = f"{string1} {string2}"
                            string_en = f"{string_en1} {string_en2}"
                    except KeyError:
                        string = self.tester.doc.translation_table[menuWalk][lang]
                        string_en = self.tester.doc.translation_table[menuWalk]["EN"]
                    self.tester.device.setLanguages(
                        self.tester.doc.languages.index(lang)
                    )
                    self.grab_image_and_compare(
                        f"Read manual mode prerunning system {menuWalk}",
                        ["meat_probe", "system"],
                        string,
                        string_en,
                        lang,
                        activate=True,
                    )
                self.tester.device.button[17].push()
                self.text_name(
                    f"Manual menu running translation {menuWalk}", report_create=20
                )
                sleep(3)
                self.tester.device.button[0].push()
                self.set_languages("EN")
                sleep(1)
                self.device_reconnect()
                self.tester.device.button[0].push()
                self.tester.device.button[16].push()
                # sleep(1)
            self.tester.device.button[0].push()
            self.meat_probe_deactivate()
        else:
            self.text_name(
                f"Model {self.model} not have meat probe program", report_create=20
            )


def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: AutoTestIdleMenuTranslation) -> None:
        if function_name == "standby_mode_menu":
            obj.standby_mode_menu()
        elif function_name == "manual_mode":
            obj.manual_mode()
        elif function_name == "extra_menu":
            obj.extra_menu()
        elif function_name == "cleaning_menu":
            obj.cleaning_menu()
        elif function_name == "settings_menu":
            obj.settings_menu()
        elif function_name == "steam_menu":
            obj.steam_menu()
        elif function_name == "microwave_menu":
            obj.microwave_menu()
        elif function_name == "finish_menu":
            obj.finish_menu()
        elif function_name == "meat_probe_idle":
            obj.meat_probe_idle()
        elif function_name == "meat_probe_auto":
            obj.meat_probe_auto()
        elif function_name == "meat_probe_manual":
            obj.meat_probe_manual()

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
        "standby_mode_menu",
        "manual_mode",
        "extra_menu",
        "cleaning_menu",
        "settings_menu",
        "steam_menu",
        "microwave_menu",
        "finish_menu",
        "meat_probe_idle",
        "meat_probe_auto",
        "meat_probe_manual",
    ],
    AutoTestIdleMenuTranslation,
)
