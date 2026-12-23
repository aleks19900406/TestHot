import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.G650_ph1 import dc, test_base_factory
from bio21.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep, time
from random import randint
from lib.helpers import MY_LOOKUP_TABLE
from bio21 import DIGITAL_BOX_PATH
from bio21 import RepeatedTimer

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION
repeatTest = 150
repeate = 30
decalWorking = 60 * 22
decalrepeat = 50


def check_decalcination(self, main_auto, preheat_icon, system_step1):
    pass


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


def check_program_end_2(self):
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
        elif im.read_text(MY_LOOKUP_TABLE) == "do or":
            self.tester.das.digital_out[1] = 1
            print("door close")
            sleep(2)
        sleep(0.2)


def check_error_14(self, allCombination, time):
    for find_error in range(time):
        im = self.executor.display[0].grab()
        if im.read_text(MY_LOOKUP_TABLE)[0:2] == "Er":
            self.compare_text(
                f"Error_7 detected combination {allCombination}",
                im,
                "Er 7",
            )
            self.device_off_G650()
            break
        elif find_error == time - 1:
            self.true_icon("Error_7 not detected", False)
            break
        sleep(0.5)


def open_door(self):
    self.tester.das.digital_out[1] = 0
    sleep(0.2)
    self.tester.das.digital_out[1] = 1
    sleep(0.2)
    self.tester.das.digital_out[1] = 0
    sleep(3)
    self.tester.das.digital_out[1] = 1


