"""Standby check by the clock on the display (instead of an LED), shared by bio21Prem and bio24."""
import os
import re
from datetime import datetime
from time import sleep, time

import cv2
import numpy as np
from tester.helpers.unittest_addons import ocr_to_string

_CLOCK_SEPARATED = re.compile(r'(?<!\d)([01]?\d|2[0-3])\s*[:.;,!|]\s*([0-5][ \t]*\d)(?!\d)')
_CLOCK_COMPACT = re.compile(r'(?<!\d)([01]\d|2[0-3])\s?([0-5]\d)(?!\d)')
_OCR_DIGIT_FIX = str.maketrans({'O': '0', 'o': '0', 'D': '0', 'Q': '0', 'l': '1', 'I': '1', '|': '1', 'S': '5', 'B': '8'})


def find_clock(text):
    """Return 'H:MM', tolerating OCR digit confusions, a lost colon and spaces between minute digits."""
    for candidate in (text, text.translate(_OCR_DIGIT_FIX)):
        for pattern in (_CLOCK_SEPARATED, _CLOCK_COMPACT):
            match = pattern.search(candidate)
            if match:
                minutes = "".join(match.group(2).split())
                return f"{match.group(1)}:{minutes}"
    return None


class ClockCheckMixin:
    """`clock_on_display` for a test case with grab_image, set_language, readerEasyOcr and device.button[0]."""

    def _clock_variants(self, image):
        # whole display, in several renderings: segment/dot-matrix clocks often fail on the raw frame
        img = np.asarray(image)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        big = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        otsu = cv2.threshold(big, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        to_bgr = lambda g: cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)
        return [
            ("full", img),
            ("gray3x", to_bgr(big)),
            ("inv3x", to_bgr(255 - big)),
            ("otsu3x", to_bgr(otsu)),
            ("otsu_inv3x", to_bgr(255 - otsu)),
        ]

    def _clock_easyocr(self, variants):
        try:
            if not self.set_language("EN"):
                return None
            for name, img in variants:
                if name not in ("full", "inv3x"):
                    continue
                parts = self.readerEasyOcr.readtext(np.ascontiguousarray(img), detail=0, paragraph=False)
                text = " ".join(parts)
                print(f'  easyocr[{name}]: {text!r}')
                clock = find_clock(text)
                if clock:
                    return clock
        except Exception as ex:
            print(f'  easyocr failed: {ex.__class__.__name__}: {ex}')
        return None

    def _clock_slow_check(self, image):
        """All renderings of one frame with tesseract, then the OCR reader; slow, so it is the last resort."""
        variants = self._clock_variants(image)
        for name, img in variants[1:]:  # the plain frame was already read
            text = ocr_to_string(img)
            clock = find_clock(text)
            print(f'  tesseract[{name}]: {text!r}')
            if clock:
                print(f'  clock detected: {clock} ({name})')
                return True
        clock = self._clock_easyocr(variants)
        if clock:
            print(f'  clock detected: {clock} (easyocr)')
            return True
        return False

    def clock_on_display(self, exposure=-3, max_attempts=3, quick_polls=2):
        """True when the display shows the clock (standby).

        Try quick polls at the requested exposure, then sweep -1 through -7 before pressing the power key.
        Stop at the first clock. Slow renderings and the OCR reader run only once, on the last default-exposure frame.
        """
        started = time()
        images = []
        exposures = [exposure] * quick_polls + [-ex for ex in range(1, 8) if -ex != exposure]
        for attempt in range(max_attempts):
            for poll, frame_exposure in enumerate(exposures):
                image = self.grab_image(set_exposure=frame_exposure)
                images.append(image)
                if frame_exposure == exposure:
                    fallback_image = image
                frame = np.asarray(image)
                text = ocr_to_string(frame)
                clock = find_clock(text)
                print(f'clock_on_display {attempt + 1}/{max_attempts}.{poll + 1}: shape={frame.shape} '
                      f'exposure={frame_exposure} mean={float(np.mean(frame)):.1f} tesseract: {text!r}')
                if clock:
                    print(f'  clock detected: {clock} ({time() - started:.1f}s)')
                    return True
                if poll < quick_polls - 1:
                    sleep(0.5)
            if attempt < max_attempts - 1:
                self.tester.device.button[0].push()
                sleep(1.5)
        if self._clock_slow_check(fallback_image):
            print(f'  clock found by the slow check ({time() - started:.1f}s)')
            return True
        print(f'  clock not found ({time() - started:.1f}s)')
        self._dump_clock_images(images[-3:])
        return False

    def _dump_clock_images(self, images):
        folder = os.path.join(os.getcwd(), "clock_debug")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            os.makedirs(folder, exist_ok=True)
            for index, image in enumerate(images, 1):
                path = os.path.join(folder, f"{stamp}_{index}.png")
                cv2.imwrite(path, np.asarray(image))
            print(f"clock_on_display: images saved to {folder}")
        except Exception as ex:
            print(f"clock_on_display: could not save images: {ex}")
