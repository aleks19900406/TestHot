import os
import gc
import faulthandler
from tester import DeviceFamily, DEVICE_CLASS_COLLECTION, Tester, Executor
from bio21.data import DATA_ROOT, SELECT_EXECUTOR,PIZZA_OVEN
from tester.helpers.reader.led_reader import ReaderError
from tester.helpers.reader.text_comparator import TextComparator
from tester.helpers.unittest_addons import (
    DeviceTestCase,
    numpy_array2html_image,
    LedDisplayBase,
    MatrixDisplay,
)
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
import xlrd
from time import sleep
from lib.helpers import MY_LOOKUP_TABLE
from lib.stall_guard import StallGuardMixin
from lib.das_takeover import ensure_dut_service, patch_tester, traced_set_up

patch_tester()
from threading import Timer
from random import randint

try:
    faulthandler.enable()
except Exception:
    pass

df = DeviceFamily.BIO21
dc = DEVICE_CLASS_COLLECTION[df]
# dt = dc.Type.IconLedPlus
# dm = dc.Model.MULTIFUNCTION
# b = dc.Brand.DEFAULT
DEFAULT_TEXT_COMPARATOR = TextComparator({}, {})
DIGITAL_BOX_PATH = os.path.join(DATA_ROOT, "digital_box")
programs_G650 = {'pro':0,
            'auto':1,
            'prog':2,
            'other':3,
            'settings':4}

class RepeatedTimer(object):
    def __init__(self, interval, function, *args, **kwargs):
        self._timer = None
        self.interval = interval
        self.function = function
        self.args = args
        self.kwargs = kwargs
        self.is_running = False
        self.start()

    def _run(self):
        self.is_running = False
        self.start()
        self.function(*self.args, **self.kwargs)

    def start(self):
        if not self.is_running:
            self._timer = Timer(self.interval, self._run)
            self._timer.start()
            self.is_running = True

    def stop(self):
        self._timer.cancel()
        self._timer.join()
        self.is_running = False


