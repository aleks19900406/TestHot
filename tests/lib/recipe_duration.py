"""Do not add the next intensity level's duration to a recipe's running time.

The tester parser adds the following rows when they have no shelf. When the
levels minus/normal/plus are listed one under another, the next row is the
following level, so normal was parsed as 26 + 26 + 2 = 54 instead of 26.
"""

import re
import sys
from functools import wraps

import xlrd

_TIME = re.compile(r"\d+:\d\d")
_DURATION_INDEX = 9


def _cell(ws, row, col):
    return str(ws.cell_value(row, col)).replace(" ", "")


def _level_only_durations(doc, set_level):
    """Return {recipe code: minutes} for rows followed directly by another level."""
    cols = sys.modules[type(doc).__module__].DishesCols
    ws = xlrd.open_workbook(doc._recipe_file_path()).sheet_by_name("Dishes")
    fixed = {}
    for header in range(ws.nrows):
        try:
            if ws.cell_value(header, cols.COL_NAME) != "name":
                continue
            code = _cell(ws, header + 1, cols.COL_CODE)
            for row in range(header + 1, header + 31):
                if row >= ws.nrows or _cell(ws, row, cols.COL_CODE) == "code":
                    break
                if _cell(ws, row, cols.COL_LEVEL) != set_level or _cell(ws, row, cols.COL_UNIT) == "":
                    continue
                if _cell(ws, row, cols.COL_TYPE) != "P" and _cell(ws, row + 1, cols.COL_LEVEL) != "":
                    text = str(ws.cell_value(row, cols.COL_DURATION)).replace("m", ".").replace("M", ".")
                    fixed[code] = int(float(text))
                break
        except (IndexError, ValueError):
            continue
    return fixed


def install_recipe_duration_fix(doc_class):
    original = doc_class.dish_parameters
    if getattr(original, "_recipe_duration_fixed", False):
        return

    @wraps(original)
    def dish_parameters(self, SetLevel="normal"):
        parameters = original(self, SetLevel)
        for code, minutes in _level_only_durations(self, SetLevel).items():
            values = parameters.get(code)
            if values is None or len(values) < _DURATION_INDEX:
                continue
            duration = self._convert_minutes_to_hours(minutes)
            if len(values) > _DURATION_INDEX and _TIME.fullmatch(str(values[_DURATION_INDEX])):
                values[_DURATION_INDEX] = duration
            else:
                values.insert(_DURATION_INDEX, duration)
        return parameters

    dish_parameters._recipe_duration_fixed = True
    doc_class.dish_parameters = dish_parameters
