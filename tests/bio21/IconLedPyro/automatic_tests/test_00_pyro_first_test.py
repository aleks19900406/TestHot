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
from time import sleep

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.PYRO

text_file = open("Test_relay_4_6.txt", "w")


def program_temperature(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "program_temperature_default_lower_high", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp


def open_door(self):
    for door in range(5):
        self.tester.das.digital_out[1] = 0
        sleep(1)
        self.tester.das.digital_out[1] = 1
        sleep(4)
        sleep(door)


def door_lock(self):
    self.tester.das.main = 0
    sleep(3)
    self.tester.das.main = 1
    sleep(3)
    im = self.tester.device.display[0].grab()
    if im.read_text(MY_LOOKUP_TABLE) == " L oc":
        self.set_temp_PT1000(30)
    sleep(3)
    self.tester.das.digital_out[0] = 0
    print("!!!zaklep vrat!!!loc")
    for _ in range(10):
        if self.tester.das.digital_in[4] == True:
            print("!!!pyro lock door!!!")
            self.tester.das.digital_out[0] = 1
            sleep(2)
            self.tester.das.digital_out[0] = 0
            break
        sleep(1)


class PyroTest(test_base_factory(SET_MODEL, SET_BRAND)):
    def test_00_find_error_Er07(self):
        pt1000 = 0
        start_sleep = 6
        door_lock(self)
        for time in range(0, 1000, 1):
            self.tester.device.button[4].push()
            pt1000 += 1
            if pt1000 > 200:
                pt1000 = 0
                print("set pt1000", pt1000)
            self.set_temp_PT1000(30 + pt1000)
            im = self.tester.device.display[0].grab()
            if im.read_text(MY_LOOKUP_TABLE) == "Er 07":
                print("Error detected", start_sleep - (time / 1000))
                break
            sleep(3)
            self.tester.device.button[4].push(2)
            sleep(start_sleep - (time / 1000))
            print("add time", start_sleep - (time / 1000), "pt1000", pt1000)

    def test_01_regulation(self):
        time_reley_ON = 0
        count_reley_off = 0
        counter_all = 0
        #######################################
        input_relay1 = 0
        input_relay2 = 1
        relay_ON = 300
        time_door = 10
        #################################
        door_lock(self)
        self.set_temp_PT1000(30)
        self.tester.device.button[4].push(2)
        self.tester.das.digital_out[1] = 1

        for temp in range(100, 130, 5):
            self.set_temp_PT1000(temp)
            sleep(0.5)
        ##########     regulation     ############
        while True:
            counter_all += 1
            if (
                self.tester.das.digital_in[input_relay1] == False
                and self.tester.das.digital_in[input_relay2] == False
            ):
                count_reley_off += 1
                print("relay turn OFF", count_reley_off)
                text_file.writelines(f"relay turn OFF  {count_reley_off}\n")
                sleep(10)
                time_reley_ON = 0
                print("temperature regulate")
                for temp in range(130, 90, -5):
                    self.set_temp_PT1000(temp)
                    # print('TemperatureLow',temp)
                    sleep(0.5)
                sleep(60)
                open_door(self)
                for temp in range(90, 130, 5):
                    self.set_temp_PT1000(temp)
                    # print('Temperaturehigh',temp)
                    sleep(0.5)
                sleep(10)
            time_reley_ON += 1

            if time_reley_ON > relay_ON and (
                self.tester.das.digital_in[input_relay1] == True
                or self.tester.das.digital_in[input_relay2] == True
            ):
                text_file.writelines(
                    f"!!!!Relay is not turn OFF!!!! {count_reley_off}\n"
                )
                print("!!!!Relay is not turn OFF!!!!", count_reley_off)
                print("Relay state", self.tester.das.digital_in)
                break
            if counter_all > 20000:
                text_file.writelines(f"!!!!counter expired!!!!\n")
                print("counter expired")
                break
            # print('wait relay to turn OFF', time_reley_ON, counter_all)
            sleep(1)
        text_file.close()

    def test_02_change_setpoint_running_mode(self):
        door_lock(self)
        self.tester.device.button[4].push(2)
        self.tester.das.digital_out[1] = 1
        for repeat in range(20):
            self.setpoint_set(200)
            for temp in range(100, 210, 5):
                self.set_temp_PT1000(temp)
                sleep(5)
            print("setpoint reach high", repeat)
            sleep(10)
            self.setpoint_set(100)
            for temp in range(200, 90, -5):
                self.set_temp_PT1000(temp)
                sleep(5)
            print("setpoint reach low", repeat)

    def test_03_pyro_test(self):
        door_lock(self)
        self.select_system("STANDBY")
        self.select_system("PYRO")
        self.set_temp_PT1000(50)
        self.tester.das.digital_out[1] = 0  # door
        self.tester.device.button[4].push(2)
        self.tester.das.digital_out[1] = 1  # door
        for _ in range(10):
            for temp in range(50, 450, 5):
                self.set_temp_PT1000(temp)
                if temp == 255:
                    sleep(5)
                    self.tester.das.digital_out[0] = 1  # pyro lock
                sleep(5)
            sleep(30)
            for temp in range(450, 50, -5):
                self.set_temp_PT1000(temp)
                if temp == 145:
                    sleep(5)
                    self.tester.das.digital_out[0] = 0  # pyro lock
                sleep(5)
        self.tester.device.button[4].push()

    def test_04_heaters(self):
        timer = 0
        door_lock(self)
        self.select_system("SYSTEM1")
        self.tester.device.button[4].push(2)
        self.tester.das.digital_out[1] = 1  # door
        self.set_temp_PT1000(30)
        self.setpoint_set(110)
        while True:
            for temp in range(150, 50, -5):
                self.set_temp_PT1000(temp)
                # print("temp_down", temp)
                sleep(0.2)
            sleep(40)
            for a in range(50):
                if self.tester.das.digital_in[0] == True:
                    self.true_icon(
                        f"heater Main ON{timer}",
                        self.tester.das.digital_in[0],
                        True,
                    )
                    break
                sleep(1)
            if self.tester.das.digital_in[0] == False:
                im = self.tester.device.display[0].grab()
                self.true_icon(
                    f"!!!! heater Main ON !!! {im.read_text(MY_LOOKUP_TABLE)}",
                    self.tester.das.digital_in[0],
                    True,
                )
            for temp in range(50, 150, 5):
                self.set_temp_PT1000(temp)
                # print("temp_up", temp)
                sleep(0.2)

            sleep(40)
            for a in range(50):
                if self.tester.das.digital_in[0] == False:
                    self.false_icon(
                        f"heater Main OFF{timer}",
                        self.tester.das.digital_in[0],
                        False,
                    )
                    break
                sleep(1)
            if self.tester.das.digital_in[0] == True:
                im = self.tester.device.display[0].grab()
                self.false_icon(
                    f"!!! heater Main OFF !!! {im.read_text(MY_LOOKUP_TABLE)}",
                    self.tester.das.digital_in[0],
                    False,
                )
            timer += 1
            if timer >= 1:
                self.tester.device.button[4].push()
                break

    def test_05_heaters_ON(self):
        door_lock(self)
        self.select_system("STANDBY")
        self.select_system("PYRO")
        sleep(5)
        self.tester.device.button[4].push(1)
        temp = 30
        while True:
            temp += 2
            self.set_temp_PT1000(temp)
            if temp > 230:
                temp = 120
            if (
                self.tester.das.digital_in[0] == True
                and self.tester.das.digital_in[9] == False
            ):
                print("!!!!!!heaters stay ON!!!!!!!!!")
                self.tester.device.button[4].push(1)
                break
            if (
                self.tester.das.digital_in[0] == False
                and self.tester.das.digital_in[9] == True
            ):
                print("!!!relay not turn ON!!!")
                self.tester.device.button[4].push(1)
                break
            else:
                print(
                    "input",
                    self.tester.das.digital_in[9],
                    "output",
                    self.tester.das.digital_in[0],
                )
            sleep(2)

    def test_09_function_test(self):

        door_lock(self)
        self.select_system("STANDBY")
        door_lock(self)
        sleep(5)
        self.select_system("PYRO")
        sleep(2)
        self.tester.device.button[4].push()

        self.set_temp_PT1000(120)
        sleep(200)
        self.tester.das.main = 0
        sleep(3)
        self.tester.das.main = 1
        sleep(3)
        self.select_system("PYRO")
        sleep(2)
        self.tester.device.button[4].push()
        sleep(3)
        self.tester.device.button[4].push()
        for _ in range(10):
            print(self.tester.das.digital_in[4])
            if self.tester.das.digital_in[4] == True:
                self.tester.das.digital_out[0] = 1
                print("lock door")
                break
            sleep(1)
        sleep(5)
        if self.tester.das.digital_in[4] == True:
            print("end", self.tester.das.digital_in[4])
            self.tester.das.digital_out[0] = 0
            sleep(3)
            self.tester.das.digital_out[0] = 1