import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPyro import dc, test_base_factory, PARAMETER_PATH_PHASE_1
from bio21 import MY_LOOKUP_TABLE
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import time,sleep


SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.PYRO
repeat_test = 10

def door_lock(self):
    print("!!!zaklep vrat!!!loc")
    self.tester.das.digital_out[1] = 1
    for _ in range(10):
        print(self.tester.das.digital_in[0:5])
        if self.tester.das.digital_in[4] == True:
            print("!!!pyro lock door!!!")
            self.tester.das.digital_out[0] = 1
            sleep(2)
            self.tester.das.digital_out[0] = 0
            break
        sleep(1)

def get_index(start,stop,step):
    index =0 
    for _ in range(start,stop,step):
        index += 1
    return index
class PyroTestFindError(test_base_factory(SET_MODEL, SET_BRAND)):
    def test_00_start_stop_open_door(self):
        self.device_off()
        self.select_system("STANDBY")
        sleep(2)
        self.select_system("SYSTEM2")
        sleep(2)
        for a in range(100):
            sleep_time = a / 100
            self.tester.das.digital_out[1] = 1  # door
            self.tester.device.button[4].push()
            sleep(10)
            self.tester.device.button[4].push()
            sleep(sleep_time)
            self.tester.das.digital_out[1] = 0  # door
            sleep(35)
            im = self.executor.display[0].grab()
            if im.read_text(MY_LOOKUP_TABLE)[0:2] == "Er":
                self.compare_text("Error detected", im, im.read_text(MY_LOOKUP_TABLE))
            else:
                self.true_icon(f"Start/stop open door time={sleep_time}", True)
            self.tester.device.button[4].push()
        self.select_system("STANDBY")

    def test_01_start_selector_open_door(self):
        self.device_off()
        self.tester.das.digital_out[1] = 1
        self.setpoint_set(200)
        self.set_temp_PT1000(50)
        self.select_system("STANDBY")
        sleep(2)
        for t in range(100):
            time1 = t / 100
            self.select_system("SYSTEM2")
            sleep(2)
            self.tester.device.button[4].push()
            sleep(10)
            self.select_system("PREHEAT")
            sleep(time1)
            self.tester.das.digital_out[1] = 0
            sleep(35)
            self.tester.das.digital_out[1] = 1
            im = self.executor.display[0].grab()
            if im.read_text(MY_LOOKUP_TABLE)[0:2] == "Er":
                self.compare_text("Error detected", im, im.read_text(MY_LOOKUP_TABLE))
            else:
                self.true_icon(f"Selector open door time={time1}", True)
        self.select_system("STANDBY")

    def test_02_door(self):
        self.device_off()
        self.set_temp_PT1000(50)
        self.setpoint_set(200)
        self.select_system("STANDBY")
        sleep(2)
        self.select_system("SYSTEM2")
        sleep(2)
        self.tester.device.button[4].push()
        for repeat in range(100):
            time1 = (repeat) / 100
            sleep(10)
            self.tester.das.digital_out[1] = 0
            sleep(2)
            self.tester.das.digital_out[1] = 1
            sleep(time1)
            self.tester.das.digital_out[1] = 0
            sleep(35)
            self.tester.das.digital_out[1] = 1
            self.set_temp_PT1000(((repeat * 2) + 20))
            im = self.executor.display[0].grab()
            if im.read_text(MY_LOOKUP_TABLE)[0:2] == "Er":
                self.compare_text("Error detected", im, im.read_text(MY_LOOKUP_TABLE))
            else:
                self.true_icon(f"Open/close door running time={time1}", True)
        self.select_system("STANDBY")

    def test_03_regulation_off_door_open(self):
        self.device_off()
        self.select_system("SYSTEM2")
        self.tester.das.digital_out[1] = 1
        self.set_temp_PT1000(50)
        self.setpoint_set(100)
        sleep(2)
        self.setpoint_set(200)
        self.select_system("STANDBY")

    def test_04_gratin_error_27(self):
        for repeat in range(0,40):
            self.device_off()
            self.select_system("STANDBY")
            sleep(5)
            self.select_system("SYSTEM4")
            sleep(5)
            self.executor.button[4].push(1)
            self.set_temp_PT1000(200)
            self.setpoint_set(180)
            self.text_name(f"Running bake {repeat}",report_create=40)
            for time_display in range(0,650): # 10 min gratin
                time_start = time()
                self.executor.button[0].push(1)
                im = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
                if im == 'Er27':
                    self.compare_icons(f'Error {im} detected before setpoint change {time_display}',im,'!!!Er27!!!')
                    break
                time_stop = time()
                try:
                    sleep(1-(time_stop-time_start))
                except ValueError:
                    print('negative time',time_stop-time_start)
                    continue
            
            self.text_name(f"change setpoint {repeat}",report_create=40)
            self.setpoint_set(250)
            sleep(5)
            self.setpoint_set(180)
            self.set_temp_PT1000(200)
            sleep(20)
            for _ in range(0,50):
                self.executor.button[0].push(1)
                sleep(0.2)
            im = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
            if im == 'Er27':
                self.compare_icons(f'Error {im} detected setpoint change',im,'!!!Er27!!!')
            self.executor.button[4].push(2)
            
            
    
            
