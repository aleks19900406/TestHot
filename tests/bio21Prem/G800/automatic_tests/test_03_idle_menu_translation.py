import os
import xlrd
from difflib import SequenceMatcher
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.G800 import dc,test_base_factory
from lib.steam_menu import steam_menu_nodes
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
AllLevels = ['normal','minus','plus']
doc = Bio21Prem(OVEN_TYPE,OVEN_MODEL,OVEN_BRAND)
doc.configure(DATA_ROOT)
device_G800 = True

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

from bio21Prem.data import NO_MEAT_PROBE_MODEL

def model_has_meat_probe(self):
    return self.model not in NO_MEAT_PROBE_MODEL
    
def rotate_right(self,index=1):
    self.tester.device.encoder[0].push()
    self.tester.device.encoder[0].rotate(index)
    self.tester.device.encoder[0].push()
def rotate_left(self,index=1):
    self.tester.device.encoder[0].push()
    self.tester.device.encoder[0].rotate(-index)
    self.tester.device.encoder[0].push()
class AutoTestIdleMenuTranslation():
    model :str
    
    def standby_mode_menu(self):
        #self.device_off()
        self.standby_mode()
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree 
        for  node in self.tester.doc.menu_tree['Standby',0].children:
            self.text_name(f'Standby menu {node.name}',report_create=30)
            self.w.walk(node)
            #lang = 'EN'
            for lang in self.tester.doc.languages:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                im = self.grab_image(set_exposure=-7)
                if node.name == 'strSubSteam':
                    nodeChange = node.name + '1'
                    string =self.tester.doc.translation_table[nodeChange]['EN']
                    self.compare_text(f'Read standby mode node {node.name}',self.crop_image(im,['auto_menu','body']),self.tester.doc.translation_table[nodeChange][lang],string,lang,language=lang)
                else:    
                    string =self.tester.doc.translation_table[node.name]['EN']
                    self.compare_text(f'Read standby mode node {node.name}',self.crop_image(im,['auto_menu','body']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
            
        self.tester.device.button[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
    
    def manual_mode(self):
        #self.device_off()
        self.standby_mode()
        self.tester.das.set_pwm2 = (200,50)
        self.tester.das.set_pwm1 = (200,50)
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree  
        [self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainSettings',0] if 'strSettingsHeatingSystems' in node.name]
        rotate_left(self)
        self.tester.device.button[0].push()
        sleep(1)
        self.tester.device.button[0].push()
        #self.tester.device.encoder[0].push()
        self.tester.walker.current = self.tester.doc.menu_tree 
        for  index,node in enumerate(self.tester.doc.menu_tree['strMainManual',0].children):
            self.text_name(f'Manual menu prerunning {node.name}',report_create=30)
            if node.name == 'Pizza':
                self.tester.device.encoder[0].rotate(1)
                continue
            sleep(1)
            self.tester.device.encoder[0].push(1)
            for lang in self.tester.doc.languages:
                try:
                    if self.tester.doc.translation_table[node.name[:-1] + '2'][lang] == '#':
                        string =self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]['EN']
                    else:
                        string1 =self.tester.doc.translation_table[node.name][lang]
                        string_en1 =self.tester.doc.translation_table[node.name]['EN']
                        string2 =self.tester.doc.translation_table[node.name[:-1] + '2'][lang]
                        string_en2 =self.tester.doc.translation_table[node.name[:-1] + '2']['EN']
                        string = f'{string1} {string2}'
                        string_en = f'{string_en1} {string_en2}'
                except KeyError:
                    string =self.tester.doc.translation_table[node.name][lang]
                    string_en = self.tester.doc.translation_table[node.name]['EN']
                if node.name != 'strMainAuto':
                    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(f'Read manual mode prerunning system {node.name}',self.crop_image(im,['manual_menu','system']),string,string_en,lang,language=lang)
                    self.grab_image_and_compare(f'Read manual mode prerunning system {node.name}',['manual_menu','system'],string,string_en,lang,activate=True)
            self.text_name(f'Manual menu running mode {node.name}',report_create=30)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            sleep(4)
            for lang in self.tester.doc.languages:
                try:
                    if self.tester.doc.translation_table[node.name[:-1] + '2'][lang] == '#':
                        string =self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]['EN']
                    else:
                        string1 =self.tester.doc.translation_table[node.name][lang]
                        string_en1 =self.tester.doc.translation_table[node.name]['EN']
                        string2 =self.tester.doc.translation_table[node.name[:-1] + '2'][lang]
                        string_en2 =self.tester.doc.translation_table[node.name[:-1] + '2']['EN']
                        string = f'{string1} {string2}'
                        string_en = f'{string_en1} {string_en2}'
                except KeyError:
                    string =self.tester.doc.translation_table[node.name][lang]
                    string_en = self.tester.doc.translation_table[node.name]['EN']
                if node.name != 'strMainAuto':
                    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                    self.grab_image_and_compare(f'Read manual mode running system {node.name}',['running_menu','system'],string,string_en,lang,activate=True)
            self.tester.device.button[17].push()
            self.tester.device.button[16].push(encoder= True)
            self.tester.device.encoder[0].rotate(index+1)
            #rotate_right(self)
            
        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0,50)
        self.tester.das.set_pwm1 = (0,50)
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
    
    def extra_menu(self):
        #self.device_off()
        self.standby_mode()
        self.tester.das.set_pwm2 = (200,50)
        self.tester.das.set_pwm1 = (200,50)
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree 
        for  index, node in enumerate(self.tester.doc.menu_tree['strMainExtra',0].children):
            self.text_name(f'Extra menu prerunning {node.name}',report_create=30)
            self.w.walk(node)
            for lang in self.tester.doc.languages:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string =self.tester.doc.translation_table[node.name]['EN']
                im = self.grab_image(set_exposure=-6)
                self.compare_text(f'Read extra node strMainExtra',self.crop_image(im,['extra_menu','head_start']),self.tester.doc.translation_table['strMainExtra'][lang],string,lang,language=lang)
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Read extra menu name prerunning node {node.name}',self.crop_image(im,['extra_menu','text']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
            self.tester.device.encoder[0].push()
            for lang in self.tester.doc.languages:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string =self.tester.doc.translation_table[node.name]['EN']
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Read extra menu name prerunning(pre start menu)node {node.name}',self.crop_image(im,['extra_menu','head']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
            self.text_name(f'Extra menu running {node.name}',report_create=30)    
            self.tester.device.button[11].push()
            for lang in self.tester.doc.languages:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string =self.tester.doc.translation_table[node.name]['EN']
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Read extra menu running node {node.name}',self.crop_image(im,['running_menu','extra']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            self.tester.device.button[10].push()

        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0,50)
        self.tester.das.set_pwm1 = (0,50)
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
       
    def cleaning_menu(self):
        #self.device_off()
        self.standby_mode()
        self.tester.das.set_pwm2 = (200,50)
        self.tester.das.set_pwm1 = (200,50)
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree 
        for index, node in enumerate(self.tester.doc.menu_tree['strMainCleaning',0].children):
            if index > 0:
                print(f"[cleaning_menu] return to standby before {node.name}")
                self.standby_mode()
                self.tester.walker.current = self.tester.doc.menu_tree
            self.text_name(f'Cleaning menu {node.name}',report_create=30)
            self.w.walk(node)
            #strMainCleaning
            for lang in self.tester.doc.languages:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string =self.tester.doc.translation_table[node.name]['EN']
                im = self.grab_image(set_exposure=-6)
                self.compare_text(f'Read extra node strMainCleaning',self.crop_image(im,['extra_menu','head_start']),self.tester.doc.translation_table['strMainCleaning'][lang],string,lang,language=lang)
                im = self.grab_image(set_exposure=-9)
                self.compare_text(f'Read cleaning menu name prerunning node {node.name}',self.crop_image(im,['extra_menu','text']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
            self.tester.device.encoder[0].push()
            for lang in self.tester.doc.languages:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string =self.tester.doc.translation_table[node.name]['EN']
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Read cleaning mode prerunning node(pre start menu) {node.name}',self.crop_image(im,['auto_menu','head']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
                
                if string == 'Oven Drying':
                    im = self.grab_image(set_exposure=-7)
                    low_en = self.tester.doc.translation_table['strLOW']['EN']
                    medium_en = self.tester.doc.translation_table['strMEDIUM']['EN']
                    high_en = self.tester.doc.translation_table['strHIGH']['EN']
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity node',self.crop_image(im,['cleaning_menu','intensity_text']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
                    rotate_left(self,3)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity prerunning low',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strLOW'][lang],low_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity running low',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strLOW'][lang],low_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    self.tester.device.encoder[0].push()
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity prerunning medium',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strMEDIUM'][lang],medium_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity running medium',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strMEDIUM'][lang],medium_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    self.tester.device.encoder[0].push()
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity prerunning high',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strHIGH'][lang],high_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity running high',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strHIGH'][lang],high_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    self.tester.device.encoder[0].push()
                    sleep(1)
                    rotate_right(self)
                elif string == 'Pyrolysis':
                    low_en = self.tester.doc.translation_table['strLOW']['EN']
                    medium_en = self.tester.doc.translation_table['strMEDIUM']['EN']
                    high_en = self.tester.doc.translation_table['strHIGH']['EN']
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(f'Settings intensity node',self.crop_image(im,['cleaning_menu','intensity_text']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
                    rotate_left(self,3)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity prerunning low',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strLOW'][lang],low_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    self.tester.device.encoder[0].push()
                    sleep(1)
                    im = self.grab_image(set_exposure=-0)
                    self.compare_text(f'Settings intensity running low',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strLOW'][lang],low_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    self.tester.device.encoder[0].push()
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity prerunning medium',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strMEDIUM'][lang],medium_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    self.tester.device.encoder[0].push()
                    sleep(1)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity running medium',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strMEDIUM'][lang],medium_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    self.tester.device.encoder[0].push()
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity prerunning high',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strHIGH'][lang],high_en,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    self.tester.device.encoder[0].push()
                    sleep(1)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings intensity running high',self.crop_image(im,['cleaning_menu','intensity']),self.tester.doc.translation_table['strHIGH'][lang],high_en,lang,language=lang)
                    self.compare_text(f'Read cleaning mode running node {node.name}',self.crop_image(im,['running_menu','extra']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
                    self.tester.device.button[11].push()
                    sleep(1)
                    self.tester.device.encoder[0].push()
                    sleep(1)
                    rotate_right(self) 
                else:
                    if node.name != 'strDescale':
                        self.tester.device.button[11].push()
                        sleep(1)
                        self.tester.device.encoder[0].push()     
                        sleep(1)
                        im = self.grab_image(set_exposure=-6)
                        self.compare_text(f'Read cleaning mode running node {node.name}',self.crop_image(im,['auto_menu','head']),self.tester.doc.translation_table[node.name][lang],string,lang,language=lang)
                        self.tester.device.button[11].push()
                        sleep(1)
                        self.tester.device.encoder[0].push()
            self.tester.device.button[10].push()  
        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0,50)
        self.tester.das.set_pwm1 = (0,50)
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        
    def settings_menu(self):
        #self.device_off()
        self.standby_mode()
        for lang in self.tester.doc.languages:
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree 
            self.text_name(f'Settings menu languages = {lang}',report_create=30)
            for  node in self.tester.doc.menu_tree['strMainSettings',0].children:
                self.w.walk(node)
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string =self.tester.doc.translation_table[node.name]['EN']
                self.grab_image_and_compare(f'Read settings mode node {node.name}',['auto_menu','body'],self.tester.doc.translation_table[node.name][lang],string,lang,activate=True)
                im = self.grab_image(set_exposure=-6)
                if string == 'Time':
                    clock_24_en = self.tester.doc.translation_table['strSettings24h']['EN']
                    clock_12_en = self.tester.doc.translation_table['strSettings12h']['EN']
                    self.tester.device.encoder[0].push()     
                    im = self.ensure_clock_24h(lambda: self.tester.device.button[2].push(), self.tester.doc.translation_table['strSettings24h'][lang].replace(' ', ''), lang, -7)
                    self.compare_text(f'Settings check clock 24h',self.crop_image(im,['settings_menu','clock']), self.tester.doc.translation_table['strSettings24h'][lang].replace(' ', ''),clock_24_en,lang,language=lang)
                    self.tester.device.button[2].push()
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(f'Settings check clock 12h',self.crop_image(im,['settings_menu','clock']),self.tester.doc.translation_table['strSettings12h'][lang].replace(' ', ''),clock_12_en,lang,language=lang)
                    self.tester.device.button[2].push()
                    self.tester.device.button[10].push()
                elif string == 'Volume':
                    rotate_left(self,5)
                    volume_off_en = self.tester.doc.translation_table['strOFF']['EN']
                    volume_low_en = self.tester.doc.translation_table['strLOW']['EN']
                    volume_menium_en = self.tester.doc.translation_table['strMEDIUM']['EN']
                    volume_high_en = self.tester.doc.translation_table['strHIGH']['EN']
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings volume off',self.crop_image(im,['settings_menu','volume_int']),self.tester.doc.translation_table['strOFF'][lang],volume_off_en,lang,language=lang)
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings volume low',self.crop_image(im,['settings_menu','volume_int']),self.tester.doc.translation_table['strLOW'][lang],volume_low_en,lang,language=lang)
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings volume medium',self.crop_image(im,['settings_menu','volume_int']), self.tester.doc.translation_table['strMEDIUM'][lang],volume_menium_en,lang,language=lang)
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings volume high',self.crop_image(im,['settings_menu','volume_int']), self.tester.doc.translation_table['strHIGH'][lang],volume_high_en,lang,language=lang)
                    rotate_left(self,5)
                elif string == 'Night mode':
                    self.tester.device.encoder[0].push()
                    night_from_en = self.tester.doc.translation_table['strFrom']['EN']
                    night_till_en = self.tester.doc.translation_table['strTill']['EN']
                    self.tester.device.encoder[0].rotate(1)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings night mode from',self.crop_image(im,['settings_menu','night_mode_from']), self.tester.doc.translation_table['strFrom'][lang],night_from_en,lang,language=lang)
                    self.tester.device.encoder[0].rotate(1)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings night mode till',self.crop_image(im,['settings_menu','night_mode_till']), self.tester.doc.translation_table['strTill'][lang],night_till_en,lang,language=lang)
                    self.tester.device.button[10].push()           
                elif string == 'Display':
                    self.tester.device.encoder[0].push()
                    im = self.grab_image(set_exposure=-6)
                    display_energy_en = self.tester.doc.translation_table['strDisplayON']['EN']
                    self.compare_text(f'Settings increase energy consumption',self.crop_image(im,['settings_menu','display_energy']), self.tester.doc.translation_table['strDisplayON'][lang],display_energy_en,lang,language=lang)
                    self.tester.device.button[10].push()   
                elif string == 'Heating systems':
                    rotate_left(self,2)
                    im = self.grab_image(set_exposure=-6)
                    heating_system_en = self.tester.doc.translation_table['strSettingsMore']['EN']
                    heating_system_en = self.tester.doc.translation_table['strSettingsLess']['EN' ]
                    self.compare_text(f'Settings increase energy consumption more',self.crop_image(im,['settings_menu','display_heaters']), self.tester.doc.translation_table['strSettingsMore'][lang],heating_system_en,lang,language=lang)
                    rotate_right(self)
                    im = self.grab_image(set_exposure=-6)
                    self.compare_text(f'Settings increase energy consumption less',self.crop_image(im,['settings_menu','display_heaters']), self.tester.doc.translation_table['strSettingsLess'][lang],heating_system_en,lang,language=lang)               
                elif string == 'Reset settings to factory':
                    self.tester.device.encoder[0].push()
                    factory_reset_en = self.tester.doc.translation_table['strSettingsReset']['EN']
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(f'Settings factory reset',self.crop_image(im,['settings_menu','factory_reset']), self.tester.doc.translation_table['strSettingsReset'][lang],factory_reset_en,lang,language=lang)
                    self.tester.device.button[10].push()      
                elif string == 'Water hardness':
                    rotate_left(self,7)
                    for index in range(5):
                        im = self.grab_image(set_exposure=-6)
                        hardness_intensity_en = self.tester.doc.translation_table[f'strSettingsWater{index}']['EN']
                        self.compare_text(f'Settings water hardness intensity{index}',self.crop_image(im,['settings_menu','water_hardness']),self.tester.doc.translation_table[f'strSettingsWater{index}'][lang],hardness_intensity_en,lang,language=lang)
                        rotate_right(self)
            self.tester.device.button[0].push()
            self.standby_mode()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
       
    def steam_menu(self):
        self.tester.das.set_pwm2 = (200,50)
        self.tester.das.set_pwm1 = (200,50)
        if 'CSTEAM' in self.model:
            #self.device_off()
            self.standby_mode()
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree 
            for  node in steam_menu_nodes(self.tester.doc.menu_tree):
                self.text_name(f'Steam menu {node.name}',report_create=30)
                self.w.walk(node)
                for lang in self.tester.doc.languages:
                    try:
                        if self.tester.doc.translation_table[node.name[:-1] + '2'][lang] == '#':
                            string =self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name]['EN']
                        else:
                            string1 =self.tester.doc.translation_table[node.name][lang]
                            string_en1 =self.tester.doc.translation_table[node.name]['EN']
                            string2 =self.tester.doc.translation_table[node.name[:-1] + '2'][lang]
                            string_en2 =self.tester.doc.translation_table[node.name[:-1] + '2']['EN']
                            string = f'{string1} {string2}'
                            string_en = f'{string_en1} {string_en2}'
                    except KeyError:
                        string =self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]['EN']
                    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                    im = self.grab_image(set_exposure=-6)
                    if string_en == 'Sous vide' or string_en =='Steam':
                        image_area =['manual_menu','steam']
                        self.tester.device.encoder[0].rotate(-1)
                        exposure_time = -2
                    else:
                        image_area =['manual_menu','system']
                        exposure_time = -1
                    im = self.grab_image(set_exposure=exposure_time)
                    self.compare_text(f'Read steam mode prerunning node {node.name}',self.crop_image(im,image_area),string,string_en,lang,language=lang)
                self.tester.device.button[11].push()
                if string_en == 'Sous vide' or string_en =='Steam':
                    self.tester.device.encoder[0].push()
                sleep(1)
                for lang in self.tester.doc.languages:
                    try:
                        if self.tester.doc.translation_table[node.name[:-1] + '2'][lang] == '#':
                            string =self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name]['EN']
                        else:
                            string1 =self.tester.doc.translation_table[node.name][lang]
                            string_en1 =self.tester.doc.translation_table[node.name]['EN']
                            string2 =self.tester.doc.translation_table[node.name[:-1] + '2'][lang]
                            string_en2 =self.tester.doc.translation_table[node.name[:-1] + '2']['EN']
                            string = f'{string1} {string2}'
                            string_en = f'{string_en1} {string_en2}'
                    except KeyError:
                        string =self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]['EN']
                    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(f'Read steam mode running node {node.name}',self.crop_image(im,['running_menu','system']),string,string_en,lang,language=lang)
                self.tester.device.button[11].push()
                self.tester.device.encoder[0].push()
                sleep(0.5)
                rotate_right(self)
            self.tester.device.button[0].push()
        else:
            self.text_name(f'Model {self.model} not have steam menu ',report_create=30)
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        self.tester.das.set_pwm2 = (0,50)
        self.tester.das.set_pwm1 = (0,50)
    
    def microwave_menu(self):
        if 'CMW' in self.model:
            #self.device_off()
            self.standby_mode()
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree 
            for  node in self.tester.doc.menu_tree['strMainMW',0].children:
                self.text_name(f'Microwave menu {node.name}',report_create=30)
                self.w.walk(node)
                if node.name =='strSubMicrowave1':
                    self.tester.device.encoder[0].rotate(-1)
                for lang in self.tester.doc.languages:
                    try:
                        if self.tester.doc.translation_table[node.name[:-1] + '2'][lang] == '#':
                            string =self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name]['EN']
                        else:
                            string1 =self.tester.doc.translation_table[node.name][lang]
                            string_en1 =self.tester.doc.translation_table[node.name]['EN']
                            string2 =self.tester.doc.translation_table[node.name[:-1] + '2'][lang]
                            string_en2 =self.tester.doc.translation_table[node.name[:-1] + '2']['EN']
                            string = f'{string1} {string2}'
                            string_en = f'{string_en1} {string_en2}'
                    except KeyError:
                        string =self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]['EN']
                    if node.name =='strSubMicrowave1':
                        system_view = ['manual_menu','microwave2']
                    else:
                        system_view =['manual_menu','system']
                    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                    #self.grab_image_and_compare(f'Read microwave mode prerunning node {node.name}',system_view,string,string_en,lang,activate=True)
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(f'Read microwave mode prerunning node {node.name}',self.crop_image(im,system_view),string,string_en,lang,language=lang)
                if node.name =='strSubMicrowave1':
                    rotate_right(self,20)
                self.tester.device.button[11].push()
                sleep(1)
                for lang in self.tester.doc.languages:
                    try:
                        if self.tester.doc.translation_table[node.name[:-1] + '2'][lang] == '#':
                            string =self.tester.doc.translation_table[node.name][lang]
                            string_en = self.tester.doc.translation_table[node.name]['EN']
                        else:
                            string1 =self.tester.doc.translation_table[node.name][lang]
                            string_en1 =self.tester.doc.translation_table[node.name]['EN']
                            string2 =self.tester.doc.translation_table[node.name[:-1] + '2'][lang]
                            string_en2 =self.tester.doc.translation_table[node.name[:-1] + '2']['EN']
                            string = f'{string1} {string2}'
                            string_en = f'{string_en1} {string_en2}'
                    except KeyError:
                        string =self.tester.doc.translation_table[node.name][lang]
                        string_en = self.tester.doc.translation_table[node.name]['EN']
                    system_view =['running_menu','system']
                    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                    #self.grab_image_and_compare(f'Read microwave mode running node {node.name}',system_view,string,string_en,lang,activate=True)
                    im = self.grab_image(set_exposure=-7)
                    self.compare_text(f'Read microwave mode running node {node.name}',self.crop_image(im,system_view),string,string_en,lang,language=lang)
                self.tester.device.button[11].push()
                self.tester.device.encoder[0].push()
                rotate_right(self) 
            self.tester.device.button[0].push()
        else:
            self.text_name(f'Model {self.model} not have microwave menu ',report_create=30)
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
    
    def finish_menu(self):
        self.standby_mode()
        #self.w = self.tester.walker
        #self.tester.walker.current = self.tester.doc.menu_tree 
        #[self.w.walk(node) for index,node in enumerate(self.tester.doc.menu_tree['strMainManual',0].children) if index==1]
        self.tester.device.button[0].push()
        self.tester.device.encoder[0].rotate(2)
        self.tester.device.encoder[0].push(1)
        sleep(3)
        self.tester.device.button[11].push()
        sleep(3)
        self.tester.device.button[11].push()
        # Finish menu - BAKING FINISHED
        nodeName1 = "strBakingFinished"
        # Finish menu - FINISH? 
        nodeName2 = "strFinish1"
        self.text_name(f'Extra menu prerunning {nodeName2}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN1 =self.tester.doc.translation_table[nodeName1]['EN']
            nodeName_EN2 =self.tester.doc.translation_table[nodeName2]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.compare_text(f"Read finish menu running {nodeName1}", self.crop_image(img,['finish_menu','head']), 
                              self.tester.doc.translation_table[nodeName1][lang], nodeName_EN1, lang, language=lang)

            self.compare_text(f"Read finish menu running {nodeName2}", self.crop_image(img,['finish_menu','text']), 
                              self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)

        # Finish menu - CONTINUE BAKING?
        self.tester.device.encoder[0].rotate(1) 
        nodeName = "strAddTime"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            nodeName_EN1 =self.tester.doc.translation_table[nodeName1]['EN']
            self.compare_text(f"Read finish menu running {nodeName1}", self.crop_image(img,['finish_menu','head']), 
                            self.tester.doc.translation_table[nodeName1][lang], nodeName_EN1, lang, language=lang)
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,['finish_menu','text']), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)

        # Finish menu - ADD TO FAVORITE?
        self.tester.device.encoder[0].rotate(1) 
        nodeName = "strAddFavorite"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            nodeName_EN1 =self.tester.doc.translation_table[nodeName1]['EN']
            self.compare_text(f"Read finish menu running {nodeName1}", self.crop_image(img,['finish_menu','head']), 
                            self.tester.doc.translation_table[nodeName1][lang], nodeName_EN1, lang, language=lang)
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,['finish_menu','text']), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)

        #reset
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        self.tester.device.button[0].push()     
    
    def meat_probe_idle(self):
        if model_has_meat_probe(self):
            #self.device_off()
            self.standby_mode()
            self.set_temp_meat_probe_ntc(30)
            self.meat_probe_activate()
            ####################### check idle menu translation #####################################
            self.text_name(f'Meat probe check idle menu translation',report_create=20)
            self.tester.device.button[0].push()
            for lang in self.tester.doc.languages:
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                meat_head =self.tester.doc.translation_table['strMainMeatprobe'][lang]
                meat_head_EN =self.tester.doc.translation_table['strMainMeatprobe']['EN']
                meat_text = self.tester.doc.translation_table['strMainManual'][lang]
                meat_text_EN = self.tester.doc.translation_table['strMainManual']['EN']
                meat_text_auto = self.tester.doc.translation_table['strMainAuto'][lang]
                meat_text_auto_EN = self.tester.doc.translation_table['strMainAuto']['EN']
                im = self.grab_image(set_exposure=-6)
                self.compare_text(f'Meat probe idle menu head node strMainMeatprobe',self.crop_image(im,['auto_menu','head']),meat_head,meat_head_EN,lang,language=lang)
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Meat probe idle menu text node strMainManual',self.crop_image(im,['auto_menu','body']), meat_text,meat_text_EN,lang,language=lang)
                self.tester.device.button[7].push(encoder=device_G800)
                im = self.grab_image(set_exposure=-7)
                self.compare_text(f'Meat probe idle menu text node strMainAuto',self.crop_image(im,['auto_menu','body']), meat_text_auto,meat_text_auto_EN,lang,language=lang)
                self.tester.device.button[6].push(encoder=device_G800)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
            self.tester.device.button[0].push()
            self.meat_probe_deactivate()
        else:
            self.text_name(f'Model {self.model} not have meat probe program',report_create=20)
            self.standby_mode()
            self.set_temp_meat_probe_ntc(30)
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
            self.set_temp_meat_probe_ntc(30)
            self.meat_probe_activate()
            #######################check auto menu translation #####################################
            self.tester.device.button[0].push()
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.device.encoder[0].push()
            menu_meat_probe=self.tester.doc.dish_parameters_meat_probe().keys()
            for index,menuWalk in enumerate(menu_meat_probe):
                for level in range(10):
                    try:
                        for lang in self.tester.doc.languages:
                            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                            if self.tester.doc.dish_parameters_meat_probe()[menuWalk]['name_2'] != None:
                                meat_auto_head_1 =self.tester.doc.translation_table[menuWalk][lang]
                                meat_auto_head_2 =self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['name_2']][lang]
                                meat_auto_head_1_EN =self.tester.doc.translation_table[menuWalk]['EN']
                                meat_auto_head_2_EN =self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['name_2']]['EN']
                                meat_auto_head = f'{meat_auto_head_1} {meat_auto_head_2}'
                                meat_auto_head_EN = f'{meat_auto_head_1_EN} {meat_auto_head_2_EN}'
                            else:
                                meat_auto_head =self.tester.doc.translation_table[menuWalk][lang]
                                meat_auto_head_EN =self.tester.doc.translation_table[menuWalk]['EN']
                                
                            im = self.grab_image(set_exposure=-6)
                            self.compare_text(f'Auto recipes meat probe node {meat_auto_head}',self.crop_image(im,['meat_probe','head']),meat_auto_head,meat_auto_head_EN,lang,language=lang)
                            meat_auto_text_EN = self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['levels'][level]['level']]['EN']
                            meat_auto_text = self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['levels'][level]['level']][lang]
                            im = self.grab_image(set_exposure=-7)
                            self.compare_text(f'Auto recipes meat probe level {meat_auto_text}',self.crop_image(im,['auto_menu','text']),meat_auto_text,meat_auto_text_EN,lang,language=lang)
                        self.tester.device.encoder[0].rotate(1)
                    except IndexError:
                        break
                
                self.tester.device.button[3].push()
            self.tester.device.button[0].push()
            self.text_name(f'Meat probe check auto menu running translation',report_create=20)
            #######################check auto menu running translation #####################################
            self.tester.device.button[0].push()
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.device.encoder[0].push()
            menu_meat_probe=self.tester.doc.dish_parameters_meat_probe().keys()
            for index,menuWalk in enumerate(menu_meat_probe):
                for level in range(10):
                    try:
                        self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['levels'][level]['level']]['EN']
                    except IndexError:
                        break
                    self.tester.device.button[3].push(index)
                    self.tester.device.encoder[0].rotate(level)
                    self.tester.device.button[11].push()
                    sleep(1)
                    for lang in self.tester.doc.languages:
                        self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                        if self.tester.doc.dish_parameters_meat_probe()[menuWalk]['name_2'] != None:
                            meat_auto_head_1 =self.tester.doc.translation_table[menuWalk][lang]
                            meat_auto_head_2 =self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['name_2']][lang]
                            meat_auto_head_1_EN =self.tester.doc.translation_table[menuWalk]['EN']
                            meat_auto_head_2_EN =self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['name_2']]['EN']
                            meat_auto_head = f'{meat_auto_head_1} {meat_auto_head_2}'
                            meat_auto_head_EN = f'{meat_auto_head_1_EN} {meat_auto_head_2_EN}'
                        else:
                            meat_auto_head =self.tester.doc.translation_table[menuWalk][lang]
                            meat_auto_head_EN =self.tester.doc.translation_table[menuWalk]['EN']
                        meat_auto_level_EN = self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['levels'][level]['level']]['EN']
                        meat_auto_level = self.tester.doc.translation_table[self.tester.doc.dish_parameters_meat_probe()[menuWalk]['levels'][level]['level']][lang]
                        im = self.grab_image(set_exposure=-7)
                        #self.compare_text(f'Running auto meat probe {meat_auto_head_EN}',self.crop_image(im,['meat_probe','system_running']),meat_auto_head,meat_auto_head_EN,lang,language=lang)
                        self.compare_text(f'Running auto meat probe text upper {meat_auto_head_EN}',self.crop_image(im,['meat_probe','text_up']),meat_auto_head,meat_auto_head_EN,lang,language=lang)
                        self.compare_text(f'Running auto meat probe text lower {meat_auto_level_EN}',self.crop_image(im,['meat_probe','text_low']),meat_auto_level,meat_auto_level_EN,lang,language=lang)
                    sleep(1)
                    self.tester.device.button[0].push()
                    self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
                    self.standby_mode()
                    self.tester.device.button[0].push()
                    self.tester.device.button[7].push(encoder=device_G800)
                    self.tester.device.encoder[0].push()
            self.tester.device.button[0].push()
            self.meat_probe_deactivate()
        else:
            self.text_name(f'Model {self.model} not have meat probe program',report_create=20)
    
    def meat_probe_manual(self):
        if model_has_meat_probe(self):
            #######################check manual menu translation #####################################
            #self.device_off()
            self.standby_mode()
            self.set_temp_meat_probe_ntc(30)
            self.meat_probe_activate()
            self.tester.device.button[0].push()
            self.tester.device.encoder[0].push()
            all_programs = program_meat_probe(self)
            for lang in self.tester.doc.languages:
                self.tester.device.encoder[0].rotate(-1)
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string1 =self.tester.doc.translation_table['strTemperatureProbe'][lang]
                string_en1 =self.tester.doc.translation_table['strTemperatureProbe']['EN']
                im = self.grab_image(set_exposure=-6)
                self.compare_text(f'Read manual mode prerunning temperature {string_en1}',self.crop_image(im,['meat_probe','head']),string1,string_en1,lang,language=lang)
            self.tester.device.encoder[0].push()
            menu_meat_probe=['str' + item for item in all_programs.keys()]
            self.text_name(f'Manual menu prerunning system',report_create=20)
            for index,menuWalk in enumerate(menu_meat_probe):
                for index,lang in enumerate(self.tester.doc.languages):
                    try:
                        if self.tester.doc.translation_table[menuWalk[:-1] + '2'][lang] == '#':
                            string =self.tester.doc.translation_table[menuWalk][lang]
                            string_en = self.tester.doc.translation_table[menuWalk]['EN']
                        else:
                            string1 =self.tester.doc.translation_table[menuWalk][lang]
                            string_en1 =self.tester.doc.translation_table[menuWalk]['EN']
                            string2 =self.tester.doc.translation_table[menuWalk[:-1] + '2'][lang]
                            string_en2 =self.tester.doc.translation_table[menuWalk[:-1] + '2']['EN']
                            string = f'{string1} {string2}'
                            string_en = f'{string_en1} {string_en2}'
                    except KeyError:
                        string =self.tester.doc.translation_table[menuWalk][lang]
                        string_en = self.tester.doc.translation_table[menuWalk]['EN']
                    if index % 10 == 0:
                        self.tester.device.encoder[0].rotate(1)
                        self.tester.device.encoder[0].rotate(-1)
                    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                    self.grab_image_and_compare(f'Read manual mode prerunning system {menuWalk}',['meat_probe','system'],string,string_en,lang,activate=True)
                self.tester.device.encoder[0].rotate(1)
                
            self.tester.device.encoder[0].push()    
            for lang in self.tester.doc.languages:
                self.tester.device.encoder[0].rotate(-1)
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                string1 =self.tester.doc.translation_table['strTemp'][lang]
                string_en1 =self.tester.doc.translation_table['strTemp']['EN']
                self.grab_image_and_compare(f'Read manual mode prerunning temperature {string_en1}',['meat_probe','head'],string1,string_en1,lang,activate=True)
            
            self.tester.device.button[9].push()  
        else:
            self.text_name(f'Model {self.model} not have meat probe program',report_create=20)    

