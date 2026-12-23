import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.G800 import dc,test_base_factory
from bio21Prem.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep,time
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21Prem import DIGITAL_BOX_PATH
from tester.helpers.reader import Engine
import random 
from tester.helpers.reader.engine import TesseractReader
import re
def image_to_text(image_arr,lang ='EN'):
    reader = TesseractReader(preprocessing=True)
    text_proc = reader.get_text(image_arr,lang)
    #plt.imshow(text_proc)
    #plt.imsave('test_rotate111.jpg',image)
    #plt.show()
    return text_proc

def digital_box_heaters_G800():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, 'G800'))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MF_60
class SpecificTestErrorProblems(test_base_factory(SET_MODEL, SET_BRAND)):
    
    def test_000_grab_display(self):
        im = self.grab_image(set_exposure=-6)
        self.compare_text("Test", self.crop_image(im,['pre_running_menu','text_up']), 'test')
    
    def test_001_meat_probe(self):
        self.tester.das.main = 0
        sleep(3)
        self.tester.das.main = 1
        sleep(10)
        self.tester.device.button[0].push()
        self.tester.device.button[1].push()
        self.tester.device.button[4].push()
        self.tester.device.button[5].push()
    
    def test_002_temp_test(self):
        #self.meat_probe_activate()
        self.tester.device.setLanguages(self.tester.doc.languages.index('SL'))
        img = self.grab_image(set_exposure=-7)
        cropImage =  ['manual_menu','system']
        self.compare_text(f"Check settings default menu", self.crop_image(img,cropImage), 'test', language='EN')
        
    def test_003_save_image(self):
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        rand_int = random.randint(1,100)
        im = self.grab_image(set_exposure=-7)
        self.saveImage(im,'display_G800',f'calibration{rand_int}') 
    
    def test_004_check_system(self):
        im = self.grab_image(set_exposure=-7)
        rand_int = random.randint(1,100)
        lang = 'EN'
        string =self.tester.doc.translation_table['strSubPlateWarming']['EN']
        self.compare_text(f'Read extra name node',self.crop_image(im,['extra_menu','head']),self.tester.doc.translation_table['strSubPlateWarming'][lang],string,lang,language=lang)
        self.compare_text(f'Read extra menu name prerunning node ',self.crop_image(im,['extra_menu','text']),self.tester.doc.translation_table['strSubPlateWarming'][lang],string,lang,language=lang)
        self.saveImage(im,'display_G800',f'extra{rand_int}') 
        
    def test_005_read_time(self):
        for _ in range(9):
            self.tester.device.button[0].push()   # start/stop
            sleep(2)
            im = self.grab_image(set_exposure=-6)
            string = self.get_text(self.crop_image(im,['test_craft','body']),'EN')
            doc_str = 'FAST COOL'
            print(string[string.find(' '):])
            space_indices = [i for i, char in enumerate(string) if char == ' ']
            if doc_str.find(' ') != -1:
                stringModifine=string[space_indices[0]+1:space_indices[2]]
            else:
                stringModifine =string[space_indices[0]+1:space_indices[1]]
            self.compare_string(f"craft_test", stringModifine, doc_str)
            self.compare_text(f"craft_image", self.crop_image(im,['test_craft','body']), 'test', language='EN')
 
    def test_006_running_repeating(self):
        self.w = self.tester.walker
        self.tester.walker.current = self.tester.doc.menu_tree
        for  index,node in enumerate(self.tester.doc.menu_tree['strMainManual',0].children):
            self.w.walk(node)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            sleep(5)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
    
    def test_007_baking(self):
        self.tester.device.button[0].push()
        self.tester.device.button[11].push()
        for temp in range (30,250,5):
            self.set_temp_PT1000(temp)
            sleep(0.5)
        sleep(5)
        self.tester.device.button[0].push()
    
    def test_008_test_image(self):
        im = self.grab_image(set_exposure=-7)  
        self.compare_text(f'Read test image',self.crop_image(im,['auto_menu','body']),'Manual',language='EN')
    
    def test_009_test_error_26(self):
        for repeat in range(10):
            self.standby_mode()
            self.set_temp_meat_probe_ntc(30)
            self.set_temp_PT1000(50)
            """
            self.tester.das.digital_out[6] = 1 #
            self.tester.das.digital_out[4] = 0 # 
            sleep(5)
            self.tester.das.digital_out[6] = 0 # door
            sleep(5)
            self.tester.das.digital_out[4] = 1 # 
            sleep(5)
            self.tester.das.digital_out[6] = 1 # door
            """
            self.tester.device.button[0].push()
            for time in range(100):
                timeStart = 1.4+time/1000
                self.tester.device.encoder[0].push()
                self.tester.device.button[11].push()
                sleep(timeStart)
                self.tester.device.button[11].push()
                self.tester.device.encoder[0].push()
                #print('time=',timeStart,self.tester.das.digital_in[6:])
                im = self.grab_image(set_exposure=-7)
                print(image_to_text(self.crop_image(im,['display','error_text']),lang='EN'))
                if image_to_text(self.crop_image(im,['display','error_text']),lang='EN') =='Error':
                    self.compare_text(f'Error_26',self.crop_image(im,['display','error']),'Err 26','error',language='EN')
                    self.saveImage_BBT(self.crop_image(im,['display','error']),f'error_{timeStart}_{repeat}')
                    break
        self.tester.device.button[0].push()
        self.tester.das.digital_out[6] = 0 # door
        sleep(5)
        self.tester.das.digital_out[4] = 0 # 
        sleep(5)
        self.tester.das.digital_out[6] = 1 # door
    
    def test_010_clock_standby(self):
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
                im = self.grab_image(set_exposure=-7)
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
        im = self.grab_image(set_exposure=-7)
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
    
    def test_011_check_heaters(self): 
        self.standby_mode()
        system_heaters = digital_box_heaters_G800()
        self.tester.device.button[0].push()
        t01 = 0
        tdelay = 0
        for repeat_all in range(20):
            for repeat in range(40):
                sleep(t01)
                #print(t01)
                self.tester.device.button[11].push()
                sleep(5)   
                self.check_all_heaters('SubBottomTop1', system_heaters,f'time-->{tdelay}') # check preheat heaters
                t0 = time()
                self.tester.device.button[0].push()
                self.tester.device.button[0].push()
                t1 = time()
                t01 = 7-(t1-t0)+(repeat/10)
                tdelay = 7 +(t1-t0)+(repeat/10)
    
    def test_012_standby(self):
        for _ in range(10):
            self.tester.device.button[0].push()
            self.standby_mode()
            self.auto_menu(device_G800=True)
    
    def test_013_craft_manual(self):
       
        all_strings = ["DEFROST",'PRESERVING','NON FOOD','WARMING','OVEN','AUTO PROGRAMS','STATE COOKING','FAST COOL','CLEANING','SAVE PROGRAMS']
        for doc_str in all_strings:
            im = self.grab_image(set_exposure=-6)
            string = self.get_text(self.crop_image(im,['test_craft','body']),'EN')
            print("############################")
            print('string=',string)
            match = re.search(fr'\b{doc_str}\b', string)
            if match:
                filtered = match.group(0)  # Extract the matched word
                self.compare_string(f"craft_test", filtered, doc_str)
            else:
                self.compare_text(f"craft_image", self.crop_image(im,['test_craft','body']), 'test', language='EN')
            self.tester.device.button[0].push()   # start/stop
            sleep(2)
    
    def test_014_craft_auto_programs(self):
        for repeat in range(1):
            im = self.grab_image(set_exposure=-6)
            string = self.get_text(self.crop_image(im,['test_craft','auto_0']),'EN')
            doc_str = 'SINGLE INGREDIENT'
            match = re.search(f'{doc_str}', string)
            if match:
                filtered = match.group(0)  # Extract the matched word
                self.compare_string(f"craft_test find", filtered, doc_str)
            #else:
                #self.compare_text(f"craft_image", self.crop_image(im,['test_craft','auto_0']), 'test', language='EN')
            self.compare_text(f"craft_image,repeat={repeat}", self.crop_image(im,['test_craft','auto_0']), 'SINGLE INGREDIENT', language='EN')
            self.compare_text(f"craft_image,repeat={repeat}", self.crop_image(im,['test_craft','auto_1']), 'BAKERY', language='EN')
            self.compare_text(f"craft_image,repeat={repeat}", self.crop_image(im,['test_craft','auto_2']), 'DISHES', language='EN')
            self.compare_text(f"craft_image,repeat={repeat}", self.crop_image(im,['test_craft','auto_3']), 'READY MEALS AND SNACKS', language='EN')
            self.compare_text(f"craft_image,repeat={repeat}", self.crop_image(im,['test_craft','display_all']), 'READY MEALS AND SNACKS', language='EN')

    def test_015_test_door_open_beginning_running_error_26(self):
        # zagon regulacije z odpritimi in zaprtimi vrati
        ##preveri delovanje grelcev po 5s
        # izklop pečice z T0 rand time(0.5-2s)
        # preveri če se pojavi Error 26?
        for repeat in range(1):
            self.standby_mode()
            self.set_temp_meat_probe_ntc(30)
            self.set_temp_PT1000(50)
            system_heaters = digital_box_heaters_G800()
            #self.tester.device.button[0].push()
            for repeat in range(150): #150
                if repeat % 2 == 0:
                    self.tester.das.digital_out[6] = 0 #
                else:
                    self.tester.das.digital_out[6] = 1 #
                
                timeStart = 0.5+repeat/100
                sleep(timeStart)
                self.check_heaters_OFF(system_heaters, 'MainRelayOff', f'CHECK HEATERS OFF_{repeat}_{timeStart}')
                self.tester.device.button[0].push()
                self.tester.device.button[11].push()
                sleep(5)
                self.tester.das.digital_out[6] = 1 #
                sleep(5)
                self.check_heaters_ON(system_heaters, 'MainRelayOn', f'CHECK HEATERS ON_{repeat}_{timeStart}')
                self.tester.device.button[0].push()
                im = self.grab_image(set_exposure=-7)
                #print(image_to_text(self.crop_image(im,['display','error_text']),lang='EN'))
                if image_to_text(self.crop_image(im,['display','error_text']),lang='EN') =='Error':
                    self.compare_text(f'Error_26',self.crop_image(im,['display','error']),'Err 26','error',language='EN')
                    self.saveImage_BBT(self.crop_image(im,['display','error']),f'error_{timeStart}_{repeat}')
                    break
        self.tester.device.button[0].push()
        self.tester.das.digital_out[6] = 0 # door
        sleep(5)
        self.tester.das.digital_out[4] = 0 # 
        sleep(5)
        self.tester.das.digital_out[6] = 1 # door
    
    def test_016_test_running_middle_error_26(self):
        # zaženi regulacijo(pečenje) zaprta vrata počakaj, da se releji vklopijo nato odpri vrata
        # Zapreš vrata in po rand time(0.5-2s) odpreš vrata
        # počakaš 1m na error_26
        
        for repeat in range(1):
            self.standby_mode()
            self.set_temp_meat_probe_ntc(30)
            self.set_temp_PT1000(50)
            system_heaters = digital_box_heaters_G800()
            for repeat in range(150): #150
                timeStart = 1.4+repeat/100
                self.tester.device.button[0].push()
                changeSystem = random.randint(1, 10)
                self.rotate_right(changeSystem)
                self.tester.device.button[11].push()
                sleep(10)
                self.tester.das.digital_out[6] = 0 # door
                sleep(timeStart)
                self.tester.das.digital_out[6] = 1 # door
                sleep(30)
                self.check_heaters_ON(system_heaters, 'MainRelayOn', f'CHECK HEATERS ON_{repeat}_{timeStart}')
                sleep(30)
                self.tester.device.button[0].push()
                sleep(3)
                self.check_heaters_OFF(system_heaters, 'MainRelayOff', f'CHECK HEATERS OFF_{repeat}_{timeStart}')
                #print('time=',timeStart,self.tester.das.digital_in[6:])
                im = self.grab_image(set_exposure=-7)
                #print(image_to_text(self.crop_image(im,['display','error_text']),lang='EN'))
                if image_to_text(self.crop_image(im,['display','error_text']),lang='EN') =='Error':
                    self.compare_text(f'Error_26',self.crop_image(im,['display','error']),'Err 26','error',language='EN')
                    self.saveImage_BBT(self.crop_image(im,['display','error']),f'error_{timeStart}s_{repeat}')
                    break
        self.tester.device.button[0].push()
        self.tester.das.digital_out[6] = 0 # door
        sleep(5)
        self.tester.das.digital_out[4] = 0 # 
        sleep(5)
        self.tester.das.digital_out[6] = 1 # door
    
    
    def test_017_door_open_running(self):
        # zaženeš pečenje temp > 230C
        # rand time odpiranja vrat(0.5-5s) in stevilo odpiranj vrat(1-5 krat)
        # po 15s preverim grelca SW_L in SW_N
        import random
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        self.standby_mode()
        system_heaters = digital_box_heaters_G800()
        self.tester.device.button[0].push()
        sleep(1)
        self.tester.device.button[11].push()
        self.set_temp_PT1000(230)
        for repeat in range(300):
            randRep = random.randint(1, 5)
            for _ in range(randRep):
                self.tester.das.digital_out[6] = 0 # door
                randSleep = random.randint(5, 80)
                sleep(randSleep/10)
                #self.check_heaters_OFF(system_heaters, 'MainRelayOff', f'CHECK HEATERS OFF_{repeat}')
                self.tester.das.digital_out[6] = 1 # door
            sleep(15)
            self.check_heaters_ON(system_heaters, 'MainRelayOn', f'CHECK HEATERS ON_{repeat}_{randRep}_{randSleep/10}')
        self.tester.device.button[0].push()  
    
