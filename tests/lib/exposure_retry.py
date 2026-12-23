"""A text that does not match the documentation is read again with other exposure times before it is reported.

After a language change a text is sometimes too bright or too dark for the exposure the test planned. The display is
grabbed again with the other exposures; only when no exposure reads the text right, the first (planned) read is
reported, so the report has one error and not one for every grab.

`ExposureTracker` remembers with which exposure a picture was grabbed and how it was cropped, because
`compare_text` gets the cropped picture only.
"""
from collections import OrderedDict

EXPOSURES = (-3, -2, -5, -6, -4)  # tried in this order, the planned one is skipped
_REMEMBERED = 8


class ExposureTracker:
    def __init__(self):
        self._grabs = OrderedDict()  # id(full picture) -> (picture, exposure)
        self._crops = OrderedDict()  # id(cropped picture) -> (cropped, crop arguments, crop keywords, exposure)

    @staticmethod
    def _remember(store, key, value):
        store[key] = value
        while len(store) > _REMEMBERED:
            store.popitem(last=False)

    def grabbed(self, image, args, kwargs):
        exposure = kwargs.get("set_exposure", args[0] if args else None)
        self._remember(self._grabs, id(image), (image, exposure))

    def cropped(self, image, args, kwargs, result):
        entry = self._grabs.get(id(image))
        if entry is not None and entry[0] is image and entry[1] is not None:
            self._remember(self._crops, id(result), (result, args, kwargs, entry[1]))

    def context(self, result):
        entry = self._crops.get(id(result))
        return entry if entry is not None and entry[0] is result else None


def other_exposure_reads(owner, im_read):
    """(exposure, cropped picture) of the same area grabbed with the other exposures."""
    tracker = owner.__dict__.get("_exposure_tracker")
    context = tracker.context(im_read) if tracker is not None else None
    if context is None:
        return
    _, args, kwargs, planned = context
    for exposure in EXPOSURES:
        if exposure == planned:
            continue
        try:
            image = owner.grab_image(set_exposure=exposure)
            if image is None:
                continue
            yield exposure, owner.crop_image(image, *args, **kwargs)
        except Exception as ex:
            print(f"[EXPOSURE] grab with {exposure} failed: {ex}", flush=True)


def read_right_with_other_exposure(owner, im_read, compare):
    """True when one of the other exposures reads the text right; `compare(picture)` raises on a wrong read."""
    for exposure, image in other_exposure_reads(owner, im_read):
        try:
            compare(image)
        except Exception:
            continue
        print(f"[EXPOSURE] the text was read right with exposure {exposure}", flush=True)
        return True
    return False
