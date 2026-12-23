import sys
from enum import Enum

from tester import DEVICE_CLASS_COLLECTION, DeviceFamily

_wrapper = DEVICE_CLASS_COLLECTION[DeviceFamily.DW5060].WRAPPER_CLASS

DW60_1_gcu = sys.modules["DW60_1_gcu"]


class GpIOWrapper(_wrapper):
    HANDLES = DW60_1_gcu.GpioT
    _data: DW60_1_gcu.GpioT

    MOTOR_MASK = 0x00000010

    @property
    def motor(self) -> bool:
        return bool(self._data.value & self.MOTOR_MASK)


class TurbRpc(_wrapper):
    HANDLES = DW60_1_gcu.TurbIoT
    _data: DW60_1_gcu.TurbIoT

    class State(Enum):
        A = 8
        B = 20

    @property
    def state(self) -> bool:
        return self.State(self._data.state)


class FanState(_wrapper):
    HANDLES = DW60_1_gcu.FanIoT
    _data: DW60_1_gcu.FanIoT

    class State(Enum):
        FanOn = 4
        FanOff = 2

    @property
    def state(self) -> bool:
        return self.State(self._data.state)