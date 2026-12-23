import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio25.CraftG import dc,test_base_factory
from bio25.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep,time
from random import randint
from bio25 import DIGITAL_BOX_PATH
from tester.helpers.reader import Engine

from tester.helpers.reader.engine import TesseractReader

def digital_box_heaters_craft():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, 'CraftG'))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

def image_to_text_begin(image_arr,lang ='EN'):
        reader = TesseractReader(preprocessing=True)
        text_proc = reader.get_text(image_arr,lang)
        return text_proc
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.ModelG.B_MF_SS_MW_60


def duration(seconds=None):
    def decorator(func):
        func._declared_duration = seconds
        return func
    return decorator

class Default_settings(test_base_factory(SET_MODEL, SET_BRAND)):
    model: str
    def test_000_standby(self):
        print('Entering standby mode')
        self.standby_mode()
        print('Standby mode activated')
    def test_001_save_image(self):
        self.tester.device.setLanguages(self.tester.doc.languages.index("en"))
        im = self.grab_image(set_exposure=-2)
        self.saveImage(im, file="Craft", text_name="test")
    
    def test_002_image_area(self):
        img = self.grab_image(set_exposure=-3)
        time_area = ["display", "standby_clock"]
        self.compare_text(
            f"Check settings default menu",
            self.crop_image(img, time_area),
            "05:02",
            language="ZH-CN",
        )
        img = self.grab_image(set_exposure=-2)
        data_area = ["display", "standby_date"]
        self.compare_text(
            f"Check settings default menu",
            self.crop_image(img, data_area),
            "Saturday 10 February",
            language="EN",
        )
    def test_003_test(self):
        for a in range(10):
            img = self.grab_image(-4)
            img_crop = self.crop_image(img,["display", "all"])
            self.compare_text(f'test 123',img_crop,'Test',threshold=0.9)
            
    def test_004_running_random_push_door_open(self):
        self.standby_mode()
        self.find_menu('HOME_OVEN')
        self.tester.device.encoder[0].push()
        img = self.grab_image(set_exposure=-3)
        if self.image_to_text(self.crop_image(img, ["oven_menu", "temp"])) != '180':
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].rotate(-1)
        self.tester.device.encoder[0].rotate(-2)
        self.tester.device.encoder[0].push()
        sleep(5)
        for repeat in range(1000):
            print('repeat',repeat)
            self.tester.device.button[1].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            self.tester.das.digital_out[self.switch('DOOR')] = 0
            sleep(2)
            self.tester.das.digital_out[self.switch('DOOR')] = 1
            sleep(2)
            temp = 30+(repeat)
            if temp >250:
                temp = 200
            self.set_temp_PT1000(temp)
        self.tester.device.button[0].push()
    def test_005_running_oven_programs_set_low_temperature(self): 
        from random import randint
        # 1. remainder end program to 5min
        # 3. go to oven menu and run all system with set low temperature between 30-80 degree
        # set time to 5min or desome as in settings menu
        # check if device go to running menu
        self.device_off()
        self.standby_mode()
        self.set_temp_PT1000(250)
        self.find_menu('HOME_OVEN')
        self.set_language_manual('en')
        system_heaters = self.digital_box_heaters()
        for index, system_program in enumerate(self.tester.doc.system_programs('Oven')):
            #################### change system
            self.text_name(f'Running system {system_program}',report_create=5)
            self.tester.device.encoder[0].push()
            img = self.grab_image(set_exposure=-3)
            if self.image_to_text(self.crop_image(img, ["oven_menu", "temp"])) != '180':
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].rotate(-1)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(index)
            self.tester.device.encoder[0].push(1)
            # set temperature
            self.tester.device.encoder[0].rotate(1)
            # set time
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push(1)
            self.tester.device.encoder[0].rotate(5)
            self.tester.device.encoder[0].push(1)
            # preheat off
            if self.tester.doc.system_parameters()[system_program]['PLUSMENU']['(FAST)PREHEAT'] == 'YES':
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].push(1)
                self.tester.device.encoder[0].rotate(-3)
                self.tester.device.encoder[0].push(1)
                #######################################
                self.tester.device.encoder[0].rotate(2)
                sleep(1)
            # system not have preheat
            else:
                self.tester.device.encoder[0].rotate(-4)
            
            ### start the program
            self.tester.device.encoder[0].push(1)
            sleep(1)
            self.tester.device.button[3].push(1)
            sleep(5)
            self.tester.device.button[1].push()
            img = self.grab_image(-1)
            print(self.image_to_text(self.crop_image(img, ["running_menu", "stop"])))
            if self.image_to_text(self.crop_image(img, ["running_menu", "stop"])) != 'STOP':
                # device reset
                self.device_off()
                self.standby_mode()
                self.set_temp_PT1000(250)
                self.find_menu('HOME_OVEN')
                self.false_icon('Device freeze',True)
            else:
                self.true_icon("device running",True)
            #self.check_all_heaters(system_program, system_heaters,system_program)  # check preheat heaters
            self.tester.device.encoder[0].push()
            self.tester.device.button[1].push()    
            #self.set_temp_PT1000(5)
        self.tester.device.button[1].push(2)