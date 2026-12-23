import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from time import time, sleep
from bio21.G650_ph2 import dc, test_base_factory, PARAMETER_PATH_G650_PH2
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH
from bio21 import RepeatedTimer
SET_BRAND = dc.Brand.DEFAULT
repeatTest = 100

def digital_box_heaters_PHASE_2():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase2"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

def digital_box_heaters_PHASE_1(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase2"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters
class Temperature_check:  # compere readed temperature with documentation
    def proposed(self, main_auto, Temp):
        im = self.executor.display[1].grab()
        t_proposed_convert = self.convert_readed_temperature(str(int(Temp)))
        # print("T_proposed", t_proposed, t_proposed_convert)
        self.compare_text(
            "Temp proposed",
            im,
            t_proposed_convert,
        )

    def Power(self, main_auto, Temp):
        im = self.executor.display[1].grab()
        t_proposed_convert = self.convert_readed_temperature(str(int(Temp)))
        # print("T_proposed", t_proposed, t_proposed_convert)
        self.compare_text(
            "Temp Power",
            im,
            t_proposed_convert,
        )

class Meal_weight:  # compere readed weight with documentation
    def proposed(self, set_temp, main_auto):
        im = self.executor.display[1].grab()
        t_proposed = str(set_temp[main_auto]["Quantity"])
        t_proposed_convert = f" {t_proposed}"
        self.compare_text(
            "Meal weight proposed",
            im,
            t_proposed_convert,
        )

    def add_quantity(self, quantity):
        im = self.executor.display[1].grab()
        self.compare_text(
            "Meal weight add quantity",
            im,
            f" {quantity}",
        )

class Time_check:
    # compere readed time with documentation
    def proposed(self, main_auto, time):
        im = self.executor.display[0].grab()
        self.compare_text(
            "Cooking time proposed",
            im,
            time,
        )

    def add_time(self, addTime):
        im = self.executor.display[0].grab()
        self.compare_text(
            "Cooking time add",
            im,
            addTime,
        )

def regulate_temperature(self, temp_doc):
    for change_temp_down in range(int(float(temp_doc)), int(float(temp_doc)) - 30, -5):
        self.set_temp_PT1000(change_temp_down)
        # print("regdown")
        sleep(1)
    sleep(10)
    for change_temp_up in range(change_temp_down, int(float(temp_doc)) + 20, 5):
        self.set_temp_PT1000(change_temp_up)
        # print("regup")
        sleep(1)

def check_program_end(self):
    for find_end in range(10):
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE) == " E nd":
            self.compare_text(
                "Program finish ",
                im,
                " E nd",
            )
            sleep(2.5)
            im = self.executor.display[0].grab()
            self.compare_text(
                "Program finish ",
                im,
                "00:00",
            )
            break
        elif im.read_text(MY_LOOKUP_TABLE) != " E nd" and find_end > 5:
            im = self.executor.display[0].grab()
            self.compare_text(
                f"Program not finish {im.read_text(MY_LOOKUP_TABLE)}",
                im,
                "00:00 or E nd",
            )
            break
        sleep(0.2)

def check_error_7(self):
    for find_error in range(100):
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE)[0:2] == "Er":
            self.compare_text(
                f"Error_14 detected ",
                im,
                "Er 14",
            )
            self.device_off_G650()
            break
        elif find_error == 99:
            self.true_icon("Error_14 not detected",True)
            break

def open_door(self):
    self.tester.das.digital_out[1]= 0
    sleep(3)
    self.tester.das.digital_out[1]= 1
  
    