def test_base_factory(
    type: dc.Type,
    model: dc.Model,
    brand: dc.Brand,
):
    TestCaseBase = DeviceTestCase[df, (type, model, brand)]

    class TestBaseBio21(StallGuardMixin, TestCaseBase):
        tester: Tester

        def _stall_reset_device(self):
            if "G650" in self.__class__.__module__:
                self.device_off_G650()
            else:
                self.device_off()

        @classmethod
        def setUpClass(cls):
            ensure_dut_service(os.environ.get("TEST_DEV", "127.0.0.1"))
            traced_set_up(super().setUpClass)
            cls.t = cls.tester
            cls.executor = cls.tester.executor
            cls.executor_name = cls.tester.executor.primary.name
            if SELECT_EXECUTOR == 0:
                cls.tester.executor.primary = Executor.DEVICE
            else:
                cls.tester.executor.primary = Executor.UIM
            cls.tester.das.digital_out[1] = 1  # door close
            if PIZZA_OVEN == 1:
                cls.tester.das.main = 0
                sleep(3)
                cls.tester.das.main = 1
                sleep(5)
                cls.executor.button[2].push()
                sleep(0.2)
                cls.executor.button[1].push()
                sleep(0.2)  
                cls.executor.button[0].push()
                sleep(0.2)
                cls.tester.das.digital_out[3,5] = 1
                sleep(5)
                cls.tester.das.digital_out[3,5] = 0
                icon_pizza = cls.executor.icon[9].grab()
                if icon_pizza.state.name != 'ON':
                    cls.executor.button[2].push()
                sleep(0.2)
                cls.executor.encoder[0].push()

        def tearDown(self):
            # test results keep references to images; free what is unreachable after every test
            try:
                super().tearDown()
            finally:
                gc.collect()

        def compare_text(
            self,
            text_name,
            im_read,
            documentation_read,
            program_name="",
            temp_unit="",
            report_create=0,
        ):
            SYMBOL = report_create * "-"
            read_failed = False
            read_detail = ""
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {documentation_read} {temp_unit} {program_name}{SYMBOL}"
            ):  # check text
                try:
                    self.assertTextOnDisplay(
                        im_read,
                        documentation_read,
                        DEFAULT_TEXT_COMPARATOR,
                        MY_LOOKUP_TABLE,
                    )
                except ReaderError as ex:
                    read_failed = True
                    read_detail = str(ex)
                    if isinstance(im_read, MatrixDisplay):
                        im = im_read
                    elif isinstance(im_read, LedDisplayBase):
                        im = im_read.image
                    else:
                        raise TypeError("Invalid display type")
                    self.fail(str(ex) + "\n" + numpy_array2html_image(im))
                except self.failureException as ex:
                    # TEXT MISMATCH from assertTextOnDisplay is not a ReaderError
                    read_failed = True
                    read_detail = str(ex)
                    raise
            # outside subTest, it would swallow the exception
            self._count_ocr_read(read_failed, f"{text_name} {documentation_read}", read_detail, im_read)

        def compare_icons(
            self,
            text_name,
            icon_read,
            documentation_read,
            program_name="",
            report_create=0,
        ):
            SYMBOL = report_create * "-"
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {program_name}{SYMBOL}"
            ):  # check text
                self.assertEqual(
                    icon_read,
                    documentation_read,
                )

        def subAssertListEqual(self, list1, list2, msg=None):
            with self.subTest(msg=msg):
                self.assertListEqual(list1, list2)

        def compare_list(
            self,
            text_name,
            icon_read,
            documentation_read,
            program_name=None,
            report_create=0,
        ):
            SYMBOL = report_create * "-"
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {program_name}{SYMBOL}"
            ):  # check text
                self.assertListEqual(
                    icon_read,
                    documentation_read,
                )
                
        def compare_string(
            self,
            text_name,
            icon_read,
            documentation_read,
            program_name=None,
            report_create=0,
        ):
            SYMBOL = report_create * "-"
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {program_name}{SYMBOL}"
            ):  # check text
                self.assertEqual(
                    icon_read,
                    documentation_read,
                )

        def true_icon(
            self, text_name, icon_read, documentation_read="", report_create=0
        ):
            SYMBOL = report_create * "-"

            with self.subTest(
                msg=f"{SYMBOL}{text_name} {documentation_read} {SYMBOL}"
            ):  # check text
                self.assertTrue(
                    icon_read,
                )

        def false_icon(
            self, text_name, icon_read, documentation_read="", report_create=0
        ):
            SYMBOL = report_create * "-"

            with self.subTest(
                msg=f"{SYMBOL}{text_name} {documentation_read} {SYMBOL}"
            ):  # check text
                self.assertFalse(
                    icon_read,
                )

        def compare_system_heater(
            self,
            text_name,
            digital_in,
            documentation_state,
            heater_state=None,
            report_create=0,
        ):
            SYMBOL = report_create * "-"
            with self.subTest(
                msg=f"{SYMBOL}{text_name} {heater_state}{SYMBOL}"
            ):  # check text
                self.assertEqual(
                    digital_in,
                    documentation_state,
                )

        def text_name(self, text_name, report_create=0):
            SYMBOL = report_create * "-"

            with self.subTest(msg=f"{SYMBOL}{text_name} {SYMBOL}"):  # check text
                self.assertTrue(
                    "ON",
                )

        def grab_display(self, number, text, parameter_temp):
            im = self.executor.display[number].grab()

            self.compare_text(
                text,
                im,
                parameter_temp,
            )

        def check_icons(self, number, name=str, state=list):
            groop_icons = self.tester.device.icon[number].grab()
            icons = [
                groop_icons[i].brightness_level for i in sorted(map(int, groop_icons))
            ]
            self.compare_icons(
                name,
                icons,
                state,
                state,
            )

        def check_icon(self, number, name=str, state=str):
            # select number
            # type name report
            # select icon state (OFF,,HALF_ON,ON,BLINKING_1)
            icon = self.executor.icon[number].grab()
            self.compare_icons(
                name,
                icon.state.name,
                state,
                state,
            )
        
        def random_parameter(self):
            random_program = randint(-3, 3)
            random_system = randint(-11, 11)
            random_temp = randint(-10, 20)
            random_time = randint(8, 20)
            return random_program, random_system, random_temp, random_time
        ############################# BBT/automatic test function ########################################
        def door_lock(self):
            self.tester.das.main = 0
            sleep(3)
            self.tester.das.main = 1
            sleep(3)
            self.tester.das.digital_out[1] = 1
            #print("!!!door close!!!")
            for _ in range(10):
                if self.tester.das.digital_in[10] == True:
                    #print("!!!pyro lock door!!!")
                    sleep(2)
                    self.tester.das.digital_out[0] = 1
                    sleep(2)
                    self.tester.das.digital_out[0] = 0
                    break
                sleep(1)

        def device_off(self):
            # turn off device
            # device stay in standby mode
            
            self.tester.das.main = 0
            sleep(2)
            self.tester.das.main = 1
            self.set_temp_PT1000(50)
            self.tester.das.digital_out[0] = 0
            self.tester.das.digital_out[1] = 1
            self.tester.das.digital_out[2] = 0
            sleep(5)
            if self.tester.device.type_str == "IconLedPyro":
                # print("!!!zaklep vrat!!!loc")
                self.tester.das.digital_out[1] = 1
                for _ in range(10):
                    #print(self.tester.das.digital_in[0:5])
                    if self.tester.das.digital_in[4] == True:
                        #print("!!!pyro lock door!!!")
                        self.tester.das.digital_out[0] = 1
                        sleep(2)
                        self.tester.das.digital_out[0] = 0
                        break
                sleep(1)
            else:
                self.tester.das.digital_out[1] = 1  # door close
                self.tester.device.encoder[0].push(5)
                #print("###############",self.tester.device.model.name)
                if (
                    self.tester.device.model.name == "PYRO"
                    or self.tester.device.model.name == "PYRO_STEAM_ASSIST"
                ):
                    #print('pyro lock')
                    #print(self.tester.das.digital_in[0:10])
                    for _ in range(10):
                        if self.tester.das.digital_in[10] == True:
                            sleep(2)
                            self.tester.das.digital_out[0] = 1
                            sleep(2)
                            self.tester.das.digital_out[0] = 0
                            break
                        sleep(1)
                else:
                    sleep(1)
                self.tester.device.button[1].push()
                sleep(4)
                Unfil = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
                if Unfil =='UnFil':
                    self.tester.device.encoder[0].push(1)
                    sleep(70)
                self.tester.device.button[0].push()
                sleep(3)

        def display_1_set_temperature(self, set_value:str):
            # input the temperature which you want to set
            # device set desired temperature
            im = self.tester.device.display[1].grab()
            display_digit = im.read_text(MY_LOOKUP_TABLE)
            read_time = im.read_text(MY_LOOKUP_TABLE).replace(" ", "")
            temp_diff = int(set_value) - int(int(read_time))
            if SELECT_EXECUTOR == 1:  # UIM
                pass
                # todo

            if display_digit[4] == "5":
                if abs(temp_diff) >= 25:
                    if temp_diff >= 0:
                        self.tester.device.encoder[0].rotate(5)
                        rotate = ((int(set_value) - int(int(read_time))) - 25) / 10
                        self.tester.device.encoder[0].rotate(int(rotate))
                        if (set_value[len(set_value) - 1]) == "5":
                            sleep(1)
                            self.tester.device.encoder[0].rotate(1)
                    else:
                        self.tester.device.encoder[0].rotate(-5)
                        rotate = ((int(set_value) - int(int(read_time))) + 25) / 10
                        self.tester.device.encoder[0].rotate(int(rotate))
                        if (set_value[len(set_value) - 1]) == "5":
                            sleep(1)
                            self.tester.device.encoder[0].rotate(-1)
                else:
                    rotate = temp_diff / 5
                    self.tester.device.encoder[0].rotate(int(rotate))
            else:
                if abs(temp_diff) >= 30:
                    if temp_diff >= 0:
                        self.tester.device.encoder[0].rotate(6)
                        rotate = ((int(set_value) - int(int(read_time))) - 30) / 10
                        self.tester.device.encoder[0].rotate(int(rotate))
                        if (set_value[len(set_value) - 1]) == "5":
                            sleep(1)
                            self.tester.device.encoder[0].rotate(1)
                    elif temp_diff < 0:
                        self.tester.device.encoder[0].rotate(-6)
                        rotate = ((int(set_value) - int(int(read_time))) + 30) / 10
                        self.tester.device.encoder[0].rotate(int(rotate))
                        if (set_value[len(set_value) - 1]) == "5":
                            sleep(1)
                            self.tester.device.encoder[0].rotate(-1)
                else:
                    rotate = temp_diff / 5
                    self.tester.device.encoder[0].rotate(int(rotate))

        def convert_weight(self, doc_weight):
            list1 = []
            list1[:0] = doc_weight.strip()
            if len(list1) != 5:
                list1.insert(0, " ")
            weight = "".join([str(elem) for elem in list1])
            return weight

        def convert_level_intensity(self, doc_level):
            # add space where is needed in display_1 level intensity
            list1 = []
            list1[:0] = doc_level.strip()
            if len(list1) == 1:
                list1.insert(0, " ")
                list1.insert(2, " ")
                list1.insert(3, " ")
                list1.insert(4, " ")
            elif len(list1) == 2:
                list1.insert(0, " ")
                list1.insert(2, " ")
                list1.insert(4, " ")
            else:
                list1.insert(0, " ")
                list1.insert(2, " ")
            level = "".join([str(elem) for elem in list1])
            return level

        def convert_readed_temperature(self, doc_temperature):
            # add space where is needed in display_1
            list1 = []
            list1[:0] = doc_temperature.strip()
            if len(list1) == 4:
                list1.insert(2, " ")
            elif len(list1) == 2:
                list1.insert(0, " ")
                list1.insert(1, " ")
                list1.insert(2, " ")
            else:
                list1.insert(0, " ")
                list1.insert(2, " ")
            temperature = "".join([str(elem) for elem in list1])
            return temperature

        def convert_meat_probe_temp(self, doc_temperature):
            # add space where is needed in display_0
            list1 = []
            list1[:0] = doc_temperature.strip()
            list1.insert(0, " ")
            list1.insert(2, " ")
            list1.insert(4, " ")
            temperature = "".join([str(elem) for elem in list1])
            return temperature

        def convert_display_0(self, text):
            # add space between text
            list1 = []
            list1[:0] = str(text.strip())
            if text == "End":
                list1.insert(0, " ")
            if list1[2] != ":":
                list1.insert(2, " ")
            if text == "UoL":
                list1.insert(4, " ")
            convert_text = "".join([str(elem) for elem in list1])
            return convert_text

        def default_digital_box(self):
            self.tester.das.digital_out[1] = 0  # door
            self.tester.das.digital_out[2] = 0  # fix temp set(high)
            self.tester.das.digital_out[3] = 1  # fix temp set(low)
            self.set_temp_PT1000(50)

        def check_heaters_ON(self, system_heaters, main_auto):
            heaterON = str(system_heaters[main_auto]["heatersON"])
            heaterON = heaterON.replace(".", ",")
            heaterON = list(heaterON.split(","))
            if heaterON != [""]:
                heaterON = list(map(int, heaterON))
                heaterON_doc = [True for i in range(len(heaterON))]
                heaterON_read = self.tester.das.digital_in[heaterON]
                if len(heaterON) > 1:
                    self.compare_system_heater(
                        f"test_heaters_ON {main_auto}",
                        heaterON_read,
                        heaterON_doc,
                        heaterON,
                    )
                else:
                    self.compare_system_heater(
                        f"test_heaters_ON {main_auto}",
                        [heaterON_read],
                        heaterON_doc,
                        heaterON,
                    )

        def check_heaters_OFF(self, system_heaters, main_auto):
            heaterOFF = str(system_heaters[main_auto]["heatersOFF"])
            heaterOFF = heaterOFF.replace(".", ",")
            heaterOFF = list(heaterOFF.split(","))
            if heaterOFF != [""]:
                heaterOFF = list(map(int, heaterOFF))
                heaterOFF_doc = [False for i in range(len(heaterOFF))]
                heaterOFF_read = self.tester.das.digital_in[heaterOFF]
                if len(heaterOFF) > 1:
                    self.compare_system_heater(
                    f"test_heaters_OFF {main_auto}",
                    heaterOFF_read,
                    heaterOFF_doc,
                    heaterOFF,
                )
                else:
                    self.compare_system_heater(
                        f"test_heaters_OFF {main_auto}",
                        [heaterOFF_read],
                        heaterOFF_doc,
                        heaterOFF,
                    )

        def check_system(self, main_auto):
            system_name = self.executor.icon[0].grab().system.name
            self.compare_icons(
                "System heaters",
                system_name,
                main_auto,
                main_auto,
            )

        def set_temp_PT1000(self, temp: int):
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "PT1000_table", "txt"
            )
            PT1000_file = open(file_path)
            dict_temp = {}
            for line in PT1000_file:
                value, key = line.split()
                dict_temp[float(key)] = value
            res = (
                dict_temp.get(temp)
                or dict_temp[min(dict_temp.keys(), key=lambda key: abs(key - temp))]
            )
            #self.tester.das.digital_pot[0] = int(res)
            self.tester.das.digital_pot[[1,0]] =  int(res)

        def set_temp_meat_probe(self, temp: int):
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "Meat_probe_table", "txt"
            )
            Meat_probe_file = open(file_path)
            dict_temp = {}
            for line in Meat_probe_file:
                value, key = line.split()
                dict_temp[float(key)] = value
            res = (
                dict_temp.get(temp)
                or dict_temp[min(dict_temp.keys(), key=lambda key: abs(key - temp))]
            )
            #self.tester.das.digital_pot[1:6] = int(res)
            #self.tester.das.digital_pot[[1,1,2,3,4,5]] =  int(res)
            self.tester.das.digital_pot[[2,0]] =  int(res)

        def read_text_state_ON(self, display):
            list = []
            for index in range(5):
                list.insert(index, " ")
                for state in display.state[index]:
                    if state.name == "ON":
                        list.pop(index)
                        list.insert(index, display.read_text(MY_LOOKUP_TABLE)[index])
                        break
            read_text = "".join(map(str, list))
            return read_text

        def read_text_select_state(self, display, state):
            list = []
            for digit_display in range(5):
                list.insert(digit_display, " ")
                for first_value in range(0, len(display.state[digit_display])):
                    if display.state[digit_display][first_value].name == state:
                        list.pop(digit_display)
                        list.insert(
                            digit_display,
                            display.read_text(MY_LOOKUP_TABLE)[digit_display],
                        )
                        break
            listToStr = "".join(map(str, list))
            return listToStr

        def check_program_end(self):
            for find_end in range(20):
                im = self.executor.display[0].grab()
                sleep(1)
                if im.read_text(MY_LOOKUP_TABLE) == " E nd":
                    self.compare_text(
                        "Program finish ",
                        im,
                        " E nd",
                    )
                    break
                elif im.read_text(MY_LOOKUP_TABLE) != " E nd" and find_end >= 19:
                    im = self.executor.display[0].grab()
                    self.compare_text(
                        f"Program not finish {im.read_text(MY_LOOKUP_TABLE)}",
                        im,
                        "E nd",
                    )
                    break
                

        def setpoint_set(self, temp):
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "Pyro_setpoint_pot", "txt"
            )
            a_file = open(file_path)
            dict_temp = {}
            for line in a_file:
                value, key = line.split()
                dict_temp[float(key)] = value
            res = (
                dict_temp.get(temp)
                or dict_temp[min(dict_temp.keys(), key=lambda key: abs(key - temp))]
            )
            self.tester.das.digital_pot[1] = int(res)

        def select_system(self, program_name):
            file_path = file_by_tag_and_extension(
                DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
            )
            wb = xlrd.open_workbook(file_path)
            ws = wb.sheet_by_index(sheet_by_tag(wb, "Pyro_heaters"))
            get_system = tabular_sheet_to_dict(ws)
            DIGITAL_ON = get_system[program_name]["digital_out_ON"].replace(",", "")
            DIGITAL_OFF = get_system[program_name]["digital_out_OFF"].replace(",", "")
            list_digital_on = []
            list_digital_on[:0] = DIGITAL_ON
            list_digital_off = []
            list_digital_off[:0] = DIGITAL_OFF

            for digital_on in list_digital_on:
                self.tester.das.digital_out[int(digital_on)] = 1
            for digital_off in list_digital_off:
                self.tester.das.digital_out[int(digital_off)] = 0

        def open_door(self):
            self.tester.das.digital_out[1] = 1
            sleep(4)
            self.tester.das.digital_out[1] = 0

        def close_door(self):
            self.tester.das.digital_out[1] = 0
            sleep(4)
            self.tester.das.digital_out[1] = 1

        def mute_sound(self):
            self.executor.button[3].push(1, 5)
            sleep(3)
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
            self.executor.encoder[0].rotate(-3)
            self.executor.encoder[0].push(1)
            self.executor.button[0].push()
        
        def mute_sound_enhancement(self):
            self.buttonLongPress('T4')
            self.executor.encoder[0].rotate(1)
            self.executor.encoder[0].push(1)
            self.executor.encoder[0].rotate(-3)
            self.executor.encoder[0].push(1)
            self.executor.button[0].push()
        
        def get_corrected_phase(self):
            # return model phase
            # return int type
            PHASE = 0
            for INDEX, model in enumerate(self.tester.device.Model):
                if self.tester.device.model_str == model.name and INDEX <= 3:
                    PHASE = 1
                    break
                elif self.tester.device.model_str == model.name and INDEX > 3:
                    PHASE = 2
                    break
            if PHASE == 0:
                print("phase is not corrected")
            else:
                return PHASE

        def check_steam_empty(self,settings_menu):
            self.buttonLongPress("T4")
            sleep(3)
            settings_table = settings_menu(self)
            for index, settings_text in enumerate(settings_table):
                if settings_table[settings_text]["Text"] == "UnFil":
                    self.executor.encoder[0].push(1)
                    self.executor.encoder[0].rotate(1)
                    self.executor.encoder[0].push(1)
                    break
                self.executor.encoder[0].rotate(1)
            sleep(5)
            im = self.executor.display[0].grab()
            self.compare_text(
                "Empty the tank",
                im,
                self.convert_display_0(settings_table[settings_text]["Text"]),
            )
            icon = self.executor.icon[16].grab()  # icon steam
            self.compare_icons("Steam icon", icon.state.name, "ON")
            sleep(60)
            
        def settings_enter(self):
            self.executor.button[3].push()
            sleep(3)
            self.buttonLongPress("T4")
        
        def enter_step_bake(self):
            self.executor.button[1].push()
            sleep(3)
            self.buttonLongPress("T2")    
        
        def enter_auto_recipes(self):
            self.executor.button[2].push()
            sleep(3)
            self.buttonLongPress("T3")    
            
    #################################### G650 FUNCTION ######################################
        def device_off_G650(self):
            # turn off device
            # device stay in standby mode
            self.tester.das.main = 0
            sleep(2)
            self.tester.das.main = 1
            self.set_temp_PT1000(50)
            self.tester.das.digital_out[0] = 0
            self.tester.das.digital_out[1] = 1
            self.tester.das.digital_out[2] = 0
            sleep(5)
            self.tester.device.button[6].push(2)
            self.tester.device.button[7].push(4)
            #print("###############",self.tester.device.model.name)
            if (
                self.tester.device.model.name == "PYRO"
                or self.tester.device.model.name == "PYRO_STEAM_ASSIST"
            ):
                #print('pyro lock')
                #print(self.tester.das.digital_in[0:10])
                for _ in range(10):
                    if self.tester.das.digital_in[10] == True:
                        sleep(2)
                        self.tester.das.digital_out[0] = 1
                        sleep(2)
                        self.tester.das.digital_out[0] = 0
                        break
                    sleep(1)
        
        def set_program(self,name):
            self.tester.device.button[0].push(1)
            sleep(3)
            Unfil = self.tester.device.display[0].grab().read_text(MY_LOOKUP_TABLE).replace(" ","")
            if Unfil =='UnFil':
                self.tester.device.button[2].push(1)
            self.tester.device.button[2].push(programs_G650[name])
            sleep(3)
        
        def mute_sound_G650(self):
            self.set_program('settings')
            self.tester.device.button[7].push(1)
            self.tester.device.button[9].push(3)
            self.tester.device.button[0].push(1)
            sleep(2)
        
        def sound_ON_G650(self):
            self.set_program('settings')
            self.tester.device.button[7].push(1)
            self.tester.device.button[11].push(3)
            self.tester.device.button[0].push(1)
            sleep(2)
            
        def meat_probe_activate(self):
            self.tester.das.digital_out[2] = 0  # food probe switch
            self.tester.das.digital_out[1] = 1  # DOOR switch
            sleep(1)
            self.tester.das.digital_out[1] = 0   # DOOR switch
            sleep(1)
            self.tester.das.digital_out[2] = 1  # food probe switchS
            sleep(3)
            self.tester.das.digital_out[1] = 1   # DOOR switch
    
        def display_1_set_temperature_G650(self, set_value:str):
            # input the temperature which you want to set
            # device set desired temperature
            im = self.tester.device.display[1].grab()
            display_digit = im.read_text(MY_LOOKUP_TABLE)
            read_time = im.read_text(MY_LOOKUP_TABLE).replace(" ", "")
            temp_diff = int(set_value) - int(int(read_time))
            if SELECT_EXECUTOR == 1:  # UIM
                pass
                # todo
            if temp_diff >= 0:
                rotate = ((int(set_value) - int(int(read_time)))) / 5
                self.tester.device.button[11].push(int(rotate))
            
            else:
                rotate = ((int(set_value) - int(int(read_time)))) / 5
                self.tester.device.button[9].push(abs(int(rotate)))
        
        def buttonLongPress(self,name=''):
            if int(name.replace("T","")) != 6:
                self.tester.das.digital_out[int(name.replace("T",""))+2] = 1
                sleep(6)
                self.tester.das.digital_out[int(name.replace("T",""))+2] = 0
                sleep(1)
            else:
                self.tester.das.digital_out[int(name.replace("T",""))+1] = 1
                sleep(6)
                self.tester.das.digital_out[int(name.replace("T",""))+1] = 0
                sleep(1)
        
        def factory_reset(self):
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
              
    return TestBaseBio21