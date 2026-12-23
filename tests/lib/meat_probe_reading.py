import re
from time import sleep

_RETRY_EXPOSURES = (-5, -4, -6, -7, -3)  # an empty read is often a wrong exposure of the display


def _screenshot_html(image):
    try:
        import numpy as np
        from tester.helpers.unittest_addons import numpy_array2html_image

        return numpy_array2html_image(np.asarray(image))
    except Exception:
        return ""


def meat_probe_after_steps(program_data, steps):
    """Meat probe temperature after `steps` presses of the minus key from the maximum (the tests set the
    maximum just before), kept inside the documented range. Known, so the display needs no raw OCR."""
    low, high = int(program_data["probe_min"]), int(program_data["probe_max"])
    step = int(program_data.get("probe_step") or 1)
    return str(max(low, high - steps * step))


def read_meat_probe_temp(test, im, low, high, area="temp_meat_idle", attempts=5):
    """Digits of the set meat probe temperature; a reading out of the documented range is read again,
    with another exposure each time. When it can not be read the error goes to the report (with the display,
    to see what was there) and the maximum is returned, so the test goes on with the other systems."""
    reads = []
    for attempt in range(attempts):
        if attempt:
            sleep(0.5)
            im = test.grab_image(set_exposure=_RETRY_EXPOSURES[attempt % len(_RETRY_EXPOSURES)])
        text = test.get_text(test.crop_image(im, ["meat_probe", area]))
        digits = re.sub(r"\D", "", str(text))
        reads.append(str(text).strip())
        if digits and low <= int(digits) <= high:
            return digits
    with test.subTest(msg=f"Meat probe temperature could not be read from '{area}'"):
        raise AssertionError(
            f"Meat probe temperature {low}..{high} could not be read from '{area}', reads: {reads}\n"
            f"{_screenshot_html(test.crop_image(im, ['meat_probe', area]))}\n"
            f"{_screenshot_html(im)}"
        )
    return str(high)
