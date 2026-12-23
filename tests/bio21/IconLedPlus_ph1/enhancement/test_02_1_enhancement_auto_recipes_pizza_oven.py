import os
from re import S
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21.IconLedPlus_ph1 import (
    dc,
    test_base_factory,
    PARAMETER_PATH_PHASE_1,
)
from bio21 import DIGITAL_BOX_PATH
from lib.helpers import MY_LOOKUP_TABLE
from bio21.data import SELECT_EXECUTOR
from time import sleep
from bio21 import RepeatedTimer

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MULTIFUNCTION

def settings_menu(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "settings_menu", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, self.tester.doc.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def auto_recipes_PHASE_1(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_PHASE_1, "auto_recipes", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "PIZZA_OVEN"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def digital_box_heaters_PHASE_1(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "System_phase1"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters


def addHourAndMinute(time1: str, time2: str):
    hour0 = time1[0:2]
    minute0 = time1[3:5]
    hour1 = time2[0:2]
    minute1 = time2[3:5]
    hour01 = str(int(hour0) + int(hour1))
    minute01 = str(int(minute0) + int(minute1))
    if int(hour01) < 10:
        addhour0 = 0
    else:
        addhour0 = ""
    if int(minute01) >= 60:
        houradd, minuteadd = divmod(int(minute01), 60)
        hour = str(int(hour01) + int(houradd))
        minute = str(int(minuteadd))
    else:
        hour = hour01
        minute = minute01

    if int(minute) < 10:
        minadd0 = 0

    else:
        minadd0 = ""
    addhourMinute = f"{addhour0}{str(int(hour))}:{minadd0}{str(int(minute))}"
    return addhourMinute


def coutdownHourAndMinute(time1: str, time2: str):
    hour0 = time1[0:2]
    minute0 = time1[3:5]
    hour1 = time2[0:2]
    minute1 = time2[3:5]
    hour01 = str(int(hour0) - int(hour1))
    minute01 = str(int(minute0) - int(minute1))

    houradd, minuteadd = divmod(int(minute01), 60)

    hour = int(hour01) + int(houradd)
    minute = minuteadd + (hour * 60)
    min = abs(int(minute))
    return min


def total_time(time_diff: int, step: int, time):

    productTime = []
    timeADD = []
    diffAddTime = time_diff / step
    diffAddTimeZero = 0
    productTime.append("00:00")

    for _ in range(0, int(step - 1)):
        quotient, remainder = divmod(diffAddTime + diffAddTimeZero, 1)
        diffAddTimeZero = remainder
        if quotient < 10:
            addZero = "0"
        else:
            addZero = ""
        productTime.append(f"00:{addZero}{str(int(quotient))}")
    for addTime in productTime:
        totalTime = addHourAndMinute(time, addTime)
        time = totalTime
        timeADD.append(totalTime)

    return timeADD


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


class Check_icon:
    def weight(self, main_auto):
        icon_kg = self.executor.icon[23].grab()
        self.compare_icons(
            "Weight icon state",
            icon_kg.state.name,
            "ON",
            icon_kg.state.name,
        )

    def temperature(self, main_auto):
        icon_celsius = self.executor.icon[24].grab()
        self.compare_icons(
            "Temperature icon state",
            icon_celsius.state.name,
            "ON",
            icon_celsius.state.name,
        )

    def power(self, main_auto):
        icon_power = self.executor.icon[25].grab()
        self.compare_icons(
            "power icon state",
            icon_power.state.name,
            "ON",
            icon_power.state.name,
        )

    def preheat(self, get_param, main_auto):
        icon_preheat = self.executor.icon[19].grab()
        preheat_state = str(get_param[main_auto]["Preheat"])
        if preheat_state == "P":
            compere_state = "ON"
        else:
            compere_state = "OFF"
        self.compare_icons(
            "Preheat icon state",
            icon_preheat.state.name,
            compere_state,
            compere_state,
        )


def check_system(self, main_auto):
    system_name = self.executor.icon[0].grab().system.name
    self.compare_icons(
        "System heaters",
        system_name,
        main_auto,
        main_auto,
    )


def check_recipes_name(
    self,
    get_recipes_name,
    main_auto,
):
    im = self.executor.display[0].grab()
    Program_name = str(get_recipes_name[main_auto]["Mark"])
    self.compare_text(
        "Recipes name",
        im,
        Program_name,
        main_auto.replace("0", ""),
        report_create=25,
    )


def check_time_auto_recipes(self, get_system, main_auto, time0, time1="00:00"):

    print("#####################################sleep0_time0", time0)
    print("check heater0", get_system[main_auto]["System"])
    if time1 != "00:00":
        print("#####################################sleep0_time1", time1)
        print("check heater1", get_system[main_auto]["System"])
    print("END")


def check_preheat(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Preheat name",
        im,
        "Pr ht",
    )


def check_door(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Preheat name",
        im,
        "do or",
    )

def check_open(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Check open the door",
        im,
        "0P En",
    )

def check_cooking_time(self, time01):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Cooking time",
        im,
        time01,
    )


def check_steam(self):
    im = self.executor.display[0].grab()
    self.compare_text(
        "Steam fill tank",
        im,
        "FI LL",
    )
    icon = self.executor.icon[16].grab()  # icon steam
    self.compare_icons("Steam icon", icon.state.name, "OFF")
    self.executor.button[5].push()


def open_door(self):
    self.tester.das.digital_out[1] = 1
    sleep(4)
    self.tester.das.digital_out[1] = 0


def close_door(self):
    self.tester.das.digital_out[1] = 0
    sleep(4)
    self.tester.das.digital_out[1] = 1


######################### threading function ###########################################
def check_parameters_icon(self, main_auto, state_icon, system_step):
    groop_icons = self.tester.device.icon[30].grab()
    icons = [groop_icons[i].brightness_level for i in sorted(map(int, groop_icons))]
    # print("parameters icons", icons, state_icon)

    if icons != state_icon:
        display0 = self.executor.display[0].grab()
        self.compare_icons(
            f"Groop icons[step1,step2,gratin,preheat,°C,power,clock]{system_step} ",
            icons,
            state_icon,
            display0.read_text(MY_LOOKUP_TABLE),
        )


def check_parameters_running(self, system_step1, temp_doc, system_heaters):
    if system_step1 == "MICROWAVE":
        self.set_temp_PT1000(300)
        sleep(2)
    else:
        for change_temp_down in range(
            int(float(temp_doc)), int(float(temp_doc)) - 30, -5
        ):
            self.set_temp_PT1000(change_temp_down)
            # print(self.tester.device.info.pt1000)
            sleep(1)
        sleep(40)
    self.check_system(system_step1)
    if system_step1 == "MICROWAVE":
        Temperature_check.Power(self, None, temp_doc)
    else:
        Temperature_check.proposed(self, None, temp_doc)
    self.check_heaters_ON(system_heaters, system_step1)
    self.check_heaters_OFF(system_heaters, system_step1)
    self.set_temp_PT1000(int(float(temp_doc)))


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


########################################################################################
def change_temperature(self, temp_doc):

    for change_temp in range(30, int(temp_doc) + 30, 10):
        self.set_temp_PT1000(change_temp)
        sleep(1)


def running_mode_one_step(
    self, main_auto, time0, system_step1, get_auto_recipes, system_heaters
):
    steam = "OFF"
    time_check_icon = 120
    time_check_running = 300
    time_change_temp = 250
    time_check_steam = (60*10+20)
    self.set_temp_PT1000(20)
    sleep(5)
    if get_auto_recipes[main_auto]["System"] == "MICROWAVE":
        Temp_doc = get_auto_recipes[main_auto]["Power"]
    else:
        Temp_doc = get_auto_recipes[main_auto]["Temp_proposed"]
    close_door(self)
    self.executor.button[5].push()
    sleep(1)
    if (
        self.tester.device.model.name == "PYRO_STEAM_ASSIST"
        or self.tester.device.model.name == "STEAM_ASSIST"
    ) and get_auto_recipes[main_auto]["Steam"] == "Y":
        steam = "ON"
        check_steam(self)
    if get_auto_recipes[main_auto]["Preheat"] == "P":
        preheat_icon = [0, 0, 0, 2, -1, 0, 1]
        check_parameters_icon(self, main_auto, preheat_icon, system_step1)
        sleep(5)
        check_preheat(self)
        if get_auto_recipes[main_auto]["System"] == "MICROWAVE":
            self.set_temp_PT1000(300)
            preheat_icon = [0, 0, 0, 2, 0, 2, 1]
        else:
            change_temperature(self, get_auto_recipes[main_auto]["Temp_proposed"])
            self.set_temp_PT1000(300)
        sleep(40)
        check_open(self)
        open_door(self)
        sleep(2)
        check_door(self)
        close_door(self)
        sleep(2)
        check_cooking_time(self, time0)
    else:
        if get_auto_recipes[main_auto]["System"] == "MICROWAVE":
            preheat_icon = [0, 0, 0, 0, 0, 2, 1]
        else:
            preheat_icon = [0, 0, 0, 0, -1, 0, 1]
        check_parameters_icon(self, main_auto, preheat_icon, system_step1)
        self.set_temp_PT1000(300)
        check_cooking_time(self, time0)
        # set_high_temperature(self)
        sleep(5)

    if get_auto_recipes[main_auto]["System"] == "MICROWAVE":
        time_convert_second = coutdownHourAndMinute(time0, "00:00")
        state_icon = [0, 0, 0, 0, 0, 2, 1]
    else:
        time_convert_second = coutdownHourAndMinute(time0, "00:00") * 60
        state_icon = [0, 0, 0, 0, 2, 0, 1]
    if time_convert_second < (7 * 60):  # if time is smaller then 7 min
        time_check_icon = time_convert_second / 3
        time_check_running = time_convert_second / 3
    ############Threading call function ################################################
    check_icon = RepeatedTimer(
        time_check_icon,
        check_parameters_icon,
        self,
        main_auto,
        state_icon,
        system_step1,
    )
    check_icon.start()
    check_running = RepeatedTimer(
        time_check_running,
        check_parameters_running,
        self,
        system_step1,
        Temp_doc,
        system_heaters,
    )
    check_running.start()

    change_PT1000 = RepeatedTimer(
        time_change_temp,
        regulate_temperature,
        self,
        get_auto_recipes[main_auto]["Temp_proposed"],
    )
    if get_auto_recipes[main_auto]["System"] != "MICROWAVE":
        change_PT1000.start()

    ####################################################################################
    # time_convert_secondf
    for clock_time in range(time_convert_second):
        if clock_time == time_check_running * 2:
            check_running.stop()
        sleep(1)
    check_running.stop()
    change_PT1000.stop()
    check_icon.stop()
    sleep(60)
    self.check_program_end()
    if steam == "ON":
        self.executor.button[5].push()
        sleep(2)
        steam = "OFF"


def running_mode_two_step(
    self,
    main_auto_step1,
    main_auto_step2,
    time0,
    time1,
    system_step1,
    system_step2,
    get_auto_recipes,
    system_heaters,
):
    steam = "OFF"
    system = system_step1
    # print("first_step", system, state_icon)
    time_check_icon = 120
    time_check_running = 300
    time_change_temp = 250
    time_check_steam = (60*10+20)
    close_door(self)
    self.executor.button[5].push()
    sleep(1)
    if (
        self.tester.device.model.name == "PYRO_STEAM_ASSIST"
        or self.tester.device.model.name == "STEAM_ASSIST"
    ) and get_auto_recipes[main_auto_step1]["Steam"] == "Y":
        steam = "ON"
        check_steam(self)
    if get_auto_recipes[main_auto_step1]["Preheat"] == "P":
        preheat_icon = [2, 1, 0, 2, -1, 0, 1]
        check_parameters_icon(self, main_auto_step1, preheat_icon, system_step1)
        sleep(5)
        check_preheat(self)
        change_temperature(self, get_auto_recipes[main_auto_step1]["Temp_proposed"])
        sleep(40)
        check_open(self)
        open_door(self)
        sleep(2)
        check_door(self)
        close_door(self)
        sleep(2)
        check_cooking_time(self, time0)
    else:
        if get_auto_recipes[main_auto_step1]["System"] == "MICROWAVE":
            preheat_icon = [2, 1, 0, 0, 0, 2, 1]
        else:
            preheat_icon = [2, 1, 0, 0, -1, 0, 1]
        check_parameters_icon(self, main_auto_step1, preheat_icon, system_step1)
        self.set_temp_PT1000(300)
        check_cooking_time(self, time0)
        # set_high_temperature(self)
        sleep(5)

    if get_auto_recipes[main_auto_step1]["System"] == "MICROWAVE":
        time_convert_second_step1 = coutdownHourAndMinute(time0, "00:00")
        state_icon = [2, 1, 0, 0, 0, 2, 1]
    else:
        time_convert_second_step1 = coutdownHourAndMinute(time0, "00:00") * 60
        state_icon = [2, 1, 0, 0, 2, 0, 1]

    if time_convert_second_step1 < (7 * 60):  # if time is smaller then 7 min
        time_check_icon = time_convert_second_step1 / 3
        time_check_running = time_convert_second_step1 / 3
    ############Threading call function ################################################
    check_icon = RepeatedTimer(
        time_check_icon,
        check_parameters_icon,
        self,
        main_auto_step1,
        state_icon,
        system,
    )
    check_icon.start()
    check_running = RepeatedTimer(
        time_check_running,
        check_parameters_running,
        self,
        system,
        get_auto_recipes[main_auto_step1]["Temp_proposed"],
        system_heaters,
    )
    check_running.start()
    change_PT1000 = RepeatedTimer(
        time_change_temp,
        regulate_temperature,
        self,
        get_auto_recipes[main_auto_step1]["Temp_proposed"],
    )
    change_PT1000.start()
    ################################step 1##############################################
    # time_convert_second_step1
    for clock_time in range(time_convert_second_step1):
        if clock_time == time_check_running * 2:
            check_running.stop()
        sleep(1)
    check_running.stop()
    check_icon.stop()
    system = system_step2
    # print("second step", system, state_icon)
    if get_auto_recipes[main_auto_step1]["System"] == "MICROWAVE":
        state_icon = [1, 2, 0, 0, 0, 2, 1]
    else:
        state_icon = [1, 2, 0, 0, 2, 0, 1]
    check_icon = RepeatedTimer(
        time_check_icon,
        check_parameters_icon,
        self,
        main_auto_step2,
        state_icon,
        system,
    )
    check_icon.start()
    check_running = RepeatedTimer(
        time_check_running,
        check_parameters_running,
        self,
        system,
        get_auto_recipes[main_auto_step2]["Temp_proposed"],
        system_heaters,
    )
    check_running.start()
    if get_auto_recipes[main_auto_step1]["System"] != "MICROWAVE":
        time_convert_second_step2 = coutdownHourAndMinute(time1, "00:00") * 60
    else:
        time_convert_second_step2 = coutdownHourAndMinute(time1, "00:00")
    ############################################# step 2  ###############################
    if time_convert_second_step2 < (7 * 60):
        time_check_icon = time_convert_second_step2 / 3
        time_check_running = time_convert_second_step2 / 3

    for clock_time in range(time_convert_second_step2):
        if clock_time == time_check_running * 2:
            check_running.stop()
        sleep(1)
    check_running.stop()
    change_PT1000.stop()
    check_icon.stop()
    sleep(60)
    self.check_program_end()
    if steam == "ON":
        self.executor.button[0].push(2)
        steam = "OFF"


class Oven_auto_recipes_multifunction(
    test_base_factory(dc.Model.MULTIFUNCTION, SET_BRAND)
):
    def test_00_recipes_default(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        sleep(3)
        self.buttonLongPress('T3')
        all_recipes = auto_recipes_PHASE_1(self)
        for index, main_auto in enumerate(all_recipes):

            if main_auto[-1] == "0":
                time1 = all_recipes[main_auto]["Time"]

            if all_recipes[main_auto]["Mark"] != "":
                check_recipes_name(self, all_recipes, main_auto)
                check_system(self, all_recipes[main_auto]["System"])
                Check_icon.preheat(self, all_recipes, main_auto)
                icon = self.executor.icon[23].grab()  # icon Kg
                if icon.state.name == "ON":
                    Meal_weight.proposed(self, all_recipes, main_auto)
                    Check_icon.weight(self, main_auto)
                    self.executor.encoder[0].push(2)
                    self.executor.encoder[0].rotate(-1)
                    Temperature_check.proposed(
                        self, main_auto, all_recipes[main_auto]["Temp_proposed"]
                    )
                    Check_icon.temperature(self, main_auto)
                    self.executor.encoder[0].push()
                else:
                    if all_recipes[main_auto]["System"] == "MICROWAVE":
                        Temperature_check.proposed(
                            self, main_auto, all_recipes[main_auto]["Power"]
                        )
                        Check_icon.power(self, main_auto)
                    else:
                        Temperature_check.proposed(
                            self, main_auto, all_recipes[main_auto]["Temp_proposed"]
                        )
                        Check_icon.temperature(self, main_auto)

            if all_recipes[main_auto]["Mark"] == "" and main_auto[-1] == "1":
                self.executor.encoder[0].push()
                icon = self.executor.icon[23].grab()  # icon kg
                time2 = all_recipes[main_auto]["Time"]
                time01 = addHourAndMinute(time1, time2)
                Time_check.proposed(self, main_auto, time01)

                if icon.state.name == "BLINKING_05":
                    self.executor.encoder[0].push()
                    self.executor.encoder[0].rotate(-1)
                    self.executor.encoder[0].push()
                    self.executor.encoder[0].rotate(1)
                else:
                    self.executor.encoder[0].push()
                    self.executor.encoder[0].rotate(1)

            elif all_recipes[main_auto]["Mark"] != "" and main_auto[-1] != "0":
                self.executor.encoder[0].push()
                icon = self.executor.icon[23].grab()  # icon kg
                time = all_recipes[main_auto]["Time"]
                Time_check.proposed(self, main_auto, time)
                if icon.state.name == "BLINKING_05":
                    self.executor.encoder[0].push()
                    self.executor.encoder[0].rotate(-1)
                    self.executor.encoder[0].push()
                    self.executor.encoder[0].rotate(1)
                else:
                    self.executor.encoder[0].push()
                    self.executor.encoder[0].rotate(1)

    def test_01_recipes_children(self):
        self.device_off()
        self.executor.button[1].push()
        sleep(3)
        self.executor.button[0].push()
        sleep(3)
        self.executor.button[2].push()
        sleep(3)
        self.buttonLongPress('T3')
        list_time = []
        all_recipes = auto_recipes_PHASE_1(self)
        for index, main_auto in enumerate(all_recipes):
            if all_recipes[main_auto]["Mark"] != "":
                if index != 0:
                    self.executor.encoder[0].rotate(1)
                    check_recipes_name(self, all_recipes, main_auto)
                    list_time.clear()
                Quantity = all_recipes[main_auto]["Quantity"]
                time0 = all_recipes[main_auto]["Time"]

            if all_recipes[main_auto]["Mark"] == "" and main_auto[-1] == "1":
                time1 = all_recipes[main_auto]["Time"]
                addtimeFirst = addHourAndMinute(time0, time1)
                list_time.append(addtimeFirst)

            if all_recipes[main_auto]["Mark"] == "" and main_auto[-1] != "1":

                if all_recipes[main_auto]["Quantity"] != "":
                    time_even = all_recipes[main_auto]["Time"]
                    Quantity1 = all_recipes[main_auto]["Quantity"]
                    Temp = all_recipes[main_auto]["Temp_proposed"]
                    System = all_recipes[main_auto]["System"]
                else:
                    time_odd = all_recipes[main_auto]["Time"]
                    addTime = addHourAndMinute(time_even, time_odd)
                    list_time.append(addTime)
                    time_diff = coutdownHourAndMinute(list_time[-1], list_time[-2])
                    diff_Quantity = int((float(Quantity1) - float(Quantity)) * 10)
                    addTimeDiff = total_time(time_diff, diff_Quantity, list_time[-2])
                    self.executor.encoder[0].push()

                    for quantity_step in range(int(diff_Quantity)):

                        quantity_add = "{:.2f}".format(
                            float(Quantity) + (quantity_step / 10)
                        )
                        Meal_weight.add_quantity(self, str(quantity_add))
                        Time_check.add_time(self, addTimeDiff[quantity_step])
                        self.executor.encoder[0].rotate(1)

                    Quantity = Quantity1
                    Meal_weight.add_quantity(self, Quantity)
                    Time_check.add_time(self, list_time[-1])
                    self.executor.encoder[0].push()
                    if all_recipes[main_auto]["System"] == "MICROWAVE":
                        Temperature_check.Power(self, main_auto, "Power")
                    else:
                        Temperature_check.proposed(self, main_auto, Temp)
                    self.executor.encoder[0].rotate(-1)
                    self.executor.encoder[0].push()
                    check_system(self, System)

    def test_02_recipes_default_running_mode(self):
        self.device_off()
        self.executor.button[2].push()
        sleep(3)
        self.buttonLongPress('T3')
        rotateEncoder = 0
        all_recipes = auto_recipes_PHASE_1(self)
        system_heaters = digital_box_heaters_PHASE_1(self)

        for index, main_auto in enumerate(all_recipes):
            if all_recipes[main_auto]["Mark"] != "":
                check_recipes_name(self, all_recipes, main_auto)
                main_auto0 = main_auto
                # self.executor.encoder[0].rotate(1)
            if main_auto[-1] == "0":
                time1 = all_recipes[main_auto]["Time"]
                system1 = all_recipes[main_auto]["System"]

            elif all_recipes[main_auto]["Mark"] != "" and main_auto[-1] != "0":
                rotateEncoder += 1
                time = all_recipes[main_auto]["Time"]
                system = all_recipes[main_auto]["System"]
                # print(all_recipes[main_auto]["Mark"],"step1", main_auto, "time", time, system, "system")
                
                running_mode_one_step(
                    self,
                    main_auto,
                    time,
                    system,
                    all_recipes,
                    system_heaters,
                )
                
            elif all_recipes[main_auto]["Mark"] == "" and main_auto[-1] == "1":
                rotateEncoder += 1
                time2 = all_recipes[main_auto]["Time"]
                system2 = all_recipes[main_auto]["System"]
                main_auto1 = main_auto
                """
                print(
                    all_recipes[main_auto]["Mark"],
                    "step2-->",
                    "auto_name0",
                    main_auto0,
                    "auto_name1",
                    main_auto1,
                    "time2",
                    time2,
                    "time1",
                    time1,
                    "system1",
                    system1,
                    "system2",
                    system2,
                )
                """
                if time2 == "00:00":
                    
                    running_mode_one_step(
                        self,
                        main_auto,
                        time1,
                        system1,
                        all_recipes,
                        system_heaters,
                    )
                    
                
                else:
                    running_mode_two_step(
                        self,
                        main_auto0,
                        main_auto1,
                        time1,
                        time2,
                        system1,
                        system2,
                        all_recipes,
                        system_heaters,
                    )
                
            self.executor.button[5].push()
            self.executor.button[0].push(2)
            sleep(3)
            self.device_off()
            self.executor.button[2].push()
            sleep(3)
            self.buttonLongPress('T3')
            self.executor.encoder[0].rotate(rotateEncoder)
            sleep(2)
    

class Oven_auto_recipes_pyro(test_base_factory(dc.Model.PYRO, SET_BRAND)):
    def test_00_recipes_default(self):
        Oven_auto_recipes_multifunction.test_00_recipes_default(self)

    def test_01_recipes_children(self):
        Oven_auto_recipes_multifunction.test_01_recipes_children(self)

    def test_02_recipes_default_running_mode(self):
        Oven_auto_recipes_multifunction.test_02_recipes_default_running_mode(self)


class Oven_auto_recipes_pyro_steam_assist(
    test_base_factory(dc.Model.PYRO_STEAM_ASSIST, SET_BRAND)
):
    def test_00_recipes_default(self):
        Oven_auto_recipes_multifunction.test_00_recipes_default(self)

    def test_01_recipes_children(self):
        Oven_auto_recipes_multifunction.test_01_recipes_children(self)

    def test_02_recipes_default_running_mode(self):
        Oven_auto_recipes_multifunction.test_02_recipes_default_running_mode(self)


class Oven_auto_recipes_steam_assist(
    test_base_factory(dc.Model.STEAM_ASSIST, SET_BRAND)
):
    def test_00_recipes_default(self):
        Oven_auto_recipes_multifunction.test_00_recipes_default(self)

    def test_01_recipes_children(self):
        Oven_auto_recipes_multifunction.test_01_recipes_children(self)

    def test_02_recipes_default_running_mode(self):
        Oven_auto_recipes_multifunction.test_02_recipes_default_running_mode(self)