class Default_settings(test_base_factory(dc.Model.COMBI_MICROWAVE, SET_BRAND)):
    
    def test_000_reset_mute_sound_off(self):
        self.device_off_G650()
        self.mute_sound_G650()
        #self.mute_sound()
    def test_001_test(self):
        #self.device_off_G650()
        self.set_program('settings')
    def test_002_switching_system_running(self):
        DelayTime = 1
        for all_test in range(10):    
            self.device_off_G650()
            self.set_program('pro')
            self.tester.device.button[12].push(1)
            self.tester.device.button[10].push(1)
            self.set_temp_PT1000(300)
            sleep(3)
            t0 = time()
            for repeat in range(repeatTest):
                self.tester.device.button[3].push(1)
                sleep(DelayTime)
                t1 = time()
                runningTime = int(t1-t0)
                try:
                    if self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)[0:2] == 'Er':
                        self.compare_string(f'runningTime {runningTime}s,Error Detected {all_test}.{repeat} delay {DelayTime}s',self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)[0:2],'Error')
                        DelayTime += 1
                        break
                    if repeat == repeatTest-1:
                        self.compare_string(f'runningTime {runningTime}s, No error {all_test}.{repeat} delay {DelayTime}s',
                                            self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE).replace(" ",""),'180')
                except IndexError:
                    print('reading display error')
                    break
        self.tester.device.button[0].push(1) 
    
    def test_003_switching_system_running_1(self):
        DelayTime = 1
        Temp = 30
        for all_test in range(10):    
            self.device_off_G650()
            self.set_program('pro')
            self.tester.device.button[12].push(1)
            self.tester.device.button[10].push(1)
            self.set_temp_PT1000(Temp)
            if (all_test % 10) == 0:
                 DelayTime += 1
            if (all_test % 2) == 0:
                    Temp=30
                    self.set_temp_PT1000(Temp)
            else:
                Temp=300
                self.set_temp_PT1000(Temp)
            sleep(3)
            t0 = time()
            for repeat in range(repeatTest):
                self.tester.device.button[3].push(1)
                sleep(DelayTime)
                t1 = time()
                runningTime = int(t1-t0)
                try:
                    if self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)[0:2] == 'Er':
                        self.compare_string(f'runningTime {runningTime}s,Error Detected {all_test}.{repeat} delay {DelayTime}s temp {Temp}°C',self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)[0:2],'Error')
                        DelayTime += 2
                        print('Error-->',self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE))
                        break
                    if repeat == repeatTest-1:
                        if self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)[0:2] != 'Er':
                            self.true_icon(f'Error not detected runningTime {runningTime}s delay {DelayTime}s temp {Temp}°C',True)
                except IndexError:
                    print(f'reading display error {repeat} {DelayTime}')
                    break
        self.tester.device.button[0].push(1) 

