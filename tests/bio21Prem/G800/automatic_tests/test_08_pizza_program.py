import os
from shapely import node
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.G800 import dc,test_base_factory
from bio21Prem.data import SUPPORTED_MODELS
from bio21Prem.data import SELECT_EXECUTOR, TEMP_RANGE,DATA_ROOT
from time import sleep
from random import randint

from time import time
import numpy as np
from types import MethodType
from tester.helpers.unittest_addons import (
    TestCase,
    create_test_case,
    get_module,
    get_parametrized_methods_array,
    register_module_class,
)
from tester._device._bio21_prem._device import _Bio21PremBase
from typing import Callable, cast
from tester._doc._bio21Prem import Bio21Prem
OVEN_TYPE = dc.Type.G800
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.Model.MF_60
from bio21Prem.G800 import DIGITAL_BOX_PATH,PARAMETER_PATH_G800
from bio21Prem.data import pizza_programs
AllLevels = ['normal','minus','plus']
doc = Bio21Prem(OVEN_TYPE,OVEN_MODEL,OVEN_BRAND)
doc.configure(DATA_ROOT)
device_G800 = True
pizza_screen_0 = "strPizzaProgram"
pizza_screen_1 = "strPizzaAddTray"
pizza_screen_2 = "strPizzaPreheat"
pizza_screen_3 = "strPizzaPreheating"
pizza_screen_4 = ["strPizzaPreheatComplete","strPizzaAddPizza"]
pizza_screen_5 = ["strPizzaBaking"]
pizza_screen_6 = "strPizzaReady"
pizza_screen_7 = ["strPizzaFinishTitle","strPizzaPreheat"]
TEMP_OFFSET = 10
def digital_box_heaters_G800():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "G800"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

def program_meat_probe(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "meat_probe", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,'probe'))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def to_seconds(time_str):
    m, s = map(int, time_str.split(":"))
    return m * 60 + s