def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: AutoTestIdleMenuTranslation) -> None:
        if function_name == 'standby_mode_menu':
            obj.standby_mode_menu()
        elif function_name == 'manual_mode':
            obj.manual_mode()
        elif function_name == 'extra_menu':
            obj.extra_menu()
        elif function_name == 'cleaning_menu':
            obj.cleaning_menu()
        elif function_name == 'settings_menu':
            obj.settings_menu()
        elif function_name == 'steam_menu':
            obj.steam_menu()
        elif function_name =='microwave_menu':
            obj.microwave_menu()
        elif function_name =='finish_menu':
            obj.finish_menu()
        elif function_name =='meat_probe_idle':
            obj.meat_probe_idle()
        elif function_name =='meat_probe_auto':
            obj.meat_probe_auto()
        elif function_name =='meat_probe_manual':
            obj.meat_probe_manual()

    return cast(MethodType, auto_test)

def set_up_test_classes(all_models,function_name,class_name):
    module = get_module(__name__)
   
    for index,models in enumerate(all_models):
        if models not in SUPPORTED_MODELS:
            continue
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
set_up_test_classes([model.name for model in _Bio21PremBase.Model],['standby_mode_menu','manual_mode','extra_menu','cleaning_menu','settings_menu','steam_menu','microwave_menu','finish_menu','meat_probe_idle','meat_probe_auto','meat_probe_manual'],AutoTestIdleMenuTranslation)
