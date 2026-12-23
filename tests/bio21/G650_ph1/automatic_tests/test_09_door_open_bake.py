import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.G650_ph1 import dc, test_base_factory,PARAMETER_PATH_G650_PH1
from time import sleep
from random import randint
from bio21 import DIGITAL_BOX_PATH
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION

def digital_box_heaters_PHASE_1():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase1"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

def check_door(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Check door name",
        im,
        "do or",
    )

def check_preheat(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Preheat name",
        im,
        "Pr ht",
    )

def close_door(self):
    self.tester.das.digital_out[1] = 0
    sleep(4)
    self.tester.das.digital_out[1] = 1

def  cooking_check_door(self,system_heaters):
    for repeat in range(5):
        #sleep(65)
        sleep(3)
        self.tester.das.digital_out[1] = 0
        sleep(2)
        self.text_name(f'check door and heaters running mode repeat= {repeat}',report_create=20)
        check_heaters(self,'DOOR_OPEN',system_heaters)
        check_door(self)
        sleep(2)
        self.tester.das.digital_out[1] = 1
        
def check_heaters(self, program_doc, system_heaters):
    self.check_heaters_ON(system_heaters, program_doc)
    self.check_heaters_OFF(system_heaters, program_doc)

class ProBakeDoorOpenCooking_multifunction(test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)):
    def test_00_cooking_door_check_all_programs(self):
        """
        If device is in running mode and user open the door. All heaters must turn OFF
        and on the icon led display write door.
        """
        system_heaters = digital_box_heaters_PHASE_1()
        all_program =['pro','auto','other','prog']
        self.device_off_G650()
        self.set_temp_PT1000(20)
        for program in all_program:
            self.set_program(program)
            self.tester.device.button[3].push(randint(0,10))
            self.text_name(f'Running mode program = {program}',report_create=30)
            sleep(2)
            self.tester.das.digital_out[1] = 1
            if program == 'prog':
                self.tester.device.button[12].push(2)
            else:
                self.tester.device.button[12].push(1)
            check_preheat(self)
            self.set_temp_PT1000(300)
            sleep(30)
            check_door(self)
            self.set_temp_PT1000(30)
            sleep(5)
            close_door(self)
            cooking_check_door(self,system_heaters)
            self.tester.device.button[0].push(1)
            sleep(2)


class ProBakeDoorOpenCooking_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    
    def test_00_programs_default_temperature(self):
        ProBakeDoorOpenCooking_multifunction.test_00_cooking_door_check_all_programs(self)


class ProBakeDoorOpenCooking_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_programs_default_temperature(self):
        ProBakeDoorOpenCooking_multifunction.test_00_cooking_door_check_all_programs(self)


class ProBakeDoorOpenCooking_steam_assist(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test_00_programs_default_temperature(self):
        ProBakeDoorOpenCooking_multifunction.test_00_cooking_door_check_all_programs(self)
