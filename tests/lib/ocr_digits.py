"""Read digit-only areas (time, level, temperature) with the English recognizer in every language.

The Cyrillic recognizers read a lone '3' as the letter 'з'/'р'. The digit filter then drops the letter and the
area is read as empty, although the display shows the right number.
"""
from tester.helpers.unittest_addons import paddle_reader

_digit_readers = {}


def install_digit_reader():
    reader_class = paddle_reader.PaddleReader
    original = reader_class.readtext
    if getattr(original, "_digit_reader", False):
        return

    def readtext(self, image, *args, **kwargs):
        if kwargs.get("allowlist") and self.lang != "en":
            reader = _digit_readers.get("en")
            if reader is None:
                reader = _digit_readers["en"] = paddle_reader.get_reader("en")
            return original(reader, image, *args, **kwargs)
        return original(self, image, *args, **kwargs)

    readtext._digit_reader = True
    reader_class.readtext = readtext