class Default_settings(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_000_reset_mute_sound_off(self):
        self.device_off_G650()
        self.mute_sound_G650()
        # self.mute_sound()

    def test_001_test(self):
        self.device_off_G650()
        self.set_program("settings")

    def test_002_switching_system_running(self):
        DelayTime = 1
        for all_test in range(10):
            self.device_off_G650()
            self.set_program("pro")
            self.tester.device.button[12].push(1)
            self.tester.device.button[10].push(1)
            self.set_temp_PT1000(300)
            sleep(3)
            t0 = time()
            for repeat in range(repeatTest):
                self.tester.device.button[3].push(1)
                sleep(DelayTime)
                t1 = time()
                runningTime = int(t1 - t0)
                try:
                    if (
                        self.tester.device.display[0]
                        .grab()
                        .read_text(MY_LOOKUP_TABLE)[0:2]
                        == "Er"
                    ):
                        self.compare_string(
                            f"runningTime {runningTime}s,Error Detected {all_test}.{repeat} delay {DelayTime}s",
                            self.tester.device.display[0]
                            .grab()
                            .read_text(MY_LOOKUP_TABLE)[0:2],
                            "Error",
                        )
                        DelayTime += 1
                        break
                    if repeat == repeatTest - 1:
                        self.compare_string(
                            f"runningTime {runningTime}s, No error {all_test}.{repeat} delay {DelayTime}s",
                            self.tester.device.display[1]
                            .grab()
                            .read_text(MY_LOOKUP_TABLE)
                            .replace(" ", ""),
                            "180",
                        )
                except IndexError:
                    print("reading display error")
                    break
        self.tester.device.button[0].push(1)

    def test_003_switching_system_running_1(self):
        DelayTime = 1
        Temp = 30
        for all_test in range(10):
            self.device_off_G650()
            self.set_program("pro")
            self.tester.device.button[12].push(1)
            self.tester.device.button[10].push(1)
            self.set_temp_PT1000(Temp)
            if (all_test % 10) == 0:
                DelayTime += 1
            if (all_test % 2) == 0:
                Temp = 30
                self.set_temp_PT1000(Temp)
            else:
                Temp = 300
                self.set_temp_PT1000(Temp)
            sleep(3)
            t0 = time()
            for repeat in range(repeatTest):
                self.tester.device.button[3].push(1)
                sleep(DelayTime)
                t1 = time()
                runningTime = int(t1 - t0)
                try:
                    if (
                        self.tester.device.display[0]
                        .grab()
                        .read_text(MY_LOOKUP_TABLE)[0:2]
                        == "Er"
                    ):
                        self.compare_string(
                            f"runningTime {runningTime}s,Error Detected {all_test}.{repeat} delay {DelayTime}s temp {Temp}°C",
                            self.tester.device.display[0]
                            .grab()
                            .read_text(MY_LOOKUP_TABLE)[0:2],
                            "Error",
                        )
                        DelayTime += 2
                        print(
                            "Error-->",
                            self.tester.device.display[0]
                            .grab()
                            .read_text(MY_LOOKUP_TABLE),
                        )
                        break
                    if repeat == repeatTest - 1:
                        if (
                            self.tester.device.display[0]
                            .grab()
                            .read_text(MY_LOOKUP_TABLE)[0:2]
                            != "Er"
                        ):
                            self.true_icon(
                                f"Error not detected runningTime {runningTime}s delay {DelayTime}s temp {Temp}°C",
                                True,
                            )
                except IndexError:
                    print(f"reading display error {repeat} {DelayTime}")
                    break
        self.tester.device.button[0].push(1)

    def test_14_dummy(self):           
        for _ in range(1000):
            error_detected = self.executor.display[0].grab()
            self.compare_text('error 10 detect',error_detected,'Er 10')
class Decalcitation_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_000_setting_decalcination(self):
        self.device_off_G650()
        self.set_program("settings")
        self.tester.device.button[5].push(1)
        Unfill = (
            self.tester.device.display[0]
            .grab()
            .read_text(MY_LOOKUP_TABLE)
            .replace(" ", "")
        )
        if Unfill == "dEcL":
            self.text_name("Execute decalcination", report_create=40)
            decal = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)
            # decall check
            self.compare_string(f"detect decalcination ", decal, "dE cL")
            # push t8
            self.tester.das.digital_out[3] = 1
            sleep(5)
            self.tester.das.digital_out[3] = 0
            sleep(1)
            # check decl and fill
            decal = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)
            self.compare_string(f"Run decalcination ", decal, "dE cL")
            fill = self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE)
            self.compare_string(f"Fill reservoir", fill, " F IL")
            # push t8
            self.tester.das.digital_out[3] = 1
            sleep(5)
            self.tester.das.digital_out[3] = 0
            sleep(1)
            # wait decal finish
            for run in range(decalWorking):
                if run == decalWorking / 2:
                    dec = (
                        self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE)
                    )
                    self.compare_string(
                        f"decalcination running repeat {run}", dec, " d EC"
                    )
                sleep(1)
            sleep(120)
            # fill reservoir
            fill = self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE)
            self.compare_string(f"refill reservoir", fill, " F IL")
            self.tester.das.digital_out[3] = 1
            sleep(5)
            self.tester.das.digital_out[3] = 0
            sleep(1)
            # wait 1min for end decal
            sleep(65)
            decal = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)
            self.compare_string(f"Decalcination end ", decal, "dE cL")
            decal = self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE)
            self.compare_string(f"Decalcination end ", decal, "E nd")
            # decal close
            self.tester.das.digital_out[3] = 1
            sleep(5)
            self.tester.das.digital_out[3] = 0
            sleep(1)
            self.tester.device.button[0].push(1)

    def test_001_decalcination(self):
        for repeatAllDecalcination in range(2):
            self.device_off_G650()
            self.text_name(
                f"All decalcination repeat repeat {repeatAllDecalcination}",
                report_create=40,
            )
            for repeat in range(decalrepeat):
                self.tester.device.button[0].push(1)
                sleep(5)
                Unfill = (
                    self.tester.device.display[0]
                    .grab()
                    .read_text(MY_LOOKUP_TABLE)
                    .replace(" ", "")
                )
                if Unfill == "UnFil":
                    # long press to the unfill
                    self.text_name(f"UnFill repeat {repeat}", report_create=40)
                    self.tester.das.digital_out[3] = 1
                    sleep(5)
                    self.tester.das.digital_out[3] = 0
                    sleep(65)
                elif Unfill == "dEcL":
                    self.text_name(
                        f"Execute decalcination after repeat {repeat}", report_create=40
                    )
                    decal = (
                        self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)
                    )
                    # decall check
                    self.compare_string(f"detect decalcination ", decal, "dE cL")
                    # push t8
                    self.tester.das.digital_out[3] = 1
                    sleep(5)
                    self.tester.das.digital_out[3] = 0
                    sleep(1)
                    # check decl and fill
                    decal = (
                        self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)
                    )
                    self.compare_string(f"Run decalcination ", decal, "dE cL")
                    fill = (
                        self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE)
                    )
                    self.compare_string(f"Fill reservoir", fill, " F IL")
                    # push t8
                    self.tester.das.digital_out[3] = 1
                    sleep(5)
                    self.tester.das.digital_out[3] = 0
                    sleep(1)
                    # wait decal finish
                    for run in range(decalWorking):
                        if run == decalWorking / 2:
                            dec = (
                                self.tester.device.display[1]
                                .grab()
                                .read_text(MY_LOOKUP_TABLE)
                            )
                            self.compare_string(
                                f"decalcination running repeat {run}", dec, " d EC"
                            )
                        sleep(1)
                    sleep(60)
                    # fill reservoir
                    fill = (
                        self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE)
                    )
                    self.compare_string(f"refill reservoir", fill, " F IL")
                    self.tester.das.digital_out[3] = 1
                    sleep(5)
                    self.tester.das.digital_out[3] = 0
                    sleep(1)
                    # wait 1min for end decal
                    sleep(65)
                    decal = (
                        self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE)
                    )
                    self.compare_string(f"Decalcination end display 0 ", decal, "dE cL")
                    decal = (
                        self.tester.device.display[1].grab().read_text(MY_LOOKUP_TABLE)
                    )
                    self.compare_string(f"Decalcination end display 1 ", decal, " E nd")
                    # decal close
                    self.tester.das.digital_out[3] = 1
                    sleep(5)
                    self.tester.das.digital_out[3] = 0
                    sleep(1)
                    self.tester.device.button[0].push(1)
                    break
                self.tester.device.button[0].push(1)
                sleep(3)
                self.set_program("prog")
                self.tester.device.button[11].push(9)
                self.tester.device.button[12].push(2)
                sleep(1)
                self.tester.device.button[8].push()
                sleep(1)
                self.tester.device.button[12].push()
                self.tester.device.button[0].push(2)
                sleep(1)