class PyroTestError_E10_drift(test_base_factory(SET_MODEL, SET_BRAND)):
    
    def test01_regulation_1_temp_rise_more_then_25c(self):
            #temperature rise 25C in 8 min temp < 120
        for repeat in range(repeat_test): 
            time = (60*8)-15
            time_check_error = 30
            begin_temp = 20
            step = 5
            self.executor.button[4].push(3)
            self.device_off()
            self.setpoint_set(180)
            self.set_temp_PT1000(begin_temp)
            self.select_system('STANDBY')
            self.select_system('SYSTEM2')
            sleep(3)
            self.executor.button[4].push(1)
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
            self.executor.button[4].push()
            sleep(1)
            end_program = self.executor.display[0].grab()
            self.compare_text('End program',end_program,' E nd')
            self.executor.button[4].push(2)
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
        self.executor.button[4].push()
        sleep(1)
        end_program = self.executor.display[0].grab()
        self.compare_text('End program',end_program,' E nd')
        
    def test02_regulation_2_temp_not_rise_more_then_25c(self):
        # temp not rise 25min in 8min
        for repeat in range(repeat_test): 
            time = (60*8)-15
            time_check_error = 50
            begin_temp = 20
            step = 5
            self.set_temp_PT1000(begin_temp)
            self.executor.button[4].push(3)
            self.device_off()
            self.setpoint_set(180)
            self.select_system('STANDBY')
            self.select_system('SYSTEM2')
            sleep(3)
            self.executor.button[4].push(1)
            self.text_name(f'Temp start {begin_temp} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+15,5): # raise temp for 15 C
                index = get_index(begin_temp,begin_temp+15,5)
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
            
            self.executor.button[4].push()
            self.device_off()
            self.select_system('STANDBY')
            self.select_system('SYSTEM2')
            sleep(3)
            self.executor.button[4].push(1)
            begin_temp = temp +20
            self.text_name(f'Temperature start {begin_temp} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+20,5): # raise temp for 35 C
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
            
            self.executor.button[4].push()
        
    def test03_regulation_3_setpoint_fix_80(self):
        # set fix setpoint 80 and raise temperature to setpoint
        # change setpoint 120 temperature sty the same 
        for repeat in range(repeat_test): 
            time = (60*8)-15
            time_check_error = 60
            begin_temp = 60
            setpoint= 80
            self.executor.button[4].push(3)
            self.device_off()
            self.setpoint_set(setpoint)
            self.set_temp_PT1000(begin_temp)
            self.select_system('STANDBY')
            self.select_system('SYSTEM2')
            sleep(3)
            self.executor.button[4].push(1)
            self.text_name(f'setpoint is {setpoint} repeat={repeat}',report_create=30)
            for temp in range(begin_temp,begin_temp+25,5): # raise temp for 15 C
                index = get_index(begin_temp,begin_temp+25,5)
                self.set_temp_PT1000(temp)
                sleep(time/index)
                #print('device temp pt1000',self.tester.device.info.pt1000)
            sleep(time_check_error)
            error_detected = self.executor.display[0].grab()
            #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('Er 10 is detected',False)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',True)
            
            self.setpoint_set(setpoint+40)
            sleep(60)
            self.set_temp_PT1000(temp+5)
            sleep(time)
            sleep(time_check_error)
            self.text_name(f'setpoint change {setpoint+40} repeat={repeat}',report_create=30)
            error_detected = self.executor.display[0].grab()
            if error_detected.read_text(MY_LOOKUP_TABLE) == 'Er 10':
                self.true_icon('error is detected',True)
                self.compare_text('error',error_detected,'Er 10')
            else:
                self.true_icon('error not detected',False)
                self.compare_text('error',error_detected,'Er 10')
            	
    def test04_regulation_5_temp_more_then_120C(self):
        #temperature rise 5C in 15 min temp > 120
        for repeat in range(repeat_test): 
            time = (60*15)
            #time = (60*1)
            time_check_error = 30
            begin_temp = 20
            step = 5
            self.executor.button[4].push(3)
            self.device_off()
            self.setpoint_set(180)
            self.set_temp_PT1000(begin_temp)
            self.select_system('STANDBY')
            self.select_system('SYSTEM2')
            sleep(3)
            self.executor.button[4].push(1)
            for temp in range(begin_temp,110+begin_temp,5): 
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
            self.executor.button[4].push()
            sleep(2)
            self.executor.button[4].push(2)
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
        self.executor.button[4].push(3)
        self.device_off()
        self.set_temp_PT1000(begin_temp)
        self.select_system('STANDBY')
        self.select_system('SYSTEM2')
        sleep(3)
        self.executor.button[4].push(1)
        self.setpoint_set(setpoint)
        for temp in range(begin_temp,setpoint+30,5): # raise temp for 25 C
            self.set_temp_PT1000(temp)
            sleep(1)
        sleep(10)
        self.executor.button[4].push()
        self.select_system('STANDBY')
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
        #time = 60
        time_check_error = 150
        begin_temp = 20
        setpoint = 300
        step = 5
        self.executor.button[4].push(3)
        self.device_off()
        self.set_temp_PT1000(begin_temp)
        self.select_system('STANDBY')
        self.select_system('SYSTEM2')
        sleep(3)
        self.executor.button[4].push(1)
        self.setpoint_set(setpoint)
        for temp in range(begin_temp,setpoint+30,5): # raise temp for 25 C
            self.set_temp_PT1000(temp)
            sleep(1)
        sleep(10)
        self.executor.button[4].push()
        self.select_system('STANDBY')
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

    def test10_test(self):
        error_detected = self.executor.display[0].grab()
        #print("check error",error_detected.read_text(MY_LOOKUP_TABLE))
 
        self.compare_text('error',error_detected,' E nd')
        """
        self.set_temp_PT1000(10)
        self.device_off()
        self.select_system('SYSTEM2')
        self.executor.button[4].push(2)
        self.setpoint_set(180)
        print(self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE))
        """
            
            