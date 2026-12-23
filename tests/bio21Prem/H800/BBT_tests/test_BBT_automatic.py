# TEST API
import os
import re
from glob import glob

from types import MethodType
from typing import Callable, cast
from time import sleep
import xlrd
from tester import Tester
from bio21Prem.H800 import dc, test_base_factory, EXCEL_PATH
from tester.helpers.unittest_addons import (
    TestCase,
    create_test_case,
    get_module,
    get_parametrized_methods_array,
    register_module_class,
)
from lib.BBT_command import AllCommandBio21Prem
SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.Model.MF_60

def execute_loop_function(self,ws,rowCounter):
    valueRepeat = int(ws.cell(rowCounter, 3).value)
    countLoop = 0
    if valueRepeat <= 0:  # body is not executed, only count the rows to skip (including stop)
        for row in range(1+rowCounter, ws.nrows):
            countLoop += 1
            if ws.cell(row, 1).value.strip() == "stop":
                break
    for repeatTest in range(int(valueRepeat)):
        countLoop = 0
        stop = 0
        for row in range(1+rowCounter, ws.nrows):  # vrstice
            command = ws.cell(row, 1).value.strip()
            countLoop += 1
            kwargs = {}
            if command == "stop":
                stop = 1
                break
            for col in range(2, ws.ncols, 2):  #### stolpci soda
                kw = ws.cell(row, col).value.strip()
                value = ws.cell(row, col+1).value
                if value == "":
                    if kw == "":
                        break
                    else:
                        raise FileNotFoundError(
                            f"malformed file - missing argument value {kw} in row {row}"
                        )
                kwargs[kw] = value
            #print("1",command,kwargs)
            run_test(self,command,kwargs)
        if stop == 1:
            stop =0
        else:
            print("!!! Add command stop to the end of loop function !!!")
            raise RuntimeError("Add command stop to the end of loop function")
            
    return countLoop

def run_test(self,command,kwargs):
    try:
        fn = getattr(self, command)
    except AttributeError:
        print("!!! Insert command >>end<< at the end of the test !!!")
        raise RuntimeError(f"Method does not exist: '{command}'")
    fn(**kwargs)

class ExcelExecutor(AllCommandBio21Prem):
    excel_file: str
    tester: Tester
    
    def execute_test(self, sheet_name):
        # Ensure slug!!!
        sumAddRows = 0
        wb = xlrd.open_workbook(self.excel_file)
        ws = wb.sheet_by_name(sheet_name)
        if ws.ncols % 2:
            raise FileNotFoundError(f"malformed file")       
        for row in range(1, ws.nrows):  # vrstice
            kwargs = {}
            command = ws.cell(row+sumAddRows, 1).value.strip()
            if command == "end" or command == " ":
                break
            if command == "loop":
                sumAddRows = sumAddRows + execute_loop_function(self,ws,row+sumAddRows)
                continue
            for col in range(2, ws.ncols, 2):  #### stolpci soda
                kw = ws.cell(row+sumAddRows, col).value.strip()
                value = ws.cell(row+sumAddRows, col+1).value
                if value == "":
                    if kw == "":
                        break
                    else:
                        raise FileNotFoundError(
                            f"malformed file - missing argument value {kw} in row {row}"
                        )
                kwargs[kw] = value
            #print("3",command,kwargs)
            run_test(self,command,kwargs)
            

def method_generator(parameter: str) -> MethodType:
    def test_excel_ws(obj: ExcelExecutor) -> None:
        obj.execute_test(parameter)
        # obj.device_off()

    return cast(MethodType, test_excel_ws)


def set_up_test_classes():
    module = get_module(__name__)
    for model in dc.Model:
        EXCEL_GLOB = os.path.join(EXCEL_PATH, model.name, "*.xlsx")
        for excel_file_path in glob(EXCEL_GLOB):
            file_name = os.path.splitext(os.path.basename(excel_file_path))[0]
            if not re.match(r"^[A-Z][a-zA-Z0-9]*$", file_name):
                print(
                    f"File >>> {file_name} <<< is not corrected. Use only those signs [A-Z][a-zA-Z0-9] "
                )
                continue
            wb = xlrd.open_workbook(excel_file_path)
            sheet_names = wb.sheet_names()
            for sheet_name in sheet_names:
                if not re.match(r"^[a-z0-9][a-z0-9_]*$", sheet_name):
                    print(
                        f"Sheet >>> {sheet_name} <<< is not corrected. Use only those signs [a-z0-9][a-z0-9_]"
                    )
                    continue

            attributes = {
                "excel_file": excel_file_path,
                **get_parametrized_methods_array(
                    method_generator,
                    sheet_names,
                    [[s.strip()] for s in sheet_names],
                ),
            }
            test_case = create_test_case(
                model.name + "_" + file_name,
                attributes,
                (
                    ExcelExecutor,
                    test_base_factory(model, SET_BRAND),
                ),
            )
            register_module_class(test_case, module)


set_up_test_classes()