class Errors_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_001_error_7(self):
        allCombination = 0
        time_change_temp = 240
        time_door_open = 50
        for repeat in range(50):
            self.device_off_G650()
            self.set_temp_PT1000(30)
            allCombination += 1
            self.text_name(f"Repeat test {repeat}:{allCombination}", report_create=40)
            self.tester.das.digital_out[1] = 1
            self.set_program("pro")
            self.tester.device.button[3].push(1)
            self.tester.device.button[7].push(randint(26, 60))
            sleep(1)
            # set_time = self.executor.display[0].grab().read_text(MY_LOOKUP_TABLE)
            set_temp = (
                self.executor.display[1]
                .grab()
                .read_text(MY_LOOKUP_TABLE)
                .replace(" ", "")
            )
            # system_name = self.executor.icon[0].grab().system.name
            self.tester.device.button[12].push(1)
            sleep(2)
            change_PT1000 = RepeatedTimer(
                time_change_temp,
                regulate_temperature,
                self,
                set_temp,
            )
            change_PT1000.start()
            doorOpen = RepeatedTimer(
                time_door_open,
                open_door,
                self,
            )
            doorOpen.start()
            self.tester.device.button[10].push(1)
            for temp in range(30, int(set_temp.replace(" ", "")) + 50, 10):
                self.set_temp_PT1000(temp)
                sleep(0.2)
            for clock_time in range(randint(8, 25) * 60):
                sleep(1)
            change_PT1000.stop()
            doorOpen.stop()
            sleep(20)
            if allCombination == 1:
                self.tester.das.digital_out[1] = 0
                sleep(1)
                self.tester.device.button[0].push(1)
            elif allCombination == 2:
                self.tester.device.button[0].push(1)
                sleep(1)
                self.tester.das.digital_out[1] = 0
            elif allCombination == 3:
                self.tester.device.button[12].push(1)
                sleep(1)
                self.tester.das.digital_out[1] = 0
            elif allCombination == 4:
                self.tester.das.digital_out[1] = 0
                sleep(1)
                self.tester.device.button[12].push(1)
                allCombination = 0
            check_error_14(self, allCombination, 50)

    def test_002_error_7_quick(self):
        allCombination = 0
        self.device_off_G650()
        for repeat in range(100):
            self.set_temp_PT1000(30)
            allCombination += 1
            self.text_name(f"Repeat test {repeat}:{allCombination}", report_create=40)
            self.tester.das.digital_out[1] = 1
            self.set_program("pro")
            self.tester.device.button[3].push(1)
            self.tester.device.button[7].push(randint(1, 5))
            sleep(1)
            self.tester.device.button[12].push(1)
            self.tester.device.button[10].push(1)
            sleep(5)
            if allCombination == 1:
                self.tester.das.digital_out[1] = 0
                sleep(1)
                self.tester.device.button[0].push(1)
            elif allCombination == 2:
                self.tester.device.button[0].push(1)
                sleep(1)
                self.tester.das.digital_out[1] = 0
            elif allCombination == 3:
                self.tester.device.button[12].push(1)
                sleep(1)
                self.tester.das.digital_out[1] = 0
            elif allCombination == 4:
                self.tester.das.digital_out[1] = 0
                sleep(1)
                self.tester.device.button[12].push(1)
                allCombination = 0
            check_error_14(self, allCombination, 15)

    def test_005_cool_fan_stopped_cooling_down(self):
        # cool fan not stopped when oven is cooled down
        system_heaters = digital_box_heaters_PHASE_1()
        self.device_off_G650()
        for repeat in range(100):
            self.set_program("pro")
            self.tester.device.button[3].push(randint(2, 15))
            if (repeat % 2) == 0:
                self.tester.device.button[9].push(randint(1, 20))
            else:
                self.tester.device.button[11].push(randint(1, 20))

            tempSet = int(
                self.tester.device.display[1]
                .grab()
                .read_text(MY_LOOKUP_TABLE)
                .replace(" ", "")
            )
            system_idle = self.executor.icon[0].grab().system.name
            self.tester.device.button[12].push(1)
            sleep(1)
            self.tester.device.button[10].push(1)
            self.tester.das.digital_out[1] = 1
            for temp in range(30, tempSet + 30):
                self.set_temp_PT1000(temp)
                sleep(0.1)
                # sleep(1)
            runningTime = 60 * randint(3, 30)
            sleep(runningTime)
            # sleep(3)
            self.text_name(
                f"Repeat {repeat} test check cool fan OFF running time = {runningTime} , temp set = {tempSet} , system set = {system_idle}",
                report_create=30,
            )
            self.tester.device.button[0].push(1)
            for temp in range(tempSet + 30, 30, -5):
                self.set_temp_PT1000(temp)
                sleep(5)
                # sleep(0.1)
                if temp > 125:
                    self.check_heaters_ON(system_heaters, "COOLFAN")
                elif temp < 120:
                    self.check_heaters_OFF(system_heaters, "COOLFAN")
