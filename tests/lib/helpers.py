import re

from tester.helpers.reader.led_reader import DEFAULT_7SEG_LOOKUP_TABLE
MY_LOOKUP_TABLE = DEFAULT_7SEG_LOOKUP_TABLE.copy()
MY_LOOKUP_TABLE.update(
    {
        99: "°",
        120: "t",
        80: "r",
        116: "h",
        28: "u",
        84: "n",
        8: "_",
        72: "―",
        73: "‾",
        64: "-",
        61: "G",
        48: "I",
        119: "A",
        51: "|`",
        39: "´|",
        60: "V",
        110: "Y",
        3: "1",
        22:"il",
        55:"N",
    }
)


def recipe_running_time(duration):
    """Convert sub-ten-minute recipe durations from H:MM to the running display's M:SS."""
    match = re.fullmatch(r'(\d+):([0-5]\d)', duration)
    if not match:
        raise ValueError(f"Invalid recipe duration: {duration!r}")
    hours, minutes = map(int, match.groups())
    if hours == 0 and minutes < 10:
        return f'{minutes}:00'
    return duration


def recipe_display_weight(weight, parameter):
    """Keep whole kilogram weights in the display's decimal format."""
    if re.match(r'^\d+g(?:_|$)', parameter) and re.fullmatch(r'\d+', weight):
        return f'{weight}.0'
    return weight


def type_excel_convert(self, first_param, second_param):
    # convert type str and float to list
    if type(first_param) == str:
        convert_to_list = list(first_param.split(","))
        number = list(map(int, convert_to_list))
    if type(first_param) == float:
        convert_to_list = list(str(first_param).split("."))
        number = list(map(int, convert_to_list))
    if type(first_param) not in (str, float):
        raise TypeError(f"type_excel_convert: unsupported first_param type {type(first_param).__name__}: {first_param!r}")
    if type(second_param) == str:
        convert_to_list = list(second_param.split(","))
        state = [bool(int(i)) for i in convert_to_list]
    if type(second_param) == float:
        convert_to_list = list(str(second_param).split("."))
        state = [bool(int(i)) for i in convert_to_list]
    if type(second_param) not in (str, float):
        raise TypeError(f"type_excel_convert: unsupported second_param type {type(second_param).__name__}: {second_param!r}")
    return number, state