class Cooling_fan_test(test_base_factory(dc.Model.COMBI_MICROWAVE, SET_BRAND)):  
    
    def test_001_cool_fan_running_power_lost(self):
        system_heaters = digital_box_heaters_PHASE_2()
        self.device_off_G650()  
        list_program =['pro','auto','prog','other']
        for programSelect in list_program:
            self.set_temp_PT1000(30)
            self.set_program('pro')
            self.tester.device.button[3].push(6)
            self.tester.device.button[12].push(1)
            self.tester.das.digital_out[1] = 1
            self.set_temp_PT1000(300)
            sleep(10)
            self.tester.device.button[0].push(1)
            sleep(5)
            t0 = time()
            for coolFanTime in range(60*70):
                if (self.tester.das.digital_in[12] != True):
                    colFanOFF = 1
                    break
                else:
                    colFanOFF = 0
                sleep(1)
            t1 = time()
            if (t1-t0) > 3500:
                self.true_icon(f'>> Cool fan is off after 1h << time {round(t1-t0,1)} coolFan {colFanOFF}',True)
            else:
                self.true_icon(f'>> Cool fan turn off to fast << time {round(t1-t0,1)} coolFan {colFanOFF}',False)
            self.set_temp_PT1000(30)
            sleep(10)
            # run other programs
            self.set_program(programSelect)
            #####################################
            if programSelect == 'prog':
                self.tester.device.button[12].push(2)
           
            else: 
                self.tester.device.button[3].push(6)
                self.tester.device.button[12].push(1)
            self.tester.das.digital_out[1] = 1
            self.set_temp_PT1000(300)
            sleep(10)
            self.tester.das.main = 0
            sleep(100)
            self.tester.das.main = 1
            sleep(10)
            if (self.tester.das.digital_in[12] == True):
                self.true_icon(f'>> Cool fan is turn ON after power lost  << program running {programSelect}',True)
                self.check_heaters_ON(system_heaters, "COOLFAN")
            else:
                self.true_icon(f'>> Cool fan is not turn ON after power lost  << program running {programSelect}',False)
                self.check_heaters_ON(system_heaters, "COOLFAN")
            for temp in range(300,30,-5):
                self.set_temp_PT1000(temp)
                sleep(5)
                if temp > 125:
                    self.check_heaters_ON(system_heaters, "COOLFAN")
                elif temp < 120:
                    self.check_heaters_OFF(system_heaters, "COOLFAN")
    
    def test_002_cool_fan_stopped_cooling_down(self):
        # cool fan not stopped when oven is cooled down
        system_heaters = digital_box_heaters_PHASE_2()
        self.device_off_G650()
        for repeat in range(30):
            self.set_program('pro')
            self.tester.device.button[3].push(randint(2,15))
            if (repeat % 2) == 0:
                self.tester.device.button[9].push(randint(1,20))
            else:
                self.tester.device.button[11].push(randint(1,20))
                
            tempSet = int(self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE).replace(" ",""))
            system_idle = self.executor.icon[0].grab().system.name
            self.tester.device.button[12].push(1)
            sleep(1)
            self.tester.device.button[10].push(1)
            self.tester.das.digital_out[1] = 1
            for temp in range (30,tempSet+30):
                self.set_temp_PT1000(temp)
                sleep(0.1)
                #sleep(1)
            runningTime = 60 * randint(3,30)
            sleep(runningTime)
            self.text_name(f'Repeat {repeat} test check cool fan OFF running time = {runningTime} , temp set = {tempSet} , system set = {system_idle}',report_create=30)
            self.tester.device.button[0].push(1)
            t0 = time()
            for temp in range(tempSet+30,30,-5):
                self.set_temp_PT1000(temp)
                sleep(15)
                #sleep(0.1)
                if temp > 125:
                    self.check_heaters_ON(system_heaters, "COOLFAN")
                elif temp < 120:
                    self.check_heaters_OFF(system_heaters, "COOLFAN")
            t1 = time()
            if (t1-t0) >= 310:
                sleep(1)
            else:
                sleep(310-(t1-t0))
            self.text_name(f'Cool fan is off after 5min',report_create=30)
            self.check_heaters_OFF(system_heaters, "COOLFAN")
    
    def test_003_cool_fan_stopped_cooling_down_temp_low_fast(self):
        # cool fan not stopped when oven is cooled down
        system_heaters = digital_box_heaters_PHASE_2()
        self.device_off_G650()
        for repeat in range(20):
            self.set_program('pro')
            self.tester.device.button[3].push(randint(2,15))
            if (repeat % 2) == 0:
                self.tester.device.button[9].push(randint(1,20))
            else:
                self.tester.device.button[11].push(randint(1,20))
                
            tempSet = int(self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE).replace(" ",""))
            system_idle = self.executor.icon[0].grab().system.name
            self.tester.device.button[12].push(1)
            sleep(1)
            self.tester.device.button[10].push(1)
            self.tester.das.digital_out[1] = 1
            for temp in range (30,tempSet+30):
                self.set_temp_PT1000(temp)
                sleep(0.1)
                #sleep(1)
            runningTime = 60 * randint(3,30)
            sleep(runningTime)
            self.text_name(f'Repeat {repeat} test check cool fan OFF running time = {runningTime} , temp set = {tempSet} , system set = {system_idle}',report_create=10)
            self.tester.device.button[0].push(1)
            t0 = time()
            for temp in range(tempSet+30,30,-5):
                self.set_temp_PT1000(temp)
                sleep(1)
                #sleep(0.1)
                if temp > 125:
                    self.check_heaters_ON(system_heaters, "COOLFAN")
            t1 = time()
            sleep(330-(t1-t0))
            self.text_name(f'Cool fan is off after 5min time={t1-t0}',report_create=30)
            self.check_heaters_OFF(system_heaters, "COOLFAN")
    
    def test_004_cool_fan_delay_MW_working(self):
        system_heaters = digital_box_heaters_PHASE_2()
        for repeat in range(5):
            for workingMode in range(0,4):
                self.device_off_G650()
                self.set_program('pro')
                system_idle = self.executor.icon[0].grab().system.name
                # working < 1min
                if workingMode == 0:
                    self.tester.device.button[5].push(randint(1,5))
                # working  1 - 5min
                elif workingMode == 1:
                    self.tester.device.button[7].push(randint(1,22))
                # working 5 - 10min
                elif workingMode == 2:
                    self.tester.device.button[7].push(randint(25,54))
                # working > 10min
                elif workingMode == 3:
                    self.tester.device.button[7].push(randint(58,70))
                timeSet = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
                
                if repeat % 2 == 0:
                    self.tester.device.button[9].push(randint(0,4))
                else:
                    self.tester.device.button[11].push(randint(0,1))
                PowerSet = self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
                timeConvert =(int(timeSet[0:2])*60) +int(timeSet[3:5])
                self.tester.device.button[12].push(1)
                sleep(timeConvert)
                self.text_name(f'MW cool fan working cooking stopped workingMode = {workingMode},systemSelect = {system_idle},timeSet = {timeSet},powerSet = {PowerSet},repeat = {repeat}')
                check_program_end(self)
                if repeat == 0:
                # fan cool working 30s
                    for time in range(25):
                        if time % 5 == 0:
                            self.check_heaters_ON(system_heaters, "COOLFAN")
                        sleep(1)
                    sleep(10)
                    self.check_heaters_OFF(system_heaters, "COOLFAN")
                # fan cool working 120s
                elif repeat == 1:
                    for time in range(110):
                        if time % 20 == 0:
                            self.check_heaters_ON(system_heaters, "COOLFAN")
                        sleep(1)
                    sleep(40)
                    self.check_heaters_OFF(system_heaters, "COOLFAN")
                # fan cool working 300s
                elif repeat == 2:
                    for time in range(280):
                        if time % 40 == 0:
                            self.check_heaters_ON(system_heaters, "COOLFAN")
                        sleep(1)
                    sleep(60)
                    self.check_heaters_OFF(system_heaters, "COOLFAN")
                # fan cool working 15min
                elif repeat == 3:
                    for time in range(880):
                        if time % 100 == 0:
                            self.check_heaters_ON(system_heaters, "COOLFAN")
                        sleep(1)
                    sleep(100)
                    self.check_heaters_OFF(system_heaters, "COOLFAN")
        