class AutoTestIdleMenuTranslation():
    model :str
    
    def pizza_translation(self):
        Lang_all = self.tester.doc.languages
        #Lang_all = ['EN']
        self.standby_mode()
        # screen_0
        self.text_name(f'Begin screen 0',report_create=25)
        self.t.device.encoder[0].push()
        string = self.tester.doc.translation_table[pizza_screen_0]['EN']
        for index,lang in enumerate(Lang_all):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            sleep(1)
            im = self.grab_image(set_exposure=-2)
            self.compare_text(f'Begin screen 2min pizza',self.crop_image(im,['pizza_program','2_min']),self.tester.doc.translation_table[pizza_screen_0][lang],string,lang,language=lang, threshold=0.99)
        self.t.device.button[16].push(encoder=device_G800)
        # screen_1
        self.text_name(f'Main menu screen 1',report_create=25)
        for index, pizza_program in enumerate(pizza_programs):
            string = self.tester.doc.translation_table[pizza_program]['EN']
            string_text = self.tester.doc.translation_table[pizza_screen_1]['EN']
            for lang in Lang_all:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                sleep(1)
                im = self.grab_image(set_exposure=-5)
                self.compare_text(f'Main screen program name',self.crop_image(im,['pizza_program','screen_1_program_name']),self.tester.doc.translation_table[pizza_program][lang],string,lang,language=lang, threshold=0.99)
                if index == 0:
                    self.compare_text(f'Main screen text',self.crop_image(im,['pizza_program','screen_1_text']),self.tester.doc.translation_table[pizza_screen_1][lang],string_text,lang,language=lang, threshold=0.99)
            self.t.device.button[3].push(encoder=device_G800)
        self.t.device.button[16].push(encoder=device_G800)
        # screen_2
        self.text_name(f'Start screen 2',report_create=25)
        for index, pizza_program in enumerate(pizza_programs):
            string = self.tester.doc.translation_table[pizza_program]['EN']
            string_text = self.tester.doc.translation_table[pizza_screen_2]['EN']
            for lang in Lang_all:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                sleep(1)
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Start screen head',self.crop_image(im,['pizza_program','screen_2_head']),self.tester.doc.translation_table[pizza_program][lang],string,lang,language=lang, threshold=0.99)
                if index == 0:
                    self.compare_text(f'Start screen text',self.crop_image(im,['pizza_program','screen_2_text']),self.tester.doc.translation_table[pizza_screen_2][lang],string,lang,language=lang, threshold=0.99)
            self.t.device.button[10].push()
            self.t.device.button[3].push(encoder=device_G800)
            self.t.device.button[16].push(encoder=device_G800)
        self.tester.das.digital_out[6] = 1
        sleep(1)
        self.t.device.button[11].push()
        #screen_3 preheating
        self.text_name(f'Preheating screen 3',report_create=25)
        string = self.tester.doc.translation_table[next(iter(pizza_programs))]['EN']
        string_text = self.tester.doc.translation_table[pizza_screen_3]['EN']
        for index,lang in enumerate(Lang_all):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            sleep(1)
            im = self.grab_image(set_exposure=-7)
            self.compare_text(f'Preheating screen head',self.crop_image(im,['pizza_program','screen_2_head']),self.tester.doc.translation_table[next(iter(pizza_programs))][lang],string,lang,language=lang, threshold=0.99)
            self.compare_text(f'Preheating screen text',self.crop_image(im,['pizza_program','screen_3_text']),self.tester.doc.translation_table[pizza_screen_3][lang],string,lang,language=lang, threshold=0.99)
        for temp in range(50, pizza_programs['strPizzaName2min']['temp_max'], 5):
            self.set_temp_PT1000(temp+TEMP_OFFSET)
            sleep(0.2)
        sleep(180)
        # screen_4 preheating complete
        self.text_name(f'Preheating complete screen 4',report_create=25)
        preheat_finished_en = self.tester.doc.translation_table[pizza_screen_4[0]]['EN'] + "\n" + self.tester.doc.translation_table[pizza_screen_4[1]]['EN']
        for index,lang in enumerate(Lang_all):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            sleep(1)
            im = self.grab_image(set_exposure=-5)
            preheat_finished = self.tester.doc.translation_table[pizza_screen_4[0]][lang] + "\n" + self.tester.doc.translation_table[pizza_screen_4[1]][lang]
            self.compare_text(f'Preheating complete screen text',self.crop_image(im,['pizza_program','screen_4_text']),preheat_finished,preheat_finished_en,lang,language=lang, threshold=0.99)
        # door open and close
        #press_min_time = int((to_seconds(pizza_programs[pizza_program]['default']) - to_seconds(pizza_programs[pizza_program]['min']))/10)
        #self.t.device.encoder[0].push()
        #self.t.device.button[14].push(press_min_time+3,encoder=True)
        #self.t.device.encoder[0].push()
        self.tester.das.digital_out[6] = 0
        sleep(3)
        self.tester.das.digital_out[6] = 1
        sleep(3)
        # screen_5 baking
        self.text_name(f'Baking screen 5',report_create=25)
        baking_text_en = self.tester.doc.translation_table[next(iter(pizza_programs))]['EN'] + "\n" + self.tester.doc.translation_table[pizza_screen_5[0]]['EN']
        #string_min = self.tester.doc.translation_table[pizza_screen_5[1]]['EN']
        for index,lang in enumerate(Lang_all):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            sleep(1)
            baking_text = self.tester.doc.translation_table[next(iter(pizza_programs))][lang] + "\n" + self.tester.doc.translation_table[pizza_screen_5[0]][lang]
            im = self.grab_image(set_exposure=-7)
            self.compare_text(f'Baking screen text',self.crop_image(im,['pizza_program','screen_4_text']),baking_text,baking_text_en,lang,language=lang, threshold=0.99)
        baking_time = int(to_seconds(pizza_programs['strPizzaName2min']['min']))
        sleep(baking_time+10)
        # screen_6 finish menu
        self.text_name(f'Finish pizza baking screen 6',report_create=25)
        string_finish = self.tester.doc.translation_table[pizza_screen_6]['EN']
        for index,lang in enumerate(Lang_all):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            sleep(1)
            im = self.grab_image(set_exposure=-7)
            self.compare_text(f'Finish pizza baking',self.crop_image(im,['pizza_program','screen_6_finish']),self.tester.doc.translation_table[pizza_screen_6][lang],string_finish,lang,language=lang, threshold=0.99)
        self.t.device.button[16].push(encoder=device_G800)
        # screen_7 continue baking pizza
        self.text_name(f'Continue pizza baking screen 7',report_create=25)
        string_head = self.tester.doc.translation_table[pizza_screen_7[0]]['EN']
        string_text = self.tester.doc.translation_table[pizza_screen_7[1]]['EN']
        for index,lang in enumerate(Lang_all):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            sleep(1)
            im = self.grab_image(set_exposure=-7)
            self.compare_text(f'Ready new pizza head',self.crop_image(im,['pizza_program','screen_7_next_pizza_head']),self.tester.doc.translation_table[pizza_screen_7[0]][lang],string_head,lang,language=lang, threshold=0.99)
            self.compare_text(f'Ready new pizza text',self.crop_image(im,['pizza_program','screen_7_next_pizza_text']),self.tester.doc.translation_table[pizza_screen_7[1]][lang],string_text,lang,language=lang, threshold=0.99)
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        self.t.device.button[0].push(1)

    def pizza_running(self):
        Lang_all = self.tester.doc.languages
        self.standby_mode()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        system_heaters = digital_box_heaters_G800()
        set_temp_finished = 30
        self.set_temp_PT1000(set_temp_finished)
        for index_main, pizza_program in enumerate(pizza_programs):
            self.text_name(f'Pizza preheat {pizza_program}',report_create=25)
            self.standby_mode()
            # screen 0
            self.t.device.encoder[0].push()
            # screen 1
            self.t.device.button[16].push(encoder=device_G800)
            self.t.device.button[3].push(index_main,encoder=device_G800)
            # screen 2
            self.t.device.button[16].push(encoder=device_G800)
            # screen 3
            sleep(1)
            self.t.device.button[11].push()
            sleep(3)
            preheating_text_en = self.tester.doc.translation_table[pizza_program]['EN']
            for lang in Lang_all:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                sleep(0.5)
                im = self.grab_image(set_exposure=-6)
                self.compare_text(f'Preheating screen head',self.crop_image(im,['pizza_program','screen_2_head']),self.tester.doc.translation_table[pizza_program][lang],preheating_text_en,lang,language=lang, threshold=0.99)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
            self.check_all_heaters('PizzaPreheat', system_heaters,text='Pizza preheating') # check preheat heaters
            for temp in range(set_temp_finished, pizza_programs[pizza_program]['temp_max'], 5):
                self.set_temp_PT1000(temp+TEMP_OFFSET)
                sleep(0.2)
            sleep(180)
            # Preheat complete
            im = self.grab_image(set_exposure=-7)
            self.compare_text(f'Time pizza default',self.crop_image(im,['pizza_program','screen_4_time']),pizza_programs[pizza_program]['default'],pizza_program, threshold=0.99)
            #max
            press_max_time = int((to_seconds(pizza_programs[pizza_program]['max']) - to_seconds(pizza_programs[pizza_program]['default']))/10)
            self.t.device.encoder[0].push()
            self.t.device.button[15].push(press_max_time+3,encoder=True)
            self.t.device.encoder[0].push()
            im = self.grab_image(set_exposure=-7)
            self.compare_text(f'Time pizza max',self.crop_image(im,['pizza_program','screen_4_time']),pizza_programs[pizza_program]['max'],pizza_program, threshold=0.99)
            # min
            press_min_time = int((to_seconds(pizza_programs[pizza_program]['max']) - to_seconds(pizza_programs[pizza_program]['min']))/10)
            self.t.device.encoder[0].push()
            self.t.device.button[14].push(press_min_time+3,encoder=True)
            self.t.device.encoder[0].push()
            im = self.grab_image(set_exposure=-7)
            self.compare_text(f'Time pizza min',self.crop_image(im,['pizza_program','screen_4_time']),pizza_programs[pizza_program]['min'],pizza_program, threshold=0.99)
            # check time pizza min max default
            self.text_name(f'Pizza preheat done {pizza_program}',report_create=25)
            self.t.device.encoder[0].push()
            self.t.device.button[15].push(3,encoder=True)
            self.t.device.encoder[0].push()
            self.tester.das.digital_out[6] = 0
            for temp in range(pizza_programs[pizza_program]['temp_max']+TEMP_OFFSET, 320, -20):
                self.set_temp_PT1000(temp)
                sleep(0.5)
            self.check_all_heaters('PizzaOFFOpenDoor', system_heaters,text='Pizza preheat complete door open') # check preheat heaters
            self.tester.das.digital_out[6] = 1
            sleep(17)
            # baking check heaters
            self.text_name(f'Pizza Baking {pizza_program}',report_create=25)
            self.check_all_heaters('PizzaBakeStart', system_heaters,text='Pizza baking') # check preheat heaters
            for lang in Lang_all:
                baking_text_en = self.tester.doc.translation_table[pizza_program]['EN'] + "\n" + self.tester.doc.translation_table[pizza_screen_5[0]]['EN']
                baking_text = self.tester.doc.translation_table[pizza_program][lang] + "\n" + self.tester.doc.translation_table[pizza_screen_5[0]][lang]
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                sleep(0.5)
                string = self.tester.doc.translation_table[pizza_program]['EN']
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Baking screen head',self.crop_image(im,['pizza_program','screen_4_text']),baking_text,baking_text_en,lang,language=lang, threshold=0.99)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
            ## finish baking
            baking_time = int(to_seconds(pizza_programs[pizza_program]['min']))
            sleep(baking_time+30)
            self.text_name(f'Pizza finish {pizza_program}',report_create=25)
            self.check_all_heaters('PizzaOFF', system_heaters,text='Pizza program stopped') # check preheat heaters
            set_temp_finished = 250
            self.set_temp_PT1000(set_temp_finished)
            sleep(10)
            self.t.device.button[0].push()
            #if index_main == 1:
            #    break
        
def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: AutoTestIdleMenuTranslation) -> None:
        if function_name == 'pizza_translation':
            obj.pizza_translation()
        elif function_name == 'pizza_running':
            obj.pizza_running()

    return cast(MethodType, auto_test)

def set_up_test_classes(all_models,function_name,class_name):
    module = get_module(__name__)
    for index,models in enumerate(all_models):
        if 'PIZZA' in models and models in SUPPORTED_MODELS:
            attributes = {
                "model": models,
                **get_parametrized_methods_array(
                    method_generator, function_name, [[s.strip()] for s in function_name]
                ),
            }
            if index >= 10:
                index = f'_{index}'
            test_case = create_test_case(
                f'M{index}_{models}',
                attributes,
                (
                    class_name,
                    test_base_factory(eval(f"dc.Model.{models}"), dc.Brand.DEFAULT),
                ),
            )
            register_module_class(test_case, module)
            #print(dir(test_case))
set_up_test_classes([model.name for model in _Bio21PremBase.Model],['pizza_translation','pizza_running'],AutoTestIdleMenuTranslation)
