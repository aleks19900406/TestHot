import re
from time import sleep
from lib.helpers import type_excel_convert, MY_LOOKUP_TABLE
from bio21 import dc
from time import time
SPLIT_CHARACTER = ","

class AllCommandHusa:
    def meatProbe(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_meat_probe(temp)
                    sleep(int(float(delay)))
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_meat_probe(temp)
                    sleep(int(float(delay)))
        else:
            self.set_temp_meat_probe(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def PT1000(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_up", self.tester.device.info.pt1000)
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_down", self.tester.device.info.pt1000)
        else:
            self.set_temp_PT1000(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def python_code(self, code=""):
        m = re.compile(r"assert[A-Z][a-zA-Z0-9].*")
        dct = {
            f: getattr(self, f)
            for f in dir(self)
            if callable(getattr(self, f)) and m.match(f)
        }
        dct.update({"tester": self._t, "executor": self.ex})
        cc = compile(code, "excel", "exec")
        exec(cc, None, dct)

    def button(self, name=None, repeat=1, hold=0):
        # name --> put the buttom name (T1-T33)
        # repeat --> how many button push to repeat
        # hold --> how long do you want to hold the button

        self.ex.button[name.strip()].push(int(repeat), float(hold))

    def reset(self):
        # device turn off and on
        self.device_off()

    def delay(self, second=None, hour=None):
        # second --> type how many second do you want to wait
        sleep(float(second))

    def displayGrab(self, number=None):
        # type which display do you want to grab
        sleep(0.5)
        self.display_number = int(number)
        self.disp = self.display(select_display=int(number))

    def iconGrab(self, number=None):
        # type witch icon do you want to grab
        self.ic = self.icon(select_icon=int(number))

    def compareText(self, expected=None, text=None):
        # expected --> type what do you expect to be on the screen
        # text --> type the text what are you testing
        try:
            if expected.strip() == 'empty':
                self.compare_string(text,self.disp.read_text(MY_LOOKUP_TABLE).replace(" ",""),'')
            else:
                self.compare_string(text,self.disp.read_text(MY_LOOKUP_TABLE).replace(" ",""),str(int(expected)))
            
        except ValueError:
            self.compare_string(text,self.disp.read_text(MY_LOOKUP_TABLE).replace(" ",""),str(expected))
        
        except AttributeError:
            self.compare_string(text,self.disp.read_text(MY_LOOKUP_TABLE).replace(" ",""),str(int(expected)))
       
            
    def compareIcon(self, expected=None, text=None):
        # expected --> type which brightness level must be icon(0,1,2,-1)
        # text --> type the text what are you testing
        if expected == "off":
            expected = 0
        if expected == "on":
            expected = 2
        if expected == "blink":
            expected = -1
        if expected == "halfOn":
            expected = 1
        self.compare_icons(text, self.ic.brightness_level, int(expected))

    def compareIcons(self, expected=None, text=None):
        # expected --> type which brightness level must be group icons(0,1,2,-1)
        # text --> type the text what are you testing
        icons = [self.ic[str(i)].brightness_level for i in sorted(map(int, self.ic))]
        convert_to_list = list(expected.split(SPLIT_CHARACTER))
        excel_icons = list(map(int, convert_to_list))
        self.compare_icons(text, icons, excel_icons)

    def digital_in(self, number=None, state=None, text=None):
        # number--> type which digital in you want to check
        # state--> type what state do you expected
        # text --> type the text what are you testing
        try:
            numbers, states = type_excel_convert(self, str(int(float(number))), str(int(float(state))))
            read_digital_in = self.tester.das.digital_in[numbers]
            self.compare_icons(text, [read_digital_in], states)
        except ValueError:
            numbers, states = type_excel_convert(self, number, state)
            read_digital_in = self.tester.das.digital_in[numbers]
            self.compare_icons(text, read_digital_in, states)

    def digital_out(self, number=None, state=None):
        # number--> type which digital out do you want to change
        # state--> type what state do you want to be
        numbers, states = type_excel_convert(self, number, state)
        self.tester.das.digital_out[(*numbers,)] = states

    def analog_out(self, number=None, value=None):
        # number--> type which analog out do you want to change
        # state--> type what state do you want to be (0-64000)
        numbers, values = type_excel_convert(self, number, value)
        self.tester.das.analog_out[(*numbers,)] = values

    def digital_box(self, state=None):
        # state type 0 or 1 to turn of or on the digital box
        self.tester.das.main = int(state)
        sleep(2)
        if int(state) == 1:
            self.tester.device.disconnect()
            self.tester.device.connect()
            sleep(3)

    def end(self):
        pass
    
    def loop(self,repeat = 1):
        pass
    
    def stop(self):
        pass
    
    def setModel_PB(self,modelName):
        self.select_model(str(modelName).upper())
    
    def setModel_LB(self,modelName):
        self.select_model_LB(str(modelName).upper())
        
    def doorLock(self):
        self.door_lock()
    
    def heaterON(self,name):
        all_system,heaters_name = self.digital_box_heaters(self.get_PB_model())
        self.check_heaters_ON(all_system,name)
    
    def heaterOFF(self,name):
        all_system,heaters_name = self.digital_box_heaters(self.get_PB_model())
        self.check_heaters_OFF(all_system,name)
    
    def find(self,number,expected,text):
        for repeat in range(20):
            self.displayGrab(number)
            #print(self.disp.read_text(MY_LOOKUP_TABLE).replace(" ",""),expected)
            if self.disp.read_text(MY_LOOKUP_TABLE).replace(" ","") == str(expected):
                self.compareText(expected,text)
                break
            if repeat == 19:
                self.compareText(expected,text)    

class AllCommandBio21:
    def meatProbe(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_meat_probe(temp)
                    sleep(int(float(delay)))
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_meat_probe(temp)
                    sleep(int(float(delay)))
        else:
            self.set_temp_meat_probe(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def PT1000(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_up", self.tester.device.info.pt1000)
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_down", self.tester.device.info.pt1000)
        else:
            self.set_temp_PT1000(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def led_display_state(self, display_check, expected, state_disp, digit_state=None):
        list_expected_state = []
        list_disp_state = []
        im = self.executor.display[display_check].grab()
        read_display = im.read_text(MY_LOOKUP_TABLE)

        if digit_state != None:
            if expected == ":":
                states = im.state[2][0].value
                list_disp_state.append(str(states))
            else:
                select_digit = digit_state
                new_dict = dict(
                    [(value, key) for key, value in MY_LOOKUP_TABLE.items()]
                )
                led_state = new_dict[read_display[select_digit]]
                led_state_bin = format(led_state, "07b")
                for index, i in enumerate(led_state_bin):

                    states = im.state[select_digit][
                        len(led_state_bin) - index - 1
                    ].value
                    list_disp_state.append(str(states))
        else:
            select_digit = len(read_display)
            for digit in range(select_digit):
                if read_display[digit] == ":":
                    continue
                new_dict = dict(
                    [(value, key) for key, value in MY_LOOKUP_TABLE.items()]
                )
                led_state = new_dict[read_display[digit]]
                led_state_bin = format(led_state, "07b")
                for index, i in enumerate(led_state_bin):
                    if read_display[digit] == " ":
                        if expected[digit] == " ":
                            states = im.state[digit][0].value
                            list_disp_state.append(str(states))
                            continue
                        else:
                            continue
                    states = im.state[digit][len(led_state_bin) - index - 1].value
                    list_disp_state.append(str(states))

        for digit in range(len(expected)):
            if digit_state != None and expected[digit] == ":":
                list_expected_state.append(state_disp)
                continue
            else:
                if expected[digit] == ":":
                    # list_expected_state.append(state_disp)
                    continue

                new_dict = dict(
                    [(value, key) for key, value in MY_LOOKUP_TABLE.items()]
                )
                led_state = new_dict[expected[digit]]
                led_state_bin = format(led_state, "07b")
                for index, i in enumerate(led_state_bin):
                    if i == "1":
                        i = state_disp
                    list_expected_state.append(str(i))

        return read_display, list_expected_state, list_disp_state

    def python_code(self, code=""):
        m = re.compile(r"assert[A-Z][a-zA-Z0-9].*")
        dct = {
            f: getattr(self, f)
            for f in dir(self)
            if callable(getattr(self, f)) and m.match(f)
        }
        dct.update({"tester": self.tester, "executor": self.executor})
        cc = compile(code, "excel", "exec")
        exec(cc, None, dct)

    def button(self, name=None, repeat=1, hold=0):
        # name --> put the buttom name (T1-T6)
        # repeat --> how many button push to repeat
        # hold --> how long do you want to hold the button
        # print(self.tester.device.model.name, self.tester.device.info.model)
        button_name = int(name.replace("T", "")) - 1
        self.tester.device.button[button_name].push(int(repeat), float(hold))

    def encoderPush(self, repeat=1, hold=0):
        # repeat --> how many encoder push to repeat
        # hold --> how long do you want to hold the encoder
        self.executor.encoder[0].push(int(repeat), float(hold))

    def encoderRotate(self, left=0, right=0):
        # left --> turn encoder to the left
        # right --> turn encoder to the right
        if left != 0:
            self.executor.encoder[0].rotate(-int(left))
        if right != 0:
            self.executor.encoder[0].rotate(int(right))

    def resetDevice(self):
        self.tester.device.reset()

    def factoryReset(self):
        self.tester.device.factory_reset()

    def reset(self):
        # device turn off and on
        self.device_off()
    
    def reset_G650(self):
        # device turn off and on
        self.device_off_G650()

    def delay(self, second=None, hour=None):
        # second --> type how many second do you want to wait
        sleep(float(second))

    def displayGrab(self, number=None):
        # type which display do you want to grab
        self.display_number = int(number)
        self.disp = self.executor.display[int(number)].grab()

    def iconGrab(self, number=None):
        # type witch icon do you want to grab
        self.ic = self.executor.icon[int(number)].grab()

    def compareText(self, expected=None, text=None):
        # expected --> type what do you expect to be on the screen
        # text --> type the text what are you testing
        if self.display_number == 1:
            ic = self.executor.icon[23].grab()  # kg icon
            if self.disp.read_text(MY_LOOKUP_TABLE).strip() =="_ ―‾":
                self.compare_icons(
                text,
                self.read_text_select_state(self.disp, state="ON"),
                self.convert_level_intensity(expected),
                expected
            )    
            elif ic.state.name == "OFF":
                temp_convert = self.convert_readed_temperature(str(expected))
                self.compare_text(text, self.disp, temp_convert)
            else:
                temp_convert = self.convert_weight(str(expected))
                self.compare_text(text, self.disp, temp_convert)

        if (
            self.display_number == 0
            and self.disp.read_text(MY_LOOKUP_TABLE)[0] == " "
            and self.disp.read_text(MY_LOOKUP_TABLE)[4] == " "
        ):  # meat probe state
            if len(str(expected)) == 3:
                convert_expected = self.convert_display_0(expected)
            else:
                convert_expected = self.convert_meat_probe_temp(str(int(expected)))

            self.compare_text(text, self.disp, convert_expected)
        elif self.display_number == 0 and (
            self.disp.read_text(MY_LOOKUP_TABLE)[0] != " "
            or self.disp.read_text(MY_LOOKUP_TABLE)[4] != " "
        ):

            convert_expected = self.convert_display_0(expected)
            self.compare_text(text, self.disp, convert_expected)

    def compareSystem(
        self,
        expected=None,
    ):
        # expected --> type the system you want to compare
        system_name = self.executor.icon[0].grab().system.name
        self.compare_icons("System heaters", system_name, expected, expected)

    def compareIcon(self, expected=None, text=None):
        # expected --> type which brightness level must be icon(0,1,2,-1)
        # text --> type the text what are you testing
        if expected == "off":
            expected = 0
        if expected == "on":
            expected = 2
        if expected == "blink":
            expected = -1
        if expected == "halfOn":
            expected = 1
        self.compare_icons(text, self.ic.brightness_level, int(expected))

    def displayState(self, number, expected, state, digit=None):

        if digit == None:
            led_digit = None
        else:
            led_digit = int(digit)
        read_display, expected_state, disp_state = self.led_display_state(
            int(number), str(expected), str(state), led_digit
        )
        # print("expected", expected_state)
        # print("display", disp_state)
        self.compare_icons(
            "Compare display state " + "[" + str(expected) + "]",
            expected_state,
            disp_state,
        )

    def compareIcons(self, expected=None, text=None):
        # expected --> type which brightness level must be group icons(0,1,2,-1)
        # text --> type the text what are you testing
        icons = [self.ic[i].brightness_level for i in sorted(map(int, self.ic))]
        convert_to_list = list(expected.split(","))
        excel_icons = list(map(int, convert_to_list))
        self.compare_icons(text, icons, excel_icons)

    def digital_in(self, number=None, state=None, text=None):
        # number--> type which digital in you want to check
        # state--> type what state do you expected
        # text --> type the text what are you testing
        numbers, states = type_excel_convert(self, number, state)
        read_digital_in = self.tester.das.digital_in[numbers]
        if len(states) > 1:
            self.compare_icons(text, read_digital_in, states)
        else:
            self.compare_icons(text, [read_digital_in], states)

    def digital_out(self, number=None, state=None):
        # number--> type which digital out do you want to change
        # state--> type what state do you want to be
        # print(number,state)
        numbers, states = type_excel_convert(self, number, state)
        self.tester.das.digital_out[(*numbers,)] = states

    def analog_out(self, number=None, value=None):
        # number--> type which analog out do you want to change
        # state--> type what state do you want to be (0-64000)
        numbers, values = type_excel_convert(self, number, value)
        self.tester.das.analog_out[(*numbers,)] = values

    def digital_box(self, state=None):
        # state type 0 or 1 to turn of or on the digital box
        self.tester.das.main = int(state)
        sleep(2)

    def end(self):
        pass
    
    def loop(self,repeat = 1):
        pass
    
    def stop(self):
        pass
    #### call function ##############################
    def endProgram(self):
        self.check_program_end()
    
    def buttonLong(self,name=""):
        self.buttonLongPress(str(name))

class AllCommandBio21Prem:
    def meatProbe(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_meat_probe(temp)
                    sleep(int(float(delay)))
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_meat_probe(temp)
                    sleep(int(float(delay)))
        else:
            self.set_temp_meat_probe(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def PT1000(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_up", self.tester.device.info.pt1000)
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_down", self.tester.device.info.pt1000)
        else:
            self.set_temp_PT1000(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def python_code(self, code=""):
        m = re.compile(r"assert[A-Z][a-zA-Z0-9].*")
        dct = {
            f: getattr(self, f)
            for f in dir(self)
            if callable(getattr(self, f)) and m.match(f)
        }
        dct.update({"tester": self.tester, "executor": self.executor})
        cc = compile(code, "excel", "exec")
        exec(cc, None, dct)

    def button(self, name=None, repeat=1, hold=0):
        # name --> put the buttom name (T1-T6)
        # repeat --> how many button push to repeat
        # hold --> how long do you want to hold the button
        # print(self.tester.device.model.name, self.tester.device.info.model)
        button_name = int(name.replace("T", ""))
        self.tester.device.button[button_name].push(int(repeat), float(hold))

    def displayGrab(self, set_exposure=-1):
        # type which display do you want to grab
        #self.display_number = int(number)
        self.disp = self.grab_image(int(set_exposure))
    def compareText(self, expected=None, text=None,crop_image='display,all'):
        crop_image = crop_image.split(',')
        self.compare_text(text,self.crop_image(self.disp,[crop_image[0],crop_image[1]]),str(expected),language='EN')
    def iconGrab(self, number=None):
        # type witch icon do you want to grab
        self.ic = self.tester.device.icon[int(number)].grab()
    
    def saveImage(self,set_exposure=-1,text='test_image'):
        self.saveImage_BBT(self.grab_image(int(set_exposure)),text)
    
    def imageCalibration(self,set_exposure=-1,text='calibration'):
            for _ in range(5):
                response,im = self.camera.read()
            self.image_calibration(im,text)
    
    def compareIcon(self, expected=None, text=None):
        # expected --> type which brightness level must be icon(0,1,2,-1)
        # text --> type the text what are you testing
        if expected == "off":
            expected = 0
        if expected == "on":
            expected = 7
        if expected == "blink":
            expected = 3
        if expected == "halfOn":
            expected = 6
        self.compare_icon(text,self.ic,int(expected))
    

    def reset(self):
        # device turn off and on
        self.device_off()

    def delay(self, second=None, hour=None):
        # second --> type how many second do you want to wait
        sleep(float(second))

    def digital_in(self, number=None, state=None, text=None):
        # number--> type which digital in you want to check
        # state--> type what state do you expected
        # text --> type the text what are you testing
        numbers, states = type_excel_convert(self, number, state)
        read_digital_in = self.tester.das.digital_in[numbers]
        if len(states) > 1:
            self.compare_icons(text, read_digital_in, states)
        else:
            self.compare_icons(text, [read_digital_in], states)

    def digital_out(self, number=None, state=None):
        # number--> type which digital out do you want to change
        # state--> type what state do you want to be
        # print(number,state)
        numbers, states = type_excel_convert(self, number, state)
        self.tester.das.digital_out[(*numbers,)] = states

    def analog_out(self, number=None, value=None):
        # number--> type which analog out do you want to change
        # state--> type what state do you want to be (0-64000)
        numbers, values = type_excel_convert(self, number, value)
        self.tester.das.analog_out[(*numbers,)] = values

    def digital_box(self, state=None):
        # state type 0 or 1 to turn of or on the digital box
        self.tester.das.main = int(state)
        sleep(2)

    def end(self):
        pass
    
    def loop(self,repeat = 1):
        pass
    
    def stop(self):
        pass
    #### call function ##############################
    def endProgram(self):
        self.check_program_end()
    
class AllCommandBio24:
    def meatProbe(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_meat_probe_pt1000(temp)
                    sleep(int(float(delay)))
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_meat_probe_pt1000(temp)
                    sleep(int(float(delay)))
        else:
            self.set_temp_meat_probe_pt1000(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def PT1000(self, Tstart=None, Tstop=None, step=5, Tfix=0, delay=1):
        if Tstart != None or Tstop != None:
            if Tstart <= Tstop:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_up", self.tester.device.info.pt1000)
            else:
                for temp in range(
                    int(float(Tstart)), int(float(Tstop)), -int(float(step))
                ):
                    self.set_temp_PT1000(temp)
                    sleep(int(float(delay)))
                    # print("step_down", self.tester.device.info.pt1000)
        else:
            self.set_temp_PT1000(int(float(Tfix)))
            sleep(3)
            # print("fix", self.tester.device.info.pt1000)

    def python_code(self, code=""):
        m = re.compile(r"assert[A-Z][a-zA-Z0-9].*")
        dct = {
            f: getattr(self, f)
            for f in dir(self)
            if callable(getattr(self, f)) and m.match(f)
        }
        dct.update({"tester": self.tester, "executor": self.executor})
        cc = compile(code, "excel", "exec")
        exec(cc, None, dct)

    def button(self, name=None, repeat=1, hold=0):
        # name --> put the buttom name (T1-T6)
        # repeat --> how many button push to repeat
        # hold --> how long do you want to hold the button
        # print(self.tester.device.model.name, self.tester.device.info.model)
        button_name = int(name.replace("T", ""))
        self.tester.device.button[button_name].push(int(repeat), float(hold))

    def displayGrab(self, set_exposure=-1):
        # type which display do you want to grab
        #self.display_number = int(number)
        self.disp = self.grab_image(int(set_exposure))
    def compareText(self, expected=None, text=None,crop_image='display,all'):
        crop_image = crop_image.split(',')
        self.compare_text(text,self.crop_image(self.disp,[crop_image[0],crop_image[1]]),str(expected),language='EN')
    def iconGrab(self, number=None):
        # type witch icon do you want to grab
        self.ic = self.tester.device.icon[int(number)].grab()
    
    def saveImage(self,set_exposure=-1,text='test_image'):
        self.saveImage_BBT(self.grab_image(int(set_exposure)),text)
    
    def imageCalibration(self,set_exposure=-1,text='calibration'):
            for _ in range(5):
                response,im = self.camera.read()
            self.image_calibration(im,text)
    
    def compareIcon(self, expected=None, text=None):
        # expected --> type which brightness level must be icon(0,1,2,-1)
        # text --> type the text what are you testing
        if expected == "off":
            expected = 0
        if expected == "on":
            expected = 7
        if expected == "blink":
            expected = 3
        if expected == "halfOn":
            expected = 6
        self.compare_icon(text,self.ic,int(expected))
    

    def reset(self):
        # device turn off and on
        self.device_off()

    def delay(self, second=None, hour=None):
        # second --> type how many second do you want to wait
        sleep(float(second))

    def digital_in(self, number=None, state=None, text=None):
        # number--> type which digital in you want to check
        # state--> type what state do you expected
        # text --> type the text what are you testing
        numbers, states = type_excel_convert(self, number, state)
        read_digital_in = self.tester.das.digital_in[numbers]
        if len(states) > 1:
            self.compare_icons(text, read_digital_in, states)
        else:
            self.compare_icons(text, [read_digital_in], states)

    def digital_out(self, number=None, state=None):
        # number--> type which digital out do you want to change
        # state--> type what state do you want to be
        # print(number,state)
        numbers, states = type_excel_convert(self, number, state)
        self.tester.das.digital_out[(*numbers,)] = states

    def analog_out(self, number=None, value=None):
        # number--> type which analog out do you want to change
        # state--> type what state do you want to be (0-64000)
        numbers, values = type_excel_convert(self, number, value)
        self.tester.das.analog_out[(*numbers,)] = values

    def digital_box(self, state=None):
        # state type 0 or 1 to turn of or on the digital box
        self.tester.das.main = int(state)
        sleep(2)

    def end(self):
        pass
    
    def loop(self,repeat = 1):
        pass
    
    def stop(self):
        pass
    #### call function ##############################
    def endProgram(self):
        self.check_program_end()
    