"""Corrections of the tables the tester converts from the UI/SW specification.

The converted tables are cached by the converter version, so every correction extends it to regenerate stale tables.
"""
import re

from tester.helpers import spec_tables

_DESCALE_FIX = "descale-key"
_MEAT_PROBE_FIX = "probe-tree"
_SYSTEMS_FIX = "manual-systems"
_STEAM_MAX_TIME_FIX = "steam-max-time"
_STEAM_MAX_TIME_10H = {"SubBottomTop1", "SubHotAir1", "SubLargeGrillFan1"}


def _mark(fix):
    spec_tables.CONVERTER_VERSION = f"{spec_tables.CONVERTER_VERSION}-{fix}"


def install_descale_key_fix():
    """Keep `Descale` as the cleaning key of the 3in1 models, the menu tree names the node `strDescale` as well."""
    if _DESCALE_FIX in spec_tables.CONVERTER_VERSION:
        return
    spec_tables.CLEANING_MODEL_ICONS = {
        family: {icon: name for icon, name in icons.items() if icon != "Descale"}
        for family, icons in spec_tables.CLEANING_MODEL_ICONS.items()
    }
    _mark(_DESCALE_FIX)


def install_meat_probe_tree_exclusions():
    """Meat probe programs as the menu of the device has them.

    'Hot air + Top' has no meat probe program on any platform; the programs the menu tree leaves out for the
    platform (`TREE_EXCLUDED`) are left out too. The tests walk the table by index.
    """
    if _MEAT_PROBE_FIX in spec_tables.CONVERTER_VERSION:
        return
    from tester.helpers import spec_menu_tree

    original = spec_tables.BUILDERS["meat_probe"]

    def build_meat_probe(spec, target, notes, **kwargs):
        table = original(spec, target, notes, **kwargs)
        excluded = {"SubHotAirUpperHeat1"} | spec_menu_tree.TREE_EXCLUDED.get(target.platform, set())
        return {
            sheet: (header, [row for row in rows if row["icon"] not in excluded])
            for sheet, (header, rows) in table.items()
        }

    spec_tables.BUILDERS["meat_probe"] = build_meat_probe
    _mark(_MEAT_PROBE_FIX)


def install_manual_program_systems():
    """Microwave and steam tables from 'Manual Program' (rows of 'More systems', columns of the platform).

    'Microwave menu' and 'Steam menu' have one MIN/MAX column for all platforms and are less detailed, while
    'Manual Program' has MIN/MAX of BIO21, A800 and BIO24, like all other programs.
    """
    if _SYSTEMS_FIX in spec_tables.CONVERTER_VERSION:
        return
    st = spec_tables

    def build_microwave(spec, target, notes, **_):
        matrix, _probe, not_included = spec.manual()
        kind = target.kind
        table = {}
        for _model, sheet_name, source in st.sheet_models(
            target, "Microwave", matrix.models, not_included, notes, strict=False
        ):
            rows = []
            for number in (10, 8, 9):  # microwave, hot air + microwave, microwave + large grill + fan
                row = matrix.programs.get(number)
                if row is None or not matrix.text(row, source):
                    continue
                temp_max = st.to_int(matrix.value(row, ("Set temperature", f"MAX {kind}"), source))
                temp_min = st.to_int(matrix.value(row, ("Set temperature", f"MIN {kind}"), source))
                minimum_text = matrix.raw(row, ("Duration", "MIN (default)"))
                maximum_text = matrix.raw(row, ("Duration", "MAX"))
                only_microwave = temp_max is None
                min_time = st.clock(minimum_text, only_microwave)
                default = re.search(r"Default\s*\(\s*(\d+:\d{2}:\d{2})\s*\)|(\d+:\d{2}:\d{2})\s*\(default\)",
                                    minimum_text, re.IGNORECASE)
                per_power = {int(power): st.clock(time, True) for time, power in
                             re.findall(r"(\d+:\d{2}:\d{2})\s*\(\s*(\d+)\s*W\s*\)", maximum_text)}
                low, high = st.max_times(maximum_text, only_microwave)
                rows.append({
                    "icon": st.PROGRAM_ICONS[number], "temp_min": temp_min, "temp_max": temp_max,
                    "temp_proposed": None if only_microwave else st.to_int(
                        matrix.value(row, ("Default setting", "Temp."), source)),
                    "temp_step": None if only_microwave else st.STEP_DEFAULT,
                    "power_min": st.to_int(matrix.value(row, ("Power", "MIN"), source)),
                    "power_proposed": st.to_int(matrix.value(row, ("Default setting", "Power"), source)),
                    "power_max": st.to_int(matrix.value(row, ("Power", "MAX"), source)),
                    "proposed_time": st.clock(default.group(1) or default.group(2)) if default
                    else (min_time if only_microwave else ""),
                    "min_time": min_time, "max_time_low": low, "max_time_high": high,
                    "max_time_90_180_360_600": per_power.get(90), "max_time_750": per_power.get(750),
                    "max_time_1000": per_power.get(1000),
                })
            table[sheet_name] = (st.HEADER_MICROWAVE, rows)
        return table

    def build_steam(spec, target, notes, **_):
        matrix, _probe, _ = spec.manual()
        kind = target.kind
        table = {}
        for _model, sheet_name, source in st.sheet_models(target, "steam", matrix.models, (), notes, strict=False):
            rows = []
            steam_row = matrix.programs.get(11)
            if steam_row is None or not matrix.text(steam_row, source):
                table[sheet_name] = (st.HEADER_STEAM, rows)  # the model has no steam menu
                continue
            for _number, row in sorted(matrix.programs.items()):
                icon = st.STEAM_ICONS.get(matrix.text(row, source).lower())
                if icon is None or any(r["icon"] == icon for r in rows):
                    continue
                low, high = st.split_hot_cold(matrix.value(row, ("Duration", "MAX"), source))
                rows.append({
                    "icon": icon,
                    "temp_min": st.to_int(matrix.value(row, ("Set temperature", f"MIN {kind}"), source)),
                    "temp_max": st.to_int(matrix.value(row, ("Set temperature", f"MAX {kind}"), source)),
                    "temp_proposed": st.to_int(matrix.value(row, ("Default setting", "Temp."), source)),
                    "temp_step": st.STEAM_STEPS.get(icon, st.STEP_DEFAULT),
                    "min_time": st.clock(matrix.value(row, ("Duration", "MIN (default)"), source)),
                    "max_time_low": low, "max_time_high": high,
                })
            table[sheet_name] = (st.HEADER_STEAM, rows)
        return table

    st.BUILDERS["Microwave"] = build_microwave
    st.BUILDERS["steam"] = build_steam
    _mark(_SYSTEMS_FIX)


def install_steam_max_time_fix():
    """Max duration of the steam systems with a heater is 10:00 on the display, the specification says 9:59.

    Wraps the steam builder, so it has to be installed after `install_manual_program_systems`.
    """
    if _STEAM_MAX_TIME_FIX in spec_tables.CONVERTER_VERSION:
        return
    original = spec_tables.BUILDERS["steam"]

    def build_steam(spec, target, notes, **kwargs):
        table = original(spec, target, notes, **kwargs)
        for _sheet, (_header, rows) in table.items():
            for row in rows:
                if row["icon"] in _STEAM_MAX_TIME_10H and str(row["max_time_low"]).strip() == "9:59":
                    row["max_time_low"] = "10:00"
        return table

    spec_tables.BUILDERS["steam"] = build_steam
    _mark(_STEAM_MAX_TIME_FIX)
