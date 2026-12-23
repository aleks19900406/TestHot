"""Wait until the heaters of a program are as the documentation says, instead of reading them once.

The heaters switch on some seconds after the program starts. The DAS is read every second for up to 60 s and the
wait ends the moment all heaters that must be ON are ON and all that must be OFF are OFF.
"""
from time import sleep, time

HEATER_WAIT_SECONDS = 60
HEATER_WAIT_INTERVAL = 1.0


def _heater_indices(system_heaters, program_doc, key):
    """digital_in indices of the documentation (a cell like '12,13' or '12.13'), empty when there are none."""
    cell = str(system_heaters[program_doc][key]).replace(".", ",")
    return [int(index) for index in cell.split(",") if index.strip()]


def _read(das, indices):
    if not indices:
        return []
    values = das.digital_in[indices]
    return list(values) if len(indices) > 1 else [values]  # one index gives a single value


def _as_documented(on_values, off_values):
    return all(value is True or value == 1 for value in on_values) and \
        all(value is False or value == 0 for value in off_values)


def display_html(owner, exposure=-3):
    """The whole display as an embedded html image for the failed heaters check; '' when it can not be grabbed.

    It goes into the message of the failed heaters check, so the report shows one error with the picture.
    """
    try:
        from tester.helpers.unittest_addons import numpy_array2html_image

        image = owner.crop_image(owner.grab_image(set_exposure=exposure), ["display", "all"])
        return "\n" + numpy_array2html_image(image)
    except Exception as ex:
        print(f"[HEATERS] could not embed the display: {ex}", flush=True)
        return ""


def _report(owner, message):
    """A print does not get into the report; text_name makes an entry of it."""
    print(f"[HEATERS] {message}", flush=True)
    try:
        owner.text_name(message, report_create=10)
    except Exception as ex:
        print(f"[HEATERS] report entry failed: {ex}", flush=True)


def wait_for_heaters(owner, system_heaters, program_doc, timeout=HEATER_WAIT_SECONDS, interval=HEATER_WAIT_INTERVAL):
    """True as soon as the heaters are as documented, False after the timeout; the checks that follow report it."""
    try:
        heaters_on = _heater_indices(system_heaters, program_doc, "heatersON")
        heaters_off = _heater_indices(system_heaters, program_doc, "heatersOFF")
    except (KeyError, ValueError) as ex:
        print(f"[HEATERS] {program_doc}: heaters can not be read from the documentation: {ex}")
        return False
    if not heaters_on and not heaters_off:
        return True
    das = owner.tester.das
    start = time()
    on_values = off_values = None
    while True:
        try:
            on_values, off_values = _read(das, heaters_on), _read(das, heaters_off)
            if _as_documented(on_values, off_values):
                _report(owner, f"Heaters turned on as documented after {time() - start:.0f}s {program_doc}")
                return True
        except Exception as ex:
            print(f"[HEATERS] DAS read failed: {ex}")
        if time() - start >= timeout:
            _report(
                owner,
                f"Heaters not as documented in {timeout}s {program_doc}: "
                f"ON {heaters_on} read {on_values}, OFF {heaters_off} read {off_values}",
            )
            return False
        sleep(interval)
