"""Automatically generated with py_c_tools"""
import ctypes

import c_tools.io_param.core
import c_tools.parser.utils

RPC_READ = 0x83
RPC_WRITE = 0xAB

IO_PARAM_PROTOCOL_ID = 0x12345678


class RemoteCallHeader(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = 1
    _fields_ = [
        ("pad", ctypes.c_uint8),
        ("protocol_id", ctypes.c_uint32),
        ("call_type", ctypes.c_uint32),
    ]


class RequestRead(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("header", RemoteCallHeader),
        ("payload", ctypes.c_uint32 * 1),  # Number of readable IOParams
    ]


class UnsignedChar(ctypes._SimpleCData):
    _type_ = "B"


class ShortUnsignedInt(ctypes._SimpleCData):
    _type_ = "H"


class LongUnsignedInt(ctypes._SimpleCData):
    _type_ = "L"


class _UnnamedEnum539(c_tools.parser.utils.CtypesEnum):
    _type_ = "B"
    VERSION_ID_MAIN = 0
    VERSION_ID_BLDC = 1
    VERSION_ID_UI = 2
    VERSION_ID_SPRAY = 3
    VERSION_ID_EXT = 4
    VERSION_ID_UI_TOUCH = 5
    VERSION_ID_WIFI = 6
    VERSION_ID_END_ = 7
    VERSION_ID_INVALID = 8


class _UnnamedEnum304(c_tools.parser.utils.CtypesEnum):
    _type_ = "B"
    PROG_NONE = 0
    PROG_AUTO = 1
    PROG_AUTOUS = 2
    PROG_AUTO_GREEN = 3
    PROG_ECO_EU_OTHER = 4
    PROG_ECO_AU = 5
    PROG_NORMAL_US = 6
    PROG_HEAVY = 7
    PROG_UNIVERSAL = 8
    PROG_INTENSIVE = 9
    PROG_QUICK_20 = 10
    PROG_QUICK_39 = 11
    PROG_QUICK_60 = 12
    PROG_QUICK_70 = 13
    PROG_QUICK_90 = 14
    PROG_PRE_HEATING = 15
    PROG_CRYSTAL = 16
    PROG_TIME_15 = 17
    PROG_TIME_30 = 18
    PROG_TIME_45 = 19
    PROG_TIME_60 = 20
    PROG_TIME_90 = 21
    PROG_TIME_120 = 22
    PROG_TIME_150 = 23
    PROG_HYGIENE = 24
    PROG_SANITIZE_NSF = 25
    PROG_PLASTIC = 26
    PROG_SELFCLEAN = 27
    PROG_RINSE = 28
    PROG_LOWER = 29
    PROG_UPPER = 30
    PROG_NIGHT = 31
    PROG_SANI = 32
    PROG_SANI_QUICK = 33
    PROG_ODOUR_IONIZE = 34
    PROG_MAX = 35


class Char(ctypes._SimpleCData):
    _type_ = "B"


class ShortInt(ctypes._SimpleCData):
    _type_ = "h"


class _HeaterStartE(c_tools.parser.utils.CtypesEnum):
    _type_ = "B"
    HEATER_START_TEMP = 0
    HEATER_START_TEMP_TIME = 1
    HEATER_START_REGULATION = 2


_Uint8T = UnsignedChar


class SignedChar(ctypes._SimpleCData):
    _type_ = "b"


_UnnamedArray1243 = (Char) * 12

_Uint16T = ShortUnsignedInt

_Uint32T = LongUnsignedInt

VersionIdE = _UnnamedEnum539

ProgramIdE = _UnnamedEnum304

Uint32T = _Uint32T

HeaterStartE = _HeaterStartE

_Int16T = ShortInt

Uint8T = _Uint8T

_Int8T = SignedChar

Uint16T = _Uint16T


class _UnnamedStruct1120(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct615(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("flags", Uint32T)]


class _UnnamedStruct1662(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("time_max", Uint32T),
        ("max_temp", Uint16T),
        ("min_temp", Uint16T),
        ("state", Uint16T),
    ]


class _UnnamedStruct1363(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1434(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct959(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("program_active", ProgramIdE)]


class _UnnamedStruct367(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("value", Uint32T),
        ("n_sum", Uint32T),
        ("pulses", Uint32T),
        ("n_sum_pulses", Uint32T),
    ]


class _UnnamedStruct1821(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct444(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("mode", Uint8T)]


FlowmeterIoT = _UnnamedStruct367


class _UnnamedStruct1791(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct343(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1881(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1700(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("hsm_state", Uint16T), ("intake", Uint16T)]


class _UnnamedStruct137(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("idx", Uint8T), ("tx", Uint8T)]


class _UnnamedStruct549(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("main_crc_error_cntr", Uint16T),
        ("main_no_frame_cntr", Uint16T),
        ("bldc_crc_error_cntr", Uint16T),
        ("bldc_no_frame_cntr", Uint16T),
        ("zerocross_state", Uint8T),
        ("float_switch_state", Uint8T),
    ]


class _UnnamedStruct1737(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1661(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("time", Uint32T),
        ("max_temp", Uint16T),
        ("min_temp", Uint16T),
        ("mode", HeaterStartE),
        ("_PADDING", ctypes.c_uint8 * 3),
    ]


class _UnnamedStruct1067(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct15(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("index", Uint8T), ("filter", Uint8T)]


Int16T = _Int16T


class _UnnamedStruct920(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1227(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


_UnnamedStruct1981_member1242 = (Uint8T) * 16

Int8T = _Int8T


class _UnnamedStruct1093(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1974(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedUnion0(ctypes.Union):
    _fields_ = [("value", Uint32T)]


class _UnnamedStruct1478(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1291(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1523(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1183(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1399(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct387(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint8T)]


class _UnnamedStruct117(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("prescaler", Uint16T),
        ("period", Uint16T),
        ("tim_enum", Uint8T),
        ("_PADDING", ctypes.c_uint8 * 1),
    ]


class _UnnamedStruct1037(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1261(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1909(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1603(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct984(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("remaining_time", Uint32T)]


class _UnnamedStruct1940(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct885(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("variant", Uint16T), ("performance", Uint16T)]


class _UnnamedStruct1858(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1326(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


Er2IoT = _UnnamedStruct1120

RelaysIoT = _UnnamedStruct615

HeaterIoT = _UnnamedStruct1662


class _UnnamedStruct1844(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T), ("counter", Uint16T)]


class _UnnamedStruct443(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("t_water", Int16T), ("t_mcu", Int16T)]


class _UnnamedStruct473(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("calib_point", Uint16T)]


class _UnnamedStruct321(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("state", Uint8T),
        ("position", Uint8T),
        ("request", Uint8T),
        ("counter1", Uint8T),
        ("counter2", Uint8T),
    ]


Pw3IoT = _UnnamedStruct1363

Pw5IoT = _UnnamedStruct1434

ProgramIoT = _UnnamedStruct959


class _UnnamedStruct114_member2(ctypes.Union):
    _fields_ = [("ch_duty", Uint16T), ("diff", Uint16T)]


class _UnnamedStruct1763(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct116_member3(ctypes.Union):
    _fields_ = [("duty", Uint16T), ("diff", Uint16T)]


TankRinseIoT = _UnnamedStruct1940


class _UnnamedStruct1136(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct474(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T), ("turbidity", Uint16T), ("calib_point", Uint16T)]


Pw2IoT = _UnnamedStruct1326


class _UnnamedStruct1561(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


TemperatureModeIoT = _UnnamedStruct444


class _UnnamedStruct1016(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


class _UnnamedStruct1830(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


FillTankIoT = _UnnamedStruct1821


class _UnnamedStruct1636(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


ExtraRinseIoT = _UnnamedStruct1791

SoftRegIoT = _UnnamedStruct1881

DoorIoT = _UnnamedStruct343


class _UnnamedStruct1650(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T)]


InletIoT = _UnnamedStruct1700

UsartTxT = _UnnamedStruct137

ProtocolIoT = _UnnamedStruct549

DrainIoT = _UnnamedStruct1737


class _UnnamedStruct969(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("Vtot", Uint32T),
        ("uv_light", Uint8T),
        ("ado", Uint8T),
        ("heat_exchanger", Uint8T),
        ("grey_tank", Uint8T),
        ("super_rinse", Uint8T),
        ("softener_value", Uint8T),
        ("rinse_aid", Uint8T),
        ("fan_seq", Uint8T),
        ("auto_dose", Uint8T),
    ]


HeaterStartIoT = _UnnamedStruct1661


class _UnnamedStruct881(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("hsm_state", Uint32T)]


class _UnnamedStruct1713(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("state", Uint16T), ("div_seq", Uint16T)]


Dry2IoT = _UnnamedStruct1067


class _UnnamedStruct114(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("prescaler", Uint16T),
        ("period", Uint16T),
        ("RESERVED0", _UnnamedStruct114_member2),
        ("ch_enable", Uint8T),
        ("_PADDING", ctypes.c_uint8 * 1),
    ]


AdcFilterSetT = _UnnamedStruct15


class _UnnamedStruct427(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("bldc_errors", Uint32T),
        ("actual_power", Int16T),
        ("circ_req_speed", Int16T),
        ("circ_selected_speed", Int16T),
        ("circ_actual_speed", Int16T),
        ("drain_req_speed", Int16T),
        ("drain_selected_speed", Int16T),
        ("drain_actual_speed", Int16T),
    ]


class _UnnamedStruct426(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("circ_req_speed", Int16T), ("drain_req_speed", Int16T)]


ProgPauseIoT = _UnnamedStruct920


class _UnnamedStruct962(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("flags", Uint32T)]


class _UnnamedStruct1981(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("name", _UnnamedStruct1981_member1242),
        ("date", _UnnamedArray1243),
        ("time", _UnnamedArray1243),
        ("id", VersionIdE),
        ("model", Uint8T),
        ("major", Uint8T),
        ("minor", Uint8T),
    ]


class _UnnamedStruct958(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [("id", Int8T)]


ProgramFlagsIoT = _UnnamedStruct962

Mw2IoT = _UnnamedStruct1227

ProgramOptionsIoT = _UnnamedStruct969

Er1IoT = _UnnamedStruct1093

TimerIoT = _UnnamedStruct1974

GpioT = _UnnamedUnion0

Ri1IoT = _UnnamedStruct1478

Pw1IoT = _UnnamedStruct1291

Ri2IoT = _UnnamedStruct1523

Mw1IoT = _UnnamedStruct1183

Pw4IoT = _UnnamedStruct1399

InterLightIoT = _UnnamedStruct387

TimBaseT = _UnnamedStruct117

Dry1IoT = _UnnamedStruct1037

PreIoT = _UnnamedStruct1261

SoftRinseIoT = _UnnamedStruct1909

TimIo1chT = _UnnamedStruct114

Ri6IoT = _UnnamedStruct1603

RemainingTimeIoT = _UnnamedStruct984

ScsIoT = _UnnamedStruct1858

ParametersIoT = _UnnamedStruct885

RinseAidDispIoT = _UnnamedStruct1844

TemperatureIoT = _UnnamedStruct443

IoParamTurbCalibT = _UnnamedStruct473

DiverterIoT = _UnnamedStruct321


class _UnnamedStruct116(c_tools.parser.utils.CtypesLEStruct):
    _pack_ = True
    _fields_ = [
        ("RESERVED0", _UnnamedStruct116_member3),
        ("enable", Uint8T),
        ("ch_enum", Uint8T),
    ]


EmptyTankIoT = _UnnamedStruct1763

VersionEntryT = _UnnamedStruct1981

IonIoT = _UnnamedStruct1136

TurbIoT = _UnnamedStruct474

Ri5IoT = _UnnamedStruct1561

Cf1IoT = _UnnamedStruct1016

MainDispIoT = _UnnamedStruct1830

Ri7IoT = _UnnamedStruct1636

FanIoT = _UnnamedStruct1650

FailureHandlingIoT = _UnnamedStruct881

SprayArmIoT = _UnnamedStruct1713

PumpsIoT = _UnnamedStruct427

PumpsSetIoT = _UnnamedStruct426

ProgramIoStartStopT = _UnnamedStruct958

TimChT = _UnnamedStruct116

ParamMode = c_tools.io_param.core.IOParam.Mode

IO_PARAMS = (
    ("io_param_adc_filter", 0x08016340, None, AdcFilterSetT, ParamMode(2)),
    ("io_param_gpio_off", 0x08016364, None, GpioT, ParamMode(2)),
    ("io_param_gpio_on", 0x08016374, None, GpioT, ParamMode(2)),
    ("io_param_gpio", 0x08016354, GpioT, GpioT, ParamMode(3)),
    ("io_param_tim14", 0x08016408, TimIo1chT, TimIo1chT, ParamMode(3)),
    ("io_param_tim1", 0x080163F8, TimIo1chT, TimIo1chT, ParamMode(3)),
    ("io_param_tim17", 0x08016438, TimIo1chT, TimIo1chT, ParamMode(3)),
    ("io_param_tim16", 0x08016428, TimIo1chT, TimIo1chT, ParamMode(3)),
    ("io_param_tim15", 0x08016418, TimIo1chT, TimIo1chT, ParamMode(3)),
    ("io_param_tim3", 0x08016448, TimIo1chT, TimIo1chT, ParamMode(3)),
    ("io_param_tim_channel", 0x08016468, None, TimChT, ParamMode(2)),
    ("io_param_tim_base", 0x08016458, None, TimBaseT, ParamMode(2)),
    ("io_param_usart_tx", 0x080164DC, None, UsartTxT, ParamMode(2)),
    ("io_param_diverter_move", 0x08016668, None, Uint16T, ParamMode(2)),
    ("io_param_diverter", 0x08016658, DiverterIoT, None, ParamMode(1)),
    ("io_param_door", 0x080166C0, DoorIoT, None, ParamMode(1)),
    ("io_param_flowmeter", 0x080166E0, None, FlowmeterIoT, ParamMode(2)),
    ("io_param_inter_light", 0x08016738, InterLightIoT, None, ParamMode(1)),
    ("io_param_pressure_calib", 0x08016758, None, Uint8T, ParamMode(2)),
    ("io_param_pumps_set", 0x080167A0, None, PumpsSetIoT, ParamMode(2)),
    ("io_param_pumps", 0x08016790, PumpsIoT, None, ParamMode(1)),
    ("io_param_temperature_mode", 0x080167D8, None, TemperatureModeIoT, ParamMode(2)),
    ("io_param_temperature_vals", 0x080167E8, None, TemperatureIoT, ParamMode(2)),
    ("io_param_turb_calib", 0x080168DC, None, IoParamTurbCalibT, ParamMode(2)),
    ("io_param_turb_rpc", 0x080168EC, TurbIoT, None, ParamMode(1)),
    ("io_param_hsm_event", 0x08016904, None, Uint8T, ParamMode(2)),
    ("io_param_protocol", 0x08016924, ProtocolIoT, None, ParamMode(1)),
    ("io_param_relays_off", 0x08016964, None, RelaysIoT, ParamMode(2)),
    ("io_param_relays_on", 0x08016974, None, RelaysIoT, ParamMode(2)),
    ("io_param_relays", 0x08016954, RelaysIoT, None, ParamMode(1)),
    ("io_param_failure_handling", 0x08016A7C, FailureHandlingIoT, None, ParamMode(1)),
    ("io_param_parameters", 0x08016AA8, None, ParametersIoT, ParamMode(2)),
    ("io_param_prog_pause", 0x08016B00, ProgPauseIoT, None, ParamMode(1)),
    (
        "io_param_program_start_stop",
        0x08016B98,
        None,
        ProgramIoStartStopT,
        ParamMode(2),
    ),
    ("io_param_program", 0x08016B88, ProgramIoT, None, ParamMode(1)),
    ("io_param_program_flags_set_rpc", 0x08016C98, None, ProgramFlagsIoT, ParamMode(2)),
    (
        "io_param_program_flags_clear_rpc",
        0x08016C88,
        None,
        ProgramFlagsIoT,
        ParamMode(2),
    ),
    ("io_param_program_flags", 0x08016C78, ProgramFlagsIoT, None, ParamMode(1)),
    ("io_param_program_options", 0x08016CA8, None, ProgramOptionsIoT, ParamMode(2)),
    ("io_param_remaining_time", 0x08016CCC, RemainingTimeIoT, None, ParamMode(1)),
    ("io_param_cf1", 0x08016E4C, Cf1IoT, None, ParamMode(1)),
    ("io_param_dry1", 0x08016E88, Dry1IoT, None, ParamMode(1)),
    ("io_param_dry2", 0x08016F2C, Dry2IoT, None, ParamMode(1)),
    ("io_param_er1", 0x08017058, Er1IoT, None, ParamMode(1)),
    ("io_param_er2", 0x08017094, Er2IoT, None, ParamMode(1)),
    ("io_param_ion", 0x080170CC, IonIoT, None, ParamMode(1)),
    ("io_param_mw1", 0x080171D0, Mw1IoT, None, ParamMode(1)),
    ("io_param_mw2", 0x08017378, Mw2IoT, None, ParamMode(1)),
    ("io_param_pre", 0x0801743C, PreIoT, None, ParamMode(1)),
    ("io_param_pw1", 0x0801749C, Pw1IoT, None, ParamMode(1)),
    ("io_param_pw2", 0x0801757C, Pw2IoT, None, ParamMode(1)),
    ("io_param_pw3", 0x0801763C, Pw3IoT, None, ParamMode(1)),
    ("io_param_pw4", 0x080176D0, Pw4IoT, None, ParamMode(1)),
    ("io_param_pw5", 0x08017778, Pw5IoT, None, ParamMode(1)),
    ("io_param_ri1", 0x08017820, Ri1IoT, None, ParamMode(1)),
    ("io_param_ri2", 0x0801797C, Ri2IoT, None, ParamMode(1)),
    ("io_param_ri5", 0x08017A18, Ri5IoT, None, ParamMode(1)),
    ("io_param_ri6", 0x08017B08, Ri6IoT, None, ParamMode(1)),
    ("io_param_ri7", 0x08017C34, Ri7IoT, None, ParamMode(1)),
    ("io_param_fan", 0x08017C98, FanIoT, None, ParamMode(1)),
    ("io_param_heater_process", 0x08017CEC, None, HeaterStartIoT, ParamMode(2)),
    ("io_param_heater", 0x08017CDC, HeaterIoT, None, ParamMode(1)),
    ("io_param_inlet", 0x08017D28, InletIoT, None, ParamMode(1)),
    ("io_param_spray_arm", 0x08017D64, SprayArmIoT, None, ParamMode(1)),
    ("io_param_drain", 0x08017DC8, DrainIoT, None, ParamMode(1)),
    ("io_param_empty_tank", 0x08017E14, EmptyTankIoT, None, ParamMode(1)),
    ("io_param_extra_rinse", 0x08017E78, ExtraRinseIoT, None, ParamMode(1)),
    ("io_param_fill_tank", 0x08017EF4, FillTankIoT, None, ParamMode(1)),
    ("io_param_main_disp", 0x08017F30, MainDispIoT, None, ParamMode(1)),
    ("io_param_rinse_aid_disp", 0x08017F74, RinseAidDispIoT, None, ParamMode(1)),
    ("io_param_scs", 0x08017FAC, ScsIoT, None, ParamMode(1)),
    ("io_param_soft_reg", 0x08017FEC, SoftRegIoT, None, ParamMode(1)),
    ("io_param_soft_rinse", 0x0801802C, SoftRinseIoT, None, ParamMode(1)),
    ("io_param_tank_rinse", 0x08018098, TankRinseIoT, None, ParamMode(1)),
    ("io_param_timer_hsm", 0x080180F4, TimerIoT, None, ParamMode(1)),
)
__version__ = VersionEntryT.from_buffer_copy(
    b"DW60 GCU MAIN\x00\x00\x00Mar 26 2021\x0008:33:57\x00\x00\x00\x00\x00\x00Z\x0b"
)
