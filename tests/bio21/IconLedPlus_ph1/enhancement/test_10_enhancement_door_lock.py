import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph1 import dc, test_base_factory, PARAMETER_PATH_G650_PH1
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH
import unittest
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.PYRO
repeat_test = 40*4

def check_icon_pyro(self):
    icon_temp = self.executor.icon[21].grab()
    self.compare_icons(
        "Check pyro icon state",
        icon_temp.state.name,
        "ON",
        "ON",
    )


class Default_settings(test_base_factory(SET_MODEL, SET_BRAND),unittest.TestCase):
    @unittest.skip("!!! Test skipped because algorithm change !!!")
    def test_01_door_lock(self):
        for repeatTest in range(repeat_test):
            self.text_name(f"Repeat test {repeatTest}",report_create=30)
            ########################################running mode #######################
            self.text_name("running mode")
            self.tester.das.digital_out[1] = 1
            for repeat in range(8,25,8):
                self.tester.das.main = 0
                sleep(2)
                self.tester.das.main = 1
                # error detected 
                for _ in range (20):
                    if self.tester.das.digital_in[13] == True:
                        break
                    sleep(1)
                self.executor.button[5].push(2)
                sleep(repeat)
                self.tester.das.digital_out[0] = 1
                sleep(3)
                self.tester.das.digital_out[0] = 0
                sleep(2)
                if self.tester.das.digital_in[13] == True:
                    self.true_icon('!!! Repeat door lock ON !!!',self.tester.das.digital_in[13])
                    self.tester.das.digital_out[0] = 1
                    sleep(3)
                    self.tester.das.digital_out[0] = 0
                    sleep(1)
                sleep(5)
                self.false_icon('Relay door lock off',self.tester.das.digital_in[13])
                sleep(55)
                self.executor.button[0].push(2)
                sleep(3)
                im0 = self.executor.display[0].grab()
                im1 = self.executor.display[1].grab()
                self.compare_string(
                        f"Running mode error not detected. Door lock execute before {repeat}",
                        im1.read_text(MY_LOOKUP_TABLE).replace(' ',''),
                        '180',
                        '',
                    )
                self.compare_string(
                    f"Running mode error not detected. Door lock execute before {repeat}",
                        im0.read_text(MY_LOOKUP_TABLE).replace(' ',''),
                        '00:00',
                        '',
                    )
            
            ########################################standby mode #######################
            self.text_name("Standby mode",report_create=30)
            for repeat in range(8,25,8):
                self.tester.das.main = 0
                sleep(2)
                self.tester.das.main = 1
                # error detected 
                for _ in range (20):
                    if self.tester.das.digital_in[13] == True:
                        break
                    sleep(1)
                sleep(repeat)
                self.executor.button[0].push()
                sleep(3)
                self.tester.das.digital_out[0] = 1
                sleep(3)
                self.tester.das.digital_out[0] = 0
                sleep(2)
                if self.tester.das.digital_in[13] == True:
                    self.true_icon('!!! Repeat door lock ON !!!',self.tester.das.digital_in[13])
                self.tester.das.digital_out[0] = 1
                sleep(3)
                self.tester.das.digital_out[0] = 0
                sleep(1)
                sleep(60)
                im0 = self.executor.display[0].grab()
                im1 = self.executor.display[1].grab()
                self.compare_string(
                        f"Standby error not detected. Door lock execute before {repeat}",
                        im1.read_text(MY_LOOKUP_TABLE).replace(' ',''),
                        '180',
                        '',
                    )
                self.compare_string(
                        f"Standby error not detected. Door lock execute before {repeat}",
                        im0.read_text(MY_LOOKUP_TABLE).replace(' ',''),
                        '00:00',
                        '',
                    )
            ############################## Error 6 detected after 3 times ################
            self.text_name("Error 6 detected after 3 times",report_create=30)
            self.tester.das.main = 0
            sleep(2)
            self.tester.das.main = 1
            # error detected 
            for _ in range (20):
                if self.tester.das.digital_in[13] == True:
                    break
                sleep(1)
            sleep(31)
            im = self.executor.display[0].grab()
            self.compare_string(
                "Error detected door not lock",
                im.read_text(MY_LOOKUP_TABLE).replace(' ',''),
                'Er06',
                'Er06',
            )
            self.tester.das.digital_out[0] = 1
            sleep(5)
            self.tester.das.digital_out[0] = 0
    @unittest.skip("!!! Test skipped because algorithm change !!!")   
    def test_02_door_lock_pyro(self):
        for repeatTest in range(repeat_test):
            self.text_name(f"Repeat test {repeatTest}",report_create=30)
            for repeat in range(8,25,8):
                self.tester.das.main = 0
                sleep(5)
                self.tester.das.main = 1
                # error detected 
                for _ in range (20):
                    if self.tester.das.digital_in[13] == True:
                        break
                    sleep(1)
                self.executor.button[3].push(1)
                sleep(3)
                self.executor.button[5].push(1)
                sleep(repeat)
                self.tester.das.digital_out[0] = 1
                sleep(3)
                self.tester.das.digital_out[0] = 0
                sleep(2)
                if self.tester.das.digital_in[13] == True:
                    self.true_icon('!!! Repeat door lock ON !!!',self.tester.das.digital_in[13])
                    self.tester.das.digital_out[0] = 1
                    sleep(3)
                    self.tester.das.digital_out[0] = 0
                    sleep(3)
                self.false_icon('Relay door lock off',self.tester.das.digital_in[13])
                sleep(40)
                im0 = self.executor.display[0].grab()
                check_icon_pyro(self)
                for temp in range(20,300,20):
                    self.set_temp_PT1000(temp)
                    if self.tester.das.digital_in[13] == True:
                        break
                    sleep(1)
                sleep(5)
                self.true_icon('Relay door lock ON',self.tester.das.digital_in[13])
                sleep(repeat)
                self.tester.das.digital_out[0] = 1
                sleep(50)
                self.executor.button[0].push(1)
                sleep(3)
                self.set_temp_PT1000(50)
                sleep(10)
                self.tester.das.digital_out[0] = 0
                sleep(5)
                self.executor.button[1].push(2)
                sleep(3)
                im0 = self.executor.display[0].grab()
                im1 = self.executor.display[1].grab()
                self.compare_string(
                        f"Pyro end error not detected. Door lock execute before {repeat}",
                        im1.read_text(MY_LOOKUP_TABLE).replace(' ',''),
                        '180',
                        '',
                    )
                self.compare_string(
                    f"Pyro end  error not detected. Door lock execute before {repeat}",
                        im0.read_text(MY_LOOKUP_TABLE).replace(' ',''),
                        '00:00',
                        '',
                    )
         

        
        
        