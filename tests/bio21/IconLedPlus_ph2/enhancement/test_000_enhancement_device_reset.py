import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph2 import dc, test_base_factory, PARAMETER_PATH_PHASE_2
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.COMBI_MICROWAVE
class Default_settings(test_base_factory(dc.Model.COMBI_MICROWAVE, SET_BRAND)):
    
    def test_000_reset_mute_sound_off(self):
        self.tester.device.factory_reset()
        self.executor.encoder[0].push(5)
        self.executor.button[3].push()
        sleep(3)
        self.mute_sound_enhancement()

    def test_2_check_clock(self):
        import datetime
        for _ in range(2):
            clock = datetime.datetime.now()
            print(f'{clock.hour}:{clock.minute}')
            sleep(1)    
    
    def test10_error_b1(self):
        self.set_temp_PT1000(30)
        for repeat in range(1000*3):
            self.text_name(f"Repeat test {repeat}")
            self.tester.das.main = 0
            sleep(3)
            self.tester.das.main = 1
            sleep(5)
            self.executor.button[1].push()
            sleep(5)
            try:
                im = self.executor.display[0].grab()
                tempRead = self.executor.display[1].grab()
                #print(im.read_text(MY_LOOKUP_TABLE))
                #print(tempRead.read_text(MY_LOOKUP_TABLE).strip())
                if im.read_text(MY_LOOKUP_TABLE)[0:2] == "12":
                    self.true_icon(f"Reset detected time not correct repeat={repeat}",False)
                    self.device_off()
                elif tempRead.read_text(MY_LOOKUP_TABLE).strip() != "1 80":
                    self.true_icon(f"Reset detected temp not correct repeat={repeat}",False)
                    self.device_off()
            except IndexError:
                print("device disconnect cant read display!!")
            self.executor.button[5].push()
            sleep(5)
            self.executor.button[0].push()
    
    