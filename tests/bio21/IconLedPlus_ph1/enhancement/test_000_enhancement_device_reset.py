import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph1 import dc, test_base_factory, PARAMETER_PATH_PHASE_1
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION
repeat_test = 15

def get_index(start,stop,step):
    index =0 
    for _ in range(start,stop,step):
        index += 1
    return index

class Default_settings(test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)):
    def test01_regulation_1_temp_rise_more_then_25c(self):
        #temperature rise 25C in 8 min temp < 120
        for repeat in range(repeat_test): 
            time = (60*8)-15
            time_check_error = 30
            begin_temp = 20
            step = 5
            self.device_off()
            self.set_temp_PT1000(begin_temp)
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[5].push()
            self.text_name(f'Temp start {begin_temp} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+35,step): # raise temp for 25 C
                index = get_index(begin_temp,begin_temp+35,step)
                self.set_temp_PT1000(temp)
                sleep(time/index)
                #print('device temp pt1000',self.tester.device.info.pt1000)
            sleep(time_check_error)
            error_detected = self.executor.display[0].grab()
            #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',False)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',True)
            #print('#################################')
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[5].push(2)
            begin_temp = temp + 20
            self.text_name(f'Temp start {begin_temp} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+35,step): # raise temp for 35 C
                index = get_index(begin_temp,begin_temp+35,step)
                self.set_temp_PT1000(temp)
                sleep(time/index)
                #print('device temp pt1000',self.tester.device.info.pt1000)
            sleep(time_check_error)
            error_detected = self.executor.display[0].grab()
            #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',False)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',True)
        
    def test02_regulation_2_temp_not_rise_more_then_25c(self):
        # temp not rise 25min in 8min
        for repeat in range(repeat_test): 
            time = (60*8)-15
            time_check_error = 30
            begin_temp = 20
            step = 5
            self.set_temp_PT1000(begin_temp)
            self.device_off()
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[5].push()
            self.text_name(f'Temp start {begin_temp} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+20,5): # raise temp for 15 C
                index = get_index(begin_temp,begin_temp+20,5)
                self.set_temp_PT1000(temp)
                sleep(time/index)
                #print('device temp pt1000',self.tester.device.info.pt1000)
            sleep(time_check_error)
            error_detected = self.executor.display[0].grab()
            #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',True)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',False)
            
            self.device_off()
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[5].push()
            begin_temp = temp +20
            self.text_name(f'Temperature start {begin_temp} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+20,5): # raise temp for 35 C
                self.set_temp_PT1000(temp)
                sleep(time/4)
                #print('device temp pt1000',self.tester.device.info.pt1000)
            sleep(time_check_error)
            error_detected = self.executor.display[0].grab()
            #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',True)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',False)
            
    def test03_regulation_3_setpoint_fix_60(self):
        for repeat in range(repeat_test): 
            time = (60*8)-15
            time_check_error = 30
            begin_temp = 40
            setpoint= 60
            self.device_off()
            self.set_temp_PT1000(begin_temp)
            self.executor.button[0].push()
            sleep(3)
            self.executor.encoder[0].rotate(-1)
            self.executor.encoder[0].push()
            self.display_1_set_temperature(str(setpoint))
            self.executor.button[5].push()
            self.text_name(f'setpoint is {setpoint} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+15,5): # raise temp for 15 C
                index = get_index(begin_temp,begin_temp+15,5)
                self.set_temp_PT1000(temp)
                sleep(time/index)
                #print('device temp pt1000',self.tester.device.info.pt1000)
            sleep(time_check_error)
            error_detected = self.executor.display[0].grab()
            #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',False)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',True)
            
            self.executor.encoder[0].push()
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push()
            self.display_1_set_temperature(str(setpoint+40))
            self.executor.encoder[0].push()
            sleep(60)
            self.set_temp_PT1000(temp+10)
            sleep(time)
            self.text_name(f'setpoint change {setpoint+40} repeat={repeat}',report_create=30)
            error_detected = self.executor.display[0].grab()
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',True)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',False)
    	
    def test04_regulation_5_temp_more_then_120C(self):
        #temperature rise 5C in 15 min temp > 120
        for repeat in range(repeat_test): 
            time = (60*15)
            time_check_error = 30
            begin_temp = 20
            step = 5
            self.device_off()
            self.set_temp_PT1000(begin_temp)
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[5].push()
            for temp in range(begin_temp,110+begin_temp,5): # raise temp for 25 C
                self.set_temp_PT1000(temp)
                sleep(3)
                #print('device temp pt1000',self.tester.device.info.pt1000)
            self.text_name(f'Temperature start {temp} repeat={repeat}',report_create=30)
            self.set_temp_PT1000(temp+10)
            sleep(time) 
            sleep(time_check_error)
            error_detected = self.executor.display[0].grab()
            #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',False)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',True)
            self.set_temp_PT1000(temp+30)
            sleep(30)
            self.executor.button[0].push()
            sleep(3)
            self.executor.button[5].push(2)
            # set fix temperature error detected
            sleep(time) 
            sleep(time_check_error)
            self.text_name(f'Temperature stay  {temp} repeat={repeat}',report_create=30)
            error_detected = self.executor.display[0].grab()
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',True)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',False)
            
    def test05_cooling_oven_3h_more_then_60C(self):
        # temp not drop below 60C in 3h
        time = (60*60*3)
        #time = (60)
        time_check_error = 150
        begin_temp = 20
        setpoint = 300
        step = 5
        self.device_off()
        self.set_temp_PT1000(begin_temp)
        self.executor.button[0].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        self.executor.encoder[0].push(1)
        self.display_1_set_temperature(str(setpoint))
        self.executor.button[5].push()
        for temp in range(begin_temp,setpoint+30,5): # raise temp for 25 C
            self.set_temp_PT1000(temp)
            sleep(1)
        sleep(10)
        self.executor.button[0].push()
        sleep(3)
        for drop_temp in range(temp,80,-5):
            index = get_index(temp,80,-5)
            self.set_temp_PT1000(drop_temp)
            sleep(time/index)
        
        sleep(time_check_error)
        error_detected = self.executor.display[0].grab()
        if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
            self.true_icon('error is detected',True)
            self.compare_text('error',error_detected,'Er 10')
        else:
            self.true_icon('error not detected',False)
            
    def test06_cooling_oven_3h_lower_then_60C(self):        
        # temp lower then 60C in 3h
        time = (60*60*3)
        time_check_error = 150
        begin_temp = 20
        setpoint = 300
        step = 5
        self.device_off()
        self.set_temp_PT1000(begin_temp)
        self.executor.button[0].push()
        sleep(3)
        self.executor.encoder[0].rotate(-1)
        self.executor.encoder[0].push(1)
        self.display_1_set_temperature(str(setpoint))
        self.executor.button[5].push()
        for temp in range(begin_temp,setpoint+30,5): # raise temp for 25 C
            self.set_temp_PT1000(temp)
            sleep(1)
        sleep(10)
        self.executor.button[0].push()
        sleep(3)
        for drop_temp in range(temp,30,-5):
            index = get_index(temp,30,-5)
            self.set_temp_PT1000(drop_temp)
            sleep(time/index)
        sleep(time_check_error)
        error_detected = self.executor.display[0].grab()
        if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
            self.true_icon('error is detected',False)
            self.compare_text('error',error_detected,'Er 10')
        else:
            self.true_icon('error not detected',True)      
            
    def test_10_reset_mute_sound_off(self):
        self.factory_reset()
        self.executor.encoder[0].push(5)
        self.executor.button[3].push()
        sleep(3)
        self.mute_sound_enhancement()
       
            
    def test_11_error_b1(self):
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
            sleep(3)
    def test_12_production_enter(self):
            self.tester.das.main = 0
            sleep(3)
            self.tester.das.main = 1
            sleep(5)
            self.executor.button[2].push()
            sleep(0.2)
            self.executor.button[1].push()
            sleep(0.2)  
            self.executor.button[0].push()
            sleep(0.2)
            self.tester.das.digital_out[3,5] = 1
            sleep(5)
            self.tester.das.digital_out[3,5] = 0
            self.executor.button[2].push()
            sleep(0.2)
            self.executor.encoder[0].push()
    def test_13_factory_reset(self):
        self.device_off()
        self.executor.button[3].push()
        sleep(2)
        self.buttonLongPress('T4')
        for _ in range(15):
            Fact_reset = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
            if Fact_reset =='FAct':
                self.executor.encoder[0].push()
                self.executor.encoder[0].rotate(1)
                self.buttonLongPress('T6')
                break
            else:
                self.executor.encoder[0].rotate(1)
 