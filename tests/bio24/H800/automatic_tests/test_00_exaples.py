import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio24.H800 import dc,test_base_factory
#from bio21.IconLedPlus_ph1 import dc,test_base_factory
from bio24.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep,time
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio24 import DIGITAL_BOX_PATH
from tester.helpers.reader import Engine
import random
from tester.helpers.reader.engine import TesseractReader

def image_to_text(image_arr,lang ='EN'):
    reader = TesseractReader(preprocessing=True)
    text_proc = reader.get_text(image_arr,lang)
    #plt.imshow(text_proc)
    #plt.imsave('test_rotate111.jpg',image)
    #plt.show()
    return text_proc

def digital_box_heaters_H800():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, 'H800'))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MF_60
class Default_settings(test_base_factory(SET_MODEL, SET_BRAND)):
    def test_000_grab_icon(self):
        # go to running and grab icon
        self.tester.device.button[0].push()
        sleep(1)
        self.tester.device.button[20].push()
        sleep(1)
        for index in range(0,22):    
            self.compare_icon(f'preheat icon ON {index}',self.tester.device.icon[index].grab(),7)
        self.tester.device.button[20].push()
        sleep(1)
        for index in range(0,22):  
            self.compare_icon(f'preheat icon OFF {index}',self.tester.device.icon[index].grab(),0)
        #im = self.grab_image()
        
        #self.compare_icon('test led light',self.tester.device.icon[4].grab(),7)
        #for _ in range(10):
         #   im = self.grab_image()
          #  self.compare_text(f'test image',im,'12:00')
        self.tester.device.button[0].push()

    def test_001_meat_probe(self):
        self.meat_probe_activate()
    
    def test_002_temp_test(self):
        img = self.grab_image(set_exposure=-4)
        cropImage =  ['display','all']
        self.compare_text(f"Check settings default menu", self.crop_image(img,cropImage), 'test', language='EN')
    
    def test_003_save_image(self):
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        im = self.grab_image(set_exposure=-4)
        self.saveImage(im,'test123') 
    
    def test_004_check_system(self):
        system_heaters = digital_box_heaters_H800()
        self.tester.device.button[0].push()
        for a in range(10):
            self.tester.device.button[9].push()
            sleep(2)
            self.check_all_heaters('SubSteamClean', system_heaters) # check preheat heaters
    
    def test_005_read_time(self):
        for index in range (30,250,5):
            im = self.grab_image(set_exposure=-5)
            temp_read = self.get_text(self.crop_image(im,['manual_menu','temp_begin']),'EN')
            print(temp_read)
            self.compare_text("power min", self.crop_image(im,['manual_menu','temp_begin']), f'{index}', 'test temp')
            self.tester.device.button[7].push()  
    
    def test_006_running_repeating(self):
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree
        for  index,node in enumerate(self.tester.doc.menu_tree['strMainManual',0].children):
            self.w.walk(node)
            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
            sleep(5)
            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
    
    def test_007_baking(self):
        self.tester.device.button[0].push()
        self.tester.device.button[17].push()
        for temp in range (30,250,5):
            self.set_temp_PT1000(temp)
            sleep(0.5)
        sleep(5)
        self.tester.device.button[0].push()
    
    def test_008_test_image(self):
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            im = self.grab_image(set_exposure=-4)
            nodeRead = self.tester.doc.dish_parameters('normal')['R005'][3]
            info_EN = self.tester.doc.translation_table['strInfo']['EN']
            InfoText_EN =self.tester.doc.translation_table[f'{nodeRead}']['EN']
            self.compare_text(f'Read node {info_EN}',self.crop_image(im,['auto_menu','head']),self.tester.doc.translation_table['strInfo'][lang],info_EN,lang,language='EN')
            self.compare_text(f'Read info text {InfoText_EN}',self.crop_image(im,['info','text']),
                                self.tester.doc.translation_table[f'{nodeRead}'][lang],InfoText_EN,lang,language='EN')
    
    def test_009_clock_standby(self):
        from datetime import datetime
        time_work = 60*60
        create_report = 0
        counter = 0
        # storing the current time in the variable
        for repeat in range(time_work):
            self.tester.das.main = 0
            sleep(3)
            self.tester.das.main = 1
            sleep(15)
            try:
                im = self.grab_image(set_exposure=-4)
                time_dislay = image_to_text(self.crop_image(im,['display','all']),lang='EN')
                dt1 = datetime.strptime(time_dislay, "%H:%M")
                current_time = datetime.now().strftime('%H:%M')
                dt2 = datetime.strptime(current_time, "%H:%M")
                time_difference = abs(dt2-dt1)
                diff_minutes = int(time_difference.total_seconds() / 60)
                create_report += 1
                if diff_minutes < 200 and create_report == 10:
                    self.true_icon(f'time is correct time different {diff_minutes} min',True)
                    create_report = 0
                elif diff_minutes >= 200:
                    self.true_icon(f'time is incorrect time different {diff_minutes} min',False)
                    self.compare_text(f'Check display time-->{current_time}',self.crop_image(im,['display','all']),current_time,language='EN')
                    create_report = 0

            except ValueError:
                self.compare_text(f'Check display time error-->{repeat}',self.crop_image(im,['display','all']),'Clock not read correct',language='EN')
                counter += 1
                if counter > 10:
                    self.compare_text(f'Check display time error-->{repeat}',self.crop_image(im,['display','all']),'Clock not read correct',language='EN')
                    self.tester.das.main = 0
                    sleep(3)
                    self.tester.das.main = 1
                    sleep(15)
                    counter = 0
                continue
        from datetime import datetime,timedelta
        # storing the current time in the variable
        im = self.grab_image(set_exposure=-5)
        hours = image_to_text(self.crop_image(im,['display','all']),lang='EN')[:2]
        min = image_to_text(self.crop_image(im,['display','all']),lang='EN')[3:]
        #time_h = c.strftime('%H')
        #time_min = c.strftime('%M')
        #self.compare_text(f'Compare  hours',self.crop_image(im,['display','all'])[:2],time_h,language='EN')
        #print(hours,'fdsaf',int(min))
        now = datetime.now()
        date_and_time = now.strftime('%H:%M')
        print(date_and_time)
        # Calculate the time difference
        time_difference = datetime.strptime(date_and_time, '%H:%M').time() -  datetime.strptime(image_to_text(self.crop_image(im,['display','all']),lang='EN'),"%H:%M")
        print(time_difference,'##',datetime.strptime( datetime.now().strftime('%H:%M'),'%H:%M'),'##',image_to_text(self.crop_image(im,['display','all']),lang='EN'))
        # Check if the delay is less than 5 minutes
        if time_difference < timedelta(minutes=5):
            print("OK: Less than 5 minutes have passed.")
        else:
            print("Fail: 5 minutes or more have passed.")
    
    def test_013_check_heaters(self): 
        self.standby_mode()
        system_heaters = digital_box_heaters_H800()
        self.tester.device.button[0].push()
        t01 = 0
        tdelay = 0
        for repeat_all in range(20):
            for repeat in range(40):
                sleep(t01)
                #print(t01)
                self.tester.device.button[17].push()
                sleep(5)   
                self.check_all_heaters('SubBottomTop1', system_heaters,f'time-->{tdelay}') # check preheat heaters
                t0 = time()
                self.tester.device.button[0].push()
                self.tester.device.button[0].push()
                t1 = time()
                t01 = 7-(t1-t0)+(repeat/10)
                tdelay = 7 +(t1-t0)+(repeat/10)
    
    def test_014_auto_recipes(self):
        self.standby_mode()
        lang = 'SCN'
        self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
        self.auto_menu()
        self.count_len = []
        self.first_in = 0
        for index,node in enumerate(self.tester.doc.menu_tree['strMainAuto',1]):
            self.walk_recipes(str(node),node,lang)
            if index == 5:
                break
        self.tester.device.button[0].push()
    
    def test_15_preheat_start_running(self):
        #self.device_off()
        self.standby_mode()
        system_heaters = digital_box_heaters_H800()
        self.tester.das.set_pwm2 = (20,50)
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree  
        [self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainSettings',0] if 'strSettingsHeatingSystems' in node.name]
        self.t.device.button[7].push()
        self.t.device.button[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        self.tester.walker.current = self.tester.doc.menu_tree
        for  index,node in enumerate(self.tester.doc.menu_tree['strMainManual',0].children):
            self.w.walk(node)
            
            ################################# running mode #####################################
            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
            sleep(10)
            self.text_name(f'Check preheat running {node.name}',report_create=10)
            self.check_all_heaters(node.name.replace('str',''), system_heaters) # check preheat heaters
                
        self.tester.device.button[0].push()    
        self.tester.das.set_pwm2 = (0,50)