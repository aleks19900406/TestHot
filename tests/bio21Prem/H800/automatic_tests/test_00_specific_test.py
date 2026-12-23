import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.H800 import dc,test_base_factory
#from bio21.IconLedPlus_ph1 import dc,test_base_factory
from bio21Prem.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep,time
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21Prem import DIGITAL_BOX_PATH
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
model = SET_MODEL.name


W100 = 2000

def startProduction(self):
    self.tester.das.main = 0
    sleep(3)
    self.tester.das.main = 1
    sleep(10)
    self.tester.device.button[0].push()
    self.tester.device.button[1].push()
    self.tester.device.button[4].push()
    self.tester.device.button[5].push()
    self.tester.device.button[16].push()

    # self.pyro_lock()

    for i in range(1, 22):
        self.tester.device.button[i].push()  

    sleep(3)
    read_relay = self.tester.das.digital_in
    self.true_icon(f"check relay: {read_relay[31]}", read_relay[31], 'Cool fan ON')




class ExampleTest(test_base_factory(SET_MODEL, SET_BRAND)):
    
    def test_000_device_commad(self):
        #push button 0
        self.tester.device.button[0].push()

    def test_001_digital_box_command(self):
        print('digital input',self.tester.das.digital_in[:])

        read_relay = self.tester.das.digital_in[6:10]
        self.compare_list_icon('test relay',read_relay,[False,False,False,True],'STANDBY')
        # digital out
        self.tester.das.digital_out[6] = 1 # door
        self.tester.das.digital_out[6] = 0
        # set oven temperature
        self.set_temp_PT1000(200)
        #  set frequency 
        self.tester.das.set_pwm2 = (200,50) 

    def test_002_display_grab(self):
        self.set_temp_PT1000(30)
        sleep(1)
        im = self.grab_image(set_exposure=-7)
        clock = self.get_text(self.crop_image(im,['display','all']),'EN')
        self.compare_text("clock standby", self.crop_image(im,['display','all']), '12:46')
        print('clock',clock)
    
    def test_003_save_image(self):
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        im = self.grab_image(set_exposure=-7)
        self.saveImage(im,'demo')
    
    def test_004_check_system(self):
        system_heaters = self.digital_box_heaters_H800()
        self.check_all_heaters('SubLargeGrillBottomHeatHotAir1', system_heaters) # check preheat heaters
    
    def test_005_read_time(self):
        for index in range (30,250,5):
            im = self.grab_image(set_exposure=-7)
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

    def test_007_test001(self):
        #push button 0 -> on/off
        self.tester.device.button[0].push()
        #push button 1 -> menu
        self.tester.device.button[1].push() 
        #push button 3 -> step forward
        self.tester.device.button[3].push()
        #push button 16 -> OK
        self.tester.device.button[16].push()
        self.tester.device.button[16].push()
        self.tester.device.button[17].push()
        sleep(3)
        self.tester.device.button[17].push()
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            sleep(0.5)
        self.tester.device.setLanguages(self.tester.doc.languages.index(0))
        # grab icon led light
        # 0 led off
        # 7 led on
        # 3 led blinking
        self.compare_icon('test led light',self.tester.device.icon[4].grab(),7)
        #self.tester.device.button[0].push()
        
    def test_008_display_grab(self):
        self.set_temp_PT1000(30)
        sleep(1)

        #push button 0 -> on/off
        self.tester.device.button[0].push()
        #push button 1 -> menu
        self.tester.device.button[1].push() 
        #push button 3 -> step forward
        self.tester.device.button[3].push()
        #push button 16 -> OK
        self.tester.device.button[16].push()
        self.tester.device.button[16].push()
        self.tester.device.button[17].push()
        self.tester.device.button[17].push()

        im = self.grab_image(set_exposure=-7)
        finish = self.get_text(self.crop_image(im,['finish_menu','text']),'EN')
        self.compare_text("finish test", self.crop_image(im,['finish_menu','text']), 'Finh?')
        print('finish img',finish)        

    def test_009_finish_menu(self):
        #path to finish menu
        self.tester.device.button[0].push()
        self.tester.device.button[17].push()
        self.tester.device.button[17].push()
        sleep(1)

        # Finish menu - BAKING FINISHED
        nodeName = "strBakingFinished"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,['finish_menu','head']), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)

        # Finish menu - FINISH? 
        nodeName = "strFinish1"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,['finish_menu','text']), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)

        # Finish menu - CONTINUE BAKING?
        self.tester.device.button[3].push() 
        nodeName = "strAddTime"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,['finish_menu','text']), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)

        # Finish menu - ADD TO FAVORITE?
        self.tester.device.button[3].push() 
        nodeName = "strAddFavorite"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,['finish_menu','text']), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)

        #reset
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        self.tester.device.button[0].push() 
 
    def test_010_demo_mode(self):
        self.set_up_demo_mode()
        self.text_name('Demo mode ON ',report_create=30)

        nodeName = "infoDemo"
        cropMode = ['info_screen','center']
        self.text_name('Language demo mode',report_create=30)
        for index, lang in enumerate(self.tester.doc.languages):
            #if index == 3: break
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[0].push()
            self.tester.device.button[17].push() 
            img = self.grab_image(set_exposure=-7)
            #self.saveImage(img,'demo') že maš
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,cropMode), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.tester.device.button[0].push()
            sleep(1)

        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        self.set_up_demo_mode()

        system_heaters = self.digital_box_heaters_H800()

        #-------strMainManual---------
        self.text_name('Manual menu prerunning',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainManual',0].children
        for _ in range(2):
            r = randint(0, len(nodeAll)-2) # does not include Auto mode
            node = nodeAll[r]
            self.tester.walker.current = self.tester.doc.menu_tree
            self.tester.walker.walk(node)
            self.tester.device.button[17].push()
            sleep(3)
            self.check_all_heaters('demoMode', system_heaters, node.name) # check preheat heaters
            self.tester.device.button[0].push()
            sleep(1)
        #-------strMainAuto---------
        self.text_name('Auto menu prerunning',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainAuto',1]
        for _ in range(2):
            r = randint(0, 10)
            node = nodeAll[r][0][0].data.tts["text"]['EN']
            self.walk_auto_menu(self, r,0,0)
            self.tester.device.button[16].push()
            self.tester.device.button[17].push()
            sleep(3)
            self.check_all_heaters('demoMode', system_heaters, node) # check preheat heaters
            self.tester.device.button[0].push()
            sleep(1)
        #-------strMainExtra---------
        self.text_name('Extra menu prerunning',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainExtra',0].children
        for _ in range(2):
            r = randint(0, len(nodeAll)-2) #does not include Sabbath mode
            node = nodeAll[r]
            self.tester.walker.current = self.tester.doc.menu_tree
            self.tester.walker.walk(node)
            self.tester.device.button[17].push()
            sleep(3)
            self.check_all_heaters('demoMode', system_heaters, node.name) # check preheat heaters
            self.tester.device.button[0].push()
            sleep(1)
        #-------strMainCleaning---------
        self.text_name('Cleaning menu prerunning',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainCleaning',0].children
        node = nodeAll[0]
        self.tester.walker.current = self.tester.doc.menu_tree
        self.tester.walker.walk(node)
        self.tester.device.button[17].push()
        sleep(3)
        self.check_all_heaters('demoMode', system_heaters, node.name) # check preheat heaters
        self.tester.device.button[0].push()
        sleep(1)
        #-------demoOFF---------
        self.set_up_demo_mode(self)
        self.text_name('Demo mode OFF ',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainManual',0].children
        node = nodeAll[0] #SubBottomTop1
        self.tester.walker.current = self.tester.doc.menu_tree
        self.tester.walker.walk(node)
        self.tester.device.button[17].push()
        sleep(3)
        self.check_all_heaters('SubBottomTop1', system_heaters, node.name) # check preheat heaters
        self.tester.device.button[0].push()
        sleep(1)
            
    def test_011_OCR_testing(self):
        #set_up_demo_mode(self)
        self.text_name('Demo mode ON ',report_create=30)
        
        nodeName = "infoDemo"
        cropMode = ['info_screen','center']
        self.text_name('Language demo mode',report_create=30)
        for index, lang in enumerate(self.tester.doc.languages):
            #if index == 3: break
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[0].push()
            self.tester.device.button[17].push() 
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            translation = self.tester.doc.translation_table[nodeName][lang]
            self.saveImage(self.crop_image(img,cropMode),'OCR_temp_image')
            self.compare_string(f"Read finish menu running {nodeName}", self.detect_text("image_recipes\OCR_temp_image.jpg"), translation, nodeName_EN)
            self.tester.device.button[0].push()
            sleep(1)
        #set_up_demo_mode(self)


        #path to finish menu
        self.tester.device.button[0].push()
        self.tester.device.button[17].push()
        self.tester.device.button[17].push()
        sleep(1)

        # Finish menu - BAKING FINISHED
        nodeName = "strBakingFinished"
        cropMode = ['finish_menu','head']
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.saveImage(self.crop_image(img,cropMode),'OCR_temp_image')
            self.compare_string(f"Read finish menu running {nodeName}", self.detect_text("image_recipes\OCR_temp_image.jpg"), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN)
            

        # Finish menu - FINISH? 
        nodeName = "strFinish1"
        cropMode = ['finish_menu','text']
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.saveImage(self.crop_image(img,cropMode),'OCR_temp_image')
            self.compare_string(f"Read finish menu running {nodeName}", self.detect_text("image_recipes\OCR_temp_image.jpg"), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN)

        # Finish menu - CONTINUE BAKING?
        self.tester.device.button[3].push() 
        nodeName = "strAddTime"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.saveImage(self.crop_image(img,cropMode),'OCR_temp_image')
            self.compare_string(f"Read finish menu running {nodeName}", self.detect_text("image_recipes\OCR_temp_image.jpg"), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN)

        # Finish menu - ADD TO FAVORITE?
        self.tester.device.button[3].push() 
        nodeName = "strAddFavorite"
        self.text_name(f'Extra menu prerunning {nodeName}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))    
            img = self.grab_image(set_exposure=-7)
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #text = self.get_text(self.crop_image(img,['finish_menu','head']), lang=lang)
            #print("text:", text)
            self.saveImage(self.crop_image(img,cropMode),'OCR_temp_image')
            self.compare_string(f"Read finish menu running {nodeName}", self.detect_text("image_recipes\OCR_temp_image.jpg"), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN)

        #reset
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        self.tester.device.button[0].push()    

    def test_012_old_OCR(self):
        #set_up_demo_mode(self)
        self.text_name('Demo mode ON ',report_create=30)
        
        nodeName = "infoDemo"
        cropMode = ['info_screen','center']
        self.text_name('Language demo mode',report_create=30)
        for index, lang in enumerate(self.tester.doc.languages):
            #if index == 3: break
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[0].push()
            self.tester.device.button[17].push() 
            img = self.grab_image(set_exposure=-7)
            self.saveImage(self.crop_image(img,cropMode),'OCR_temp_image')
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            translation = self.tester.doc.translation_table[nodeName][lang]
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,cropMode), translation, nodeName_EN, lang, language=lang)
            self.tester.device.button[0].push()
            sleep(1)

    def test_013_demo_ON_OFF(self):
        # self.tester.device.button[0].push()
        # self.tester.device.button[16].push()
        # self.tester.device.button[0].push()
        # self.tester.das.set_pwm2 = (0,50)
        # for _ in range(10):
        #     self.tester.das.digital_out[5] = 0 # tank read
        #     sleep(2)
        #     self.tester.das.digital_out[5] = 1 # tank 
        #     sleep(2)

        # self.tester.das.digital_out[6] = 0 # door
        # self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        # self.set_up_demo_mode()
        
        # self.find_menu("strMainMyMode")
        # self.tester.walker.walk("strMainMyMode")
        system_heaters = self.digital_box_heaters_H800()
        self.compare_heaters(system_heaters, 'SubBottomTop1', "test")
        # self.write_favorite_name("Hisense Gorenje")
        # self.tester.device.button[4].push()
        
    def test_014_info_screen(self):
        #--------The door is open----------------------------------
        self.tester.device.button[0].push()
        self.tester.das.digital_out[6] = 0 # 
        self.tester.device.button[17].push()

        nodeName = "infoDoorOpen"
        cropMode = ['info_screen','center_full_cloude']
        message  = "Read The door is open. message "
        self.text_name(f'Door is open laguage check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode)  # ['ES', 'LT'] ne dela
        self.tester.das.digital_out[6] = 1 # door
        self.tester.device.button[17].push()
        sleep(2)
        self.tester.device.button[0].push()

        #--------Insert the dish-------------------------------
        self.tester.device.button[0].push()
        self.tester.device.button[20].push()
        self.tester.device.button[17].push()
        for temp in range(40,260,10):
            self.set_temp_PT1000(temp)
            sleep(0.5) 
        sleep(30)

        nodeName = "infoInsert"
        cropMode = ['info_screen','center_full_cloude']
        message  = "Read Insert the dish. message "
        self.text_name(f'Inesrt the dish laguage check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 
        self.tester.device.button[0].push()
        self.set_temp_PT1000(40)

        #--------Water reservoir is empty. Refill to resume. / Insert the water tank reservoir.---
        if model in ['CSTEAM_60', 'CSTEAM_45']:
            self.standby_mode()
            self.tester.das.digital_out[5] = 1 # tank read
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
            self.tester.das.set_pwm2 = (200,50)
            self.tester.device.button[0].push()
            self.tester.device.button[1].push()
            self.tester.device.button[7].push()
            self.tester.device.button[16].push()
            self.tester.device.button[17].push()
            self.tester.device.button[16].push()
            sleep(2)
            self.tester.das.digital_out[5] = 0 # tank read
            sleep(5)

            nodeName = "infoSteamTank"
            cropMode = ['info_screen','insert_water']
            message  = "tank message "
            self.text_name(f'Insert the water tank reservoir. laguage check {nodeName}',report_create=30)
            for i, lang in enumerate(self.tester.doc.languages):
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
                img = self.grab_image(set_exposure=-7)
                translation = self.delete_space_infornt_next_line(self.tester.doc.translation_table[nodeName][lang])
                self.compare_text(f"Read {message} {nodeName}", self.crop_image(img,cropMode), 
                                translation, nodeName_EN, lang, language=lang)
                

            self.tester.das.digital_out[5] = 1 # tank read
            self.tester.das.set_pwm2 = (0,50)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
            sleep(40)

            # nodeName = "infoSteamWater1"
            # cropMode = ['info_screen','water_refil']
            # message  = "Read Water reservoir message "
            # self.text_name(f'Water reservoir is empty. Refill to resume. laguage check {nodeName}',report_create=30)
            # for i, lang in enumerate(self.tester.doc.languages):
            #     self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            #     nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            #     img = self.grab_image(set_exposure=-7)
            #     translation = self.delete_space_infornt_next_line(self.tester.doc.translation_table[nodeName][lang])
            #     self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
            #                     translation, nodeName_EN, lang, language=lang)
            # self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

            self.tester.device.button[0].push()
            
        #--------Display is locked. To unlock press +.---------
        self.tester.device.button[0].push()
        self.tester.device.button[4].push()
        self.tester.device.button[2].push()
        self.tester.device.button[16].push()
        self.tester.device.button[0].push()

        #screen is locked
        nodeName = "infoPlusLock"
        cropMode = ['display','all']
        message  = "screen lock message "
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        self.text_name(f'Display is locked. To unlock press +. laguage check {nodeName}',report_create=30)
        for i, lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            self.tester.device.button[0].push()
            self.tester.device.button[17].push()
            img = self.grab_image(set_exposure=-7)
            translation = self.delete_space_infornt_next_line(self.tester.doc.translation_table[nodeName][lang])
            self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
                            translation, nodeName_EN, lang, language=lang)
            self.tester.device.button[0].push()

        self.tester.device.button[0].push()
        self.tester.device.button[4].push()

        nodeName = "strDisplayLock"
        nodeName2 = "strUnlock"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Door is open laguage check {nodeName} + {nodeName2}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Display lock message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Unlock message {nodeName2}", self.crop_image(img,['display','text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))


        self.tester.device.button[4].push()
        self.tester.device.button[16].push()
        self.tester.device.button[0].push()


            # -The door is open.
            # -Insert the dish.
            #     ker kor model, maual menu, t20, strat (t17), temp=250 (po korakih dviguješ 10 na 0.5 s), 
            #     počakaš da res pride na prav temp cca. 30 s, vrtiš jezike, spustiš temp na 40
            #     self.set_temp_PT1000(50)
            # -Insert the water tank reservoir.
            #     CSTEM -> rezervar notr, vrtiš jezike, pol ga dam  (tu odpiraš tank, PWM=200)
            #     self.tester.das.digital_out[5] = 1 # tank read
            # -Water reservoir is empty. Refill to resume.
            #     CSTEM -> program steam, t17, t16, čakaš nfio da gre mimo, vrne oblaček, vrtiš jezike (tu spremijaš PWM frekvence)ž
            #     čakaš 30 s
            # -Display is locked. To unlock press +.
        
    def test_015_plus_menu(self):
        
        # -check translation
        # -information
        # -add to favorites
        # -lock
        # -add step
       
        self.tester.device.button[0].push()
        self.tester.device.button[4].push()

        # ------------------------- Information
        nodeName = "strInfo"
        nodeName2 = "infoBottomTop"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Plus menu - Information laguage check: {nodeName} + {nodeName2}',report_create=30)
        for i, lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Information head message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Information text message {nodeName2}", self.crop_image(img,['display','long_text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        
        # ------------------------- Favorits
        
        nodeName = "strAddToFavorite"
        nodeName2 = "infoPlusFavourite"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Plus menu - favorites laguage check: {nodeName} + {nodeName2}',report_create=30)
        for i, lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            self.tester.device.button[3].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Favorites head message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Favorites text message {nodeName2}", self.crop_image(img,['display','long_text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        #---------------------------------------Display lock

        nodeName = "strDisplayLock"
        nodeName2 = "strLock"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Door is open laguage check {nodeName} + {nodeName2}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            self.tester.device.button[3].push()
            self.tester.device.button[3].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Display lock message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Lock message {nodeName2}", self.crop_image(img,['display','text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        # ------------------------------------------Add step

        self.tester.device.button[8].push()
        self.tester.device.button[12].push()
        self.tester.device.button[16].push()

        nodeName = "strStepBake"
        nodeName2 = "strstepBakeAdd"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Door is open laguage check {nodeName} + {nodeName2}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Display lock message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Lock message {nodeName2}", self.crop_image(img,['display','text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        self.tester.device.button[0].push()

    def test_016_step_bake(self):
        # -check translation
        # - step 1
        # - step 2
        # - step 3
        # - deleted step
        # - add step

        self.tester.device.button[0].push()
        self.tester.device.button[8].push()
        self.tester.device.button[12].push()
        self.tester.device.button[16].push()
        self.tester.device.button[4].push()
        self.tester.device.button[16].push()
        self.tester.device.button[16].push()
        self.tester.device.button[2].push()

        #---------------- Step 1 ------------

        nodeName = "strStepBake1"
        cropMode = ['display','head']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 

        self.tester.device.button[3].push()

        nodeName = "strStepBake2"
        cropMode = ['display','head']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 

        self.tester.device.button[3].push()

        nodeName = "strStepBake3"
        cropMode = ['display','head']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 

        nodeName = "strstepBakeAdd"
        cropMode = ['display','text']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 

        self.tester.device.button[2].push()
        self.tester.device.button[19].push()

        nodeName = "strStepDelete"
        cropMode = ['display','text']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 

        self.tester.device.button[0].push()

    def test_017_favorites(self):
        # -save to favorites some programs
        # - go to favorites menu and run program check if system,temp and time is set correct

        self.tester.device.button[0].push()
        system_heaters = self.digital_box_heaters_H800()

        numOfTest = 3
        for i in range(numOfTest):
            self.tester.device.button[8].push()
            self.tester.device.button[12].push(2)
            self.tester.device.button[15].push(2)
            self.tester.device.button[16].push()
            self.tester.device.button[12].push(4)
            self.tester.device.button[4].push()
            self.tester.device.button[2].push(2)
            self.tester.device.button[16].push()
            self.tester.device.button[15].push(i)
            self.tester.device.button[16].push(15)
            self.tester.device.button[4].push()
            self.tester.device.button[3].push()
        self.tester.device.button[0].push()

        node = ["strSubHotAirBottom1", "strSubHotAir1", "strSubBottomTop1"]
        temp     = [    "220",              "200",              "220"         ]
        time     = [    "6:06",             "4:04",             "2:02"        ]

        for i in range(numOfTest):
            self.text_name(f'Favorite system: {node[i]}',report_create=30)
            self.find_menu("strMainMyMode")
            self.tester.device.button[7].push(i)
            self.tester.device.button[16].push()
            img = self.grab_image(set_exposure=-7)
            nodeName=self.tester.doc.translation_table[node[i]]['EN']
            self.compare_text(f"Read system {node[i]}", self.crop_image(img,["manual_menu", "system2"]), nodeName)
            self.compare_text(f"Read temp{node[i]}", self.crop_image(img,["manual_menu", "temp"]), temp[i])
            self.compare_text(f"Read time{node[i]}", self.crop_image(img,["manual_menu", "time"]), time[i])

            self.tester.device.button[17].push()
            sleep(3)
            self.check_all_heaters(node[i].replace("str", ""), system_heaters, nodeName) # check preheat heaters
            self.tester.device.button[0].push()

        self.find_menu("strMainMyMode")
        for _ in range(numOfTest):
            self.tester.device.button[19].push()
            self.tester.device.button[16].push()
        
        self.tester.device.button[0].push()

    def test_018_translation_favorites(self):
        # - save max most frequently used programs.
        # - check info delete one program(translation)
        
        self.tester.device.button[0].push()

        counter = 0
        for i in range(12):
            self.tester.device.button[4].push()
            self.tester.device.button[3].push()
            self.tester.device.button[16].push()
            for _ in range(counter):    # skip
                self.tester.device.button[15].push()
            for i in range(15):
                self.tester.device.button[16].push()
                self.tester.device.button[15].push()
                counter+=1
                if counter == 67: #number of all chars
                    counter=0
            self.tester.device.button[4].push() 

        self.tester.device.button[4].push()
        self.tester.device.button[3].push()

        nodeName = "infoAddFavoriteFull"
        cropMode = ['display','long_text']
        message  = "message "
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']

        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[16].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
                            self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.tester.device.button[16].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))      
        self.tester.device.button[10].push()
        
        #-----------------Delete

        self.tester.walker.walk("strMainMyMode")
        self.tester.device.button[16].push()
        self.tester.device.button[19].push()
        nodeName = "infoAddFavoriteDelete"
        cropMode = ['display','text']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 
        self.tester.device.button[16].push()

        for _ in range(11): #fist one is deleted before
            self.tester.device.button[19].push()
            self.tester.device.button[16].push() 
        
        self.tester.device.button[0].push()

    def test_019_child_lock(self):
        def check_display(button):
            self.tester.device.button[button].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"button: {button}; message ", self.crop_image(img, cropMode), nodeName)
            sleep(3)
        # - translation display is unlock
        # - lock in different state and check if button is deactivated(only T0 and T4 is activated when display is locked)
        # - try all buttons in different modes (running, ...)

        self.tester.device.button[0].push()
        system_heaters = self.digital_box_heaters_H800()
        nodeName = self.tester.doc.translation_table["infoPlusLock" ]['EN']
        cropMode = ['display','display_locked']

        #-------------running----------

        self.text_name('Manual menu - display lock check ',report_create=30)
        self.tester.device.button[17].push()
        self.lock_display()        

        check_display(17)
        check_display(8)
        check_display(1)

        self.check_all_heaters("SubBottomTop1", system_heaters, "SubBottomTop1") # check preheat heaters
        self.tester.device.button[0].push()
        sleep(5)
        read_relay = self.tester.das.digital_in
        correct_relay = [False] * 32
        self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

        self.tester.device.button[0].push()
        self.tester.device.button[8].push()
        self.tester.device.button[4].push()

        #-------------auto menu----------

        self.text_name('Auto menu - display lock check ',report_create=30)
        self.tester.device.button[0].push()
        self.find_menu("strMainAuto")
        self.tester.device.button[16].push()
        self.lock_display()

        check_display(16)
        check_display(8)
        check_display(1)

        self.lock_display(False)

        #-------------extra menu----------
        
        self.text_name('Extra menu - display lock check ',report_create=30)
        self.tester.device.button[0].push()
        self.find_menu("strMainExtra")
        self.lock_display()

        check_display(17)
        check_display(3)
        check_display(1)

        self.lock_display(False)

        #-------------cleaning----------

        self.text_name('Cleaning menu - display lock check ',report_create=30)
        self.tester.device.button[0].push()
        self.find_menu("strMainCleaning")
        self.lock_display()

        check_display(17)
        check_display(8)
        check_display(1)

        self.lock_display(False)

        self.tester.device.button[0].push()

    def test_020_MW_check_frequency(self):
        def mw_ON(watt, start_freq):
            start_freq = W100 * start_freq / 100

            self.tester.device.button[0].push()
            self.tester.device.button[1].push()
            self.tester.device.button[7].push()
            self.tester.device.button[16].push()

            press = 0
            if watt == 1000:
                self.tester.device.button[12].push()
                press = 6 * 5
            elif watt == 750:
                press = 6 * 12 
            elif watt == 600:
                self.tester.device.button[11].push()
                press = 6 * 2
            elif watt == 360:
                self.tester.device.button[11].push(2)
                press = 6 * 2
            elif watt == 180:
                self.tester.device.button[11].push(3)
                press = 6 * 2
            elif watt == 90:
                self.tester.device.button[11].push(4)    
                press = 6 * 2
            else:
                self.text_name('Wrong input of freq in mw_ON()',report_create=30)

            self.tester.device.button[15].push(press)
            self.tester.device.button[17].push()

            t0 = time()
            sleep(1)
            while time()-t0 < 10:
                self.tester.das.read_pwm[0]['f']
                if self.tester.das.read_pwm[0]['f'] > start_freq:
                    break
            print("Time to start cycle: ", time() - t0)

        def check_freq(mesure_time, documentation_freq, t1):
            documentation_freq = W100 * documentation_freq / 100
            sleep_time = mesure_time / 2
            freq = self.tester.das.read_pwm[0]['f']
            self.true_icon(f"{time()-t1:.2f} Req: {documentation_freq:.0f} real:", abs(freq - documentation_freq) < 50, freq)
            sleep(sleep_time)
            freq = self.tester.das.read_pwm[0]['f']
            self.true_icon(f"{time()-t1:.2f} Req: {documentation_freq:.0f} real:", abs(freq - documentation_freq) < 50, freq)
            self.check_all_heaters('SubMicrowave1', system_heaters, 'heaters ON') # check preheat heaters
            t0 = time()
            while time()-t0 < sleep_time:
                self.tester.das.read_pwm[0]['f']
                fr = self.tester.das.read_pwm[0]['f']
                if abs(fr - documentation_freq) > 50:
                    print(fr, abs(fr - documentation_freq), f"    {time()-t1:.2f}")
                    break
            
        # -check frequency for different power set
        system_heaters = self.digital_box_heaters_H800()
        correct_relay = [False] * 32
        correct_relay[22] = True


        if model in ['CMW_45', 'CMWPY_45', 'CMW_60', 'CMWPY_60']:

            mw_ON(1000, 100)
            self.text_name('1000 W; 1 min, 2 min, 1 min, ... ',report_create=30)
            sleep_time = 25
            t1 = time()
            for documentation_freq in [100, 90, 80, 60]:
                documentation_freq = W100 * documentation_freq / 100
                correct_mesure = 0
                for _ in range(5):
                    freq = self.tester.das.read_pwm[0]['f']
                    if abs(freq - documentation_freq) < 50:
                        correct_mesure+=1
                    sleep(1)
                self.true_icon(f"{time()-t1:.2f} Req: {documentation_freq} real:", correct_mesure > 3, freq)
                sleep(sleep_time)

                correct_mesure = 0
                for _ in range(5):
                    freq = self.tester.das.read_pwm[0]['f']
                    if abs(freq - documentation_freq) < 50:
                        correct_mesure+=1
                    sleep(1)
                self.true_icon(f"{time()-t1:.2f} Req: {documentation_freq} real:", correct_mesure > 3, freq)

                self.check_all_heaters('SubMicrowave1', system_heaters, 'heaters ON') # check preheat heaters   
                t0 = time()
                while time()-t0 < 120:
                    self.tester.das.read_pwm[0]['f']
                    if abs(self.tester.das.read_pwm[0]['f'] - documentation_freq) > 50:
                        break
            self.tester.device.button[0].push()
            sleep(5)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(750, 75)
            self.text_name('750 W; 5 min, 5 min, ...',report_create=30)
            t1 = time()
            check_freq(5*60, 75, t1)
            check_freq(5*60, 65, t1)
            check_freq(30, 60, t1)
            self.tester.device.button[0].push()
            sleep(5)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(600, 60)
            self.text_name('600 W; const',report_create=30)
            t1 = time()
            check_freq(60, 60, t1)
            self.tester.device.button[0].push()
            sleep(5)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(360, 60)
            self.text_name("360 W; 41/19",report_create=30)
            t1 = time()
            check_freq(41, 60, t1)
            check_freq(19, 0, t1)
            self.tester.device.button[0].push()
            sleep(5)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(180, 60)
            self.text_name("180 W; 23/37",report_create=30)
            t1 = time()
            check_freq(23, 60, t1)
            check_freq(37, 0, t1)
            self.tester.device.button[0].push()
            sleep(5)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(90, 60)
            self.text_name("90 W; 14/46",report_create=30)
            t1 = time()
            check_freq(14, 60, t1)
            check_freq(46, 0, t1)
            self.tester.device.button[0].push()
            sleep(5)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

        else: 
            self.text_name('NOT A MW MODULE',report_create=30)

    def test_021_production_mode(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        #-----start

        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_H800()

        #-----Step 5
        self.tester.device.button[17].push()
        timer2 = time()
        sleep(2)

        #-----Step 6
        self.check_all_heaters('SubBottomTop1', system_heaters, 'heaters ON') # check preheat heaters
        tLogger=wait(3)

        #-----Step 7
        sleep(2)
        self.check_all_heaters('subHotAirGrill1', system_heaters, 'heaters ON') # check preheat heaters
        tLogger=wait(3)

        #-----Step 8
        tLogger=wait(1)

        #-----Step 9
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        read_relay = self.tester.das.digital_in
        self.true_icon(f"check relay: {read_relay[31]}", not read_relay[31], 'Oven fan OFF')
        tLogger=wait(3)
       
        #-----Step 10
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(3)
        read_relay = self.tester.das.digital_in
        self.true_icon(f"check relay: {read_relay[30]}", not read_relay[30], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[14]}", not read_relay[14], 'oven light OFF')
        tLogger=wait(2)

        #-----Step 11
        read_relay = self.tester.das.digital_in
        self.true_icon(f"check relay: {read_relay[30]}", not read_relay[30], 'oven light OFF')
        self.true_icon(f"check relay: {read_relay[14]}", not read_relay[14], 'cooling fan OFF')

    def test_010_test_door_open_beginning_running_error_26(self):
        # zagon regulacije z odpritimi in zaprtimi vrati
        ##preveri delovanje grelcev po 5s
        # izklop pečice z T0 rand time(0.5-2s)
        # preveri če se pojavi Error 26?
        for repeat in range(1):
            self.set_temp_meat_probe_ntc(30)
            self.set_temp_PT1000(50)
            system_heaters = digital_box_heaters_H800()
            #self.tester.device.button[0].push()
            for repeat in range(80): #150
                #self.standby_mode()
                if repeat % 2 == 0:
                    doorState = 'start_door_open'
                    self.tester.das.digital_out[6] = 0 #
                else:
                    doorState = 'start_door_close'
                    self.tester.das.digital_out[6] = 1 #
                
                timeStart = 0.5+repeat/100
                sleep(timeStart)
                self.check_heaters_OFF(system_heaters, 'MainRelayOff', f'CHECK HEATERS OFF_{doorState}_{repeat}_{timeStart}')
                self.tester.device.button[0].push()
                self.tester.device.button[17].push()
                sleep(5)
                self.tester.das.digital_out[6] = 1 #
                sleep(10)
                self.check_heaters_ON(system_heaters, 'MainRelayOn', f'CHECK HEATERS ON_{doorState}_{repeat}_{timeStart}')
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
    
    def test_011_test_running_middle_error_26(self):
        # zaženi regulacijo(pečenje) zaprta vrata počakaj, da se releji vklopijo nato odpri vrata
        # Zapreš vrata in po rand time(0.5-2s) odpreš vrata
        # počakaš 1m na error_26
        # rand system run
        
        for repeat in range(1):
            self.standby_mode()
            self.set_temp_meat_probe_ntc(30)
            self.set_temp_PT1000(50)
            system_heaters = digital_box_heaters_H800()
            for repeat in range(30): #150
                timeStart = 1.4+repeat/100
                self.tester.device.button[0].push()
                changeSystem = random.randint(1, 10)
                self.tester.device.button[3].push(changeSystem)
                self.tester.device.button[17].push()
                sleep(10)
                self.tester.das.digital_out[6] = 0 # door
                sleep(timeStart)
                self.tester.das.digital_out[6] = 1 # door
                sleep(30)
                self.check_heaters_ON(system_heaters, 'MainRelayOn', f'CHECK HEATERS ON_{repeat}_{changeSystem}_{timeStart}')
                sleep(30)
                self.tester.device.button[0].push()
                sleep(3)
                self.check_heaters_OFF(system_heaters, 'MainRelayOff', f'CHECK HEATERS OFF_{repeat}_{changeSystem}_{timeStart}')
                #print('time=',timeStart,self.tester.das.digital_in[6:])
                im = self.grab_image(set_exposure=-7)
                #print(image_to_text(self.crop_image(im,['display','error_text']),lang='EN'))
                if image_to_text(self.crop_image(im,['display','error_text']),lang='EN') =='Error':
                    self.compare_text(f'Error_26',self.crop_image(im,['display','error']),'Err 26','error',language='EN')
                    self.saveImage_BBT(self.crop_image(im,['display','error']),f'error_{timeStart}s_{repeat}_{changeSystem}')
                    break
        self.tester.device.button[0].push()
        self.tester.das.digital_out[6] = 0 # door
        sleep(5)
        self.tester.das.digital_out[4] = 0 # 
        sleep(5)
        self.tester.das.digital_out[6] = 1 # door
    
    def test_012_door_open_running(self):
        # zaženeš pečenje temp > 230C
        # rand time odpiranja vrat(0.5-5s) in stevilo odpiranj vrat(1-5 krat)
        # po 15s preverim grelca SW_L in SW_N
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        system_heaters = digital_box_heaters_H800()
        self.tester.device.button[0].push()
        sleep(1)
        self.tester.device.button[17].push()
        self.set_temp_PT1000(230)
        for repeat in range(30):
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
    



        

            





       





        
        
