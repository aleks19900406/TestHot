import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio25.CraftF import dc,test_base_factory
from bio25.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep,time
from random import randint
from bio25 import DIGITAL_BOX_PATH
from tester.helpers.reader import Engine

from tester.helpers.reader.engine import TesseractReader

def image_to_text(image_arr,lang ='EN'):
    reader = TesseractReader(preprocessing=True)
    text_proc = reader.get_text(image_arr,lang)
    #plt.imshow(text_proc)
    #plt.imsave('test_rotate111.jpg',image)
    #plt.show()
    return text_proc

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.ModelF.P_MF_MW_45
class Default_settings(test_base_factory(SET_MODEL, SET_BRAND)):
    
    def test_000_standby(self):
        self.device_off('SL')
        self.standby_mode()
        self.find_menu('HOME_AUTOPROGRAMS')

    def test_001_save_image(self):
        self.tester.device.setLanguages(self.tester.doc.languages.index("EN"))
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
        self.device_off('it')
    def test_004_running_random_push_door_open(self):
        self.standby_mode()
        self.find_menu('HOME_OVEN')
        self.tester.device.encoder[0].push()
        img = self.grab_image(set_exposure=-3)
        if image_to_text(self.crop_image(img, ["oven_menu", "temp"])) != '180':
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
            