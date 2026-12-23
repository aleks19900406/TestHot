from os.path import abspath, basename, dirname, join, realpath

TEMP_RANGE = 120  # temperature range
# This flag is used only if you use robot arm otherwise flag must be 0
SELECT_EXECUTOR = 0  # flag 0 test DEVICE , flag 1 test UIM
CAMERA_ENABLE = 0 # flag for camera 0(rpi camera/camera not used) camera 1(connect camera to pc)
########################################################################################
TEST_FLAG = 0  # test flag must be 0 only for test flag is 1
########################################################################################
TEST_DIR_NAME = dirname(abspath(__file__))
TEST_ROOT_NAME = basename(TEST_DIR_NAME)
TEST_ROOT = dirname(TEST_DIR_NAME)
TEST_DATA = dirname(TEST_ROOT)
# data path
DATA_ROOT = join(TEST_DATA, "data", "bio25")
MODEL_SKIPPED_G = ["DEFAULT","B_MF_MW_60","B_MF_60","B_MF_SS_45","B_SS_45","B_MW_45"] 
# "B_MF_PY_60" "B_MF_MW_45" "B_MF_SS_MW_60" "B_MF_SS_60" "B_MF_60"

MODEL_SKIPPED_F = ["DEFAULT","P_MF_SS_60","P_MF_MW_60","P_MF_SS_45","P_MF_60","P_MF_PY_60","P_MF_SS_MW_45","P_MF_MW_PY_45","P_MF_SS_PY_60"] 
"""P_MF_SS_MW_60 = 22
P_MF_SS_60 =  24
P_MF_MW_60 = 26 
P_MF_60 = 28 
P_MF_PY_60 = 30  
P_MF_SS_MW_45 = 31
P_MF_SS_45 = 32 
P_MF_MW_45 = 34 
P_SS_45 = 36
P_MW_45 = 38 
P_MF_SS_PY_60 = 41 
P_MF_MW_PY_60 = 42
P_MF_MW_PY_45 = 43
"""
MODEL_SKIPPED_E = [
    "DEFAULT",
    "P_MF_SS_MW_PY_ATAG_60",
    "P_MF_SS_MW_PY_ASKO_60",
    "P_MF_SS_ATAG_60",
    "P_MF_SS_ASKO_60",
    "P_MF_SS_ALL_60",
    "P_MF_MW_PY_ALL_X_60",
    "P_MF_MW_PY_ALL_SD_60",
    "P_MF_PY_X_60",
    "P_MF_PY_ALL_X_60",
    "P_MF_PY_ALL_SD_60",
    "P_MF_SS_MW_PY_X_ASKO_45",
    "P_MF_SS_MW_PY_SD_ASKO_45",
    "P_MF_SS_ATAG_45",
    "P_MF_SS_ASKO_45",
    "P_MF_MW_PY_ASKO_45",
    "P_MF_MW_PY_ALL_45",
    "P_SS_ASKO_X_45",
    "P_SS_ASKO_SD_45",
    "P_MF_SS_MW_ALL_X_60",
    "P_MF_SS_MW_ALL_SD_60",
]

SPECIAL_CASES = {
    "LargeGrill": "LARGE_GRILL",
    "Largegrill": "LARGE_GRILL",
    "Smallgrill": "SMALL_GRILL",
    "Largegrill+Fan": "LARGE_GRILL_FAN",
    "DefrostwithSteam": "DEFROST_WITH_STEAM",
    "DefrostwithMicrowave": "DEFROST_WITH_MICROWAVE",
    "AirFrywithMicrowave": "AIR_FRY_WITH_MICROWAVE",
    "SteamDefrost" : "DEFROST_WITH_STEAM",
    "SteamPro" : "PRO_STEAM",
    "InfraHeat+HotAir(AirFry)" : "AIR_FRY",
    "HotAir+BottomHeat(Pizza)" : "HOT_AIR_BOTTOM_HEAT",
    "InfraHeat+HotAir(AirFry)+Microwave": "AIR_FRY_WITH_MICROWAVE",
    "MicrowaveDefrost" : "DEFROST_WITH_MICROWAVE",
    "Dryingherbs" : "DRYING_HERBS",
    "HotAir+SteamReheat" : "REHEAT_HOT_AIR_ST",
    "Sterilizing/Disinfection" : "STERILIZING",
    "HotAirReheat" : "REHEAT_HOT_AIR", 
    "FanDefrost": "DEFROST_WITH_FAN",
    "SYSTEM_TITLE_DEFROST_WITH_STEAM": "SteamDefrost",
    "SYSTEM_TITLE_CANNING": "Canning",
    "SYSTEM_TITLE_PASTEURIZATION": "Pasteurization",
    "SYSTEM_TITLE_PLATE_WARMING":"PlateWarming",
    "SYSTEM_TITLE_OSHIBORI":"Oshibori",
    "SYSTEM_TITLE_HOT_STONES":"HotStones",
    "SYSTEM_TITLE_STERILIZING":"Sterilizing/Disinfection",
    "SYSTEM_TITLE_REHEAT_HOT_AIR_ST":"HotAir+SteamReheat",
    "SYSTEM_TITLE_KEEP_WARM":"KeepWarm",
    "SYSTEM_TITLE_STEAM_CLEAN": "SteamClean",
    "SYSTEM_TITLE_REHEAT_HOT_AIR": "HotAirReheat",
    "SYSTEM_TITLE_HOT_AIR_STEAM": "HotAir+Steam",
    "SYSTEM_TITLE_DEFROST_WITH_FAN": "FanDefrost",
    "SYSTEM_TITLE_AQUA_CLEAN": "AquaClean",
    "SYSTEM_TITLE_REHEAT_ST": "HotAir+SteamReheat"
}
SPECIAL_CASES_ELEMENTS = {
    "Largegrill": "LARGE_GRILL",
    "Smallgrill": "SMALL_GRILL",
    "Largegrill+Fan": "LARGE_GRILL_FAN",
    "DefrostwithSteam": "DEFROST_WITH_STEAM",
    "DefrostwithMicrowave": "DEFROST_WITH_MICROWAVE",
    "AirFrywithMicrowave": "AIR_FRY_WITH_MICROWAVE",
    "SteamDefrost" : "DEFROST_WITH_STEAM",
    "ProSteam" : "STEAM_PRO",
    "InfraHeat+HotAir(AirFry)" : "AIR_FRY",
    "HotAir+BottomHeat(Pizza)" : "HOT_AIR_BOTTOM_HEAT",
    "InfraHeat+HotAir(AirFry)+Microwave": "AIR_FRY_WITH_MICROWAVE",
    "MicrowaveDefrost" : "DEFROST_WITH_MICROWAVE",
    "Dryingherbs" : "DRYING_HERBS",
    "HotAir+SteamReheat" : "REHEAT_HOT_AIR_ST",
    "Sterilizing/Disinfection" : "STERILIZING",
    "HotAirReheat" : "REHEAT_HOT_AIR", 
    "FanDefrost": "DEFROST_WITH_FAN",
}
INFO_NODE_LENGHT = 120