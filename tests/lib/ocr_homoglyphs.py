"""Compare OCR texts without differences the display does not show or the OCR can not tell apart.

- The OCR reads the Cyrillic 'Х:М' of the Serbian display as the Latin 'X:M'. The characters are different,
  the display shows the same picture, so they must not count as a wrong text.
- It also reads the Ukrainian 'і', 'ї' as 'и' ('решітка' -> 'решитка'), 'ш' as 'W' and the typographic
  apostrophe as a straight one; the en dash, em dash and minus sign as a hyphen.
- Spaces around '+', '-' and '/' and next to Chinese or Japanese characters are not read reliably ('顶部外圈 + 风扇'
  is read as '顶部外圈+风扇', 'A – B' as 'A-B', 'куски/ломтики' as 'куски/ ломтики').
- A long text that does not fit the display is cut and ends with '..'; only the shown part is compared.
  The OCR often does not read the dots: a long read text that is the start of the documentation text is accepted.
- A path whose beginning the display replaced with '| ...' is compared with the end of the documentation text.
"""
import re
from difflib import SequenceMatcher

from tester.helpers import unittest_addons

# letters that look like (or are mixed up with) a Latin letter or each other (lower case, the texts are lowered
# first); every letter of a group becomes the same character
_CYRILLIC_TO_LATIN = str.maketrans({
    "а": "a", "в": "b", "ь": "b", "с": "c", "е": "e", "ё": "e", "є": "e", "н": "h", "к": "k", "м": "m",
    "о": "o", "р": "p", "т": "t", "х": "x", "у": "y", "ш": "w", "ѕ": "s", "ԁ": "d", "ɡ": "g", "ј": "j",
    "и": "i", "й": "i", "і": "i", "ї": "i", "ґ": "г",
    "’": "'", "ʼ": "'", "`": "'", "´": "'", "′": "'",
    "–": "-", "—": "-", "−": "-", "‐": "-", "‑": "-", "‒": "-",
})
_AROUND_PLUS = re.compile(r"\s*\+\s*")
_AROUND_HYPHEN = re.compile(r"\s*-\s*")
_AROUND_SLASH = re.compile(r"\s*/\s*")
_DEGREE_CELSIUS = re.compile(r"\s*(?:℃|°\s*c(?![a-z])|°)")  # the display shows '30 °C', the documentation has '30°'
_CJK = "\u2e80-\u9fff\u3040-\u30ff\uff00-\uffef"  # Chinese, Japanese kana and full width forms
_NEXT_TO_CJK = re.compile(rf"(?<=[{_CJK}])\s+|\s+(?=[{_CJK}])")


def same_looking(text):
    text = str(text).lower().translate(_CYRILLIC_TO_LATIN).replace("|", " ")
    text = _DEGREE_CELSIUS.sub("°", text)
    text = _AROUND_HYPHEN.sub(" ", _AROUND_PLUS.sub("+", text))
    text = re.sub(r"\s+", " ", _AROUND_SLASH.sub("/", text)).strip()
    return _NEXT_TO_CJK.sub("", text)


MIN_CUT_PREFIX = 8
MIN_SHOWN_TEXT = 30  # shortest read text that may be a shown part of a longer documentation text
MIN_SHOWN_RATIO = 0.7  # part of the documentation text that has to be shown
_CUT_END = re.compile(r"\s*(?:\.{2,}|…)$")
_CUT_MIDDLE = re.compile(r"^(.+?)\s*(?:\.{2,}|…)\s*(\S.*)$")
MIN_CUT_TAIL = 3
_SINGLE_DOT_END = re.compile(r"(?<=\w)\.$")


def _cut_prefix(text):
    """Text shown by the display without the trailing '..' (None if the text is not cut)."""
    match = _CUT_END.search(text)
    return text[:match.start()] if match else None


def _middle_cut_pair(cut_text, other):
    """Texts to compare when the display cut a word in the middle of a line ('Kousky meruněk/ brosk.. dušené').

    Only the shown beginning and end are compared with the beginning and the end of the other text.
    """
    match = _CUT_MIDDLE.match(cut_text)
    if not match or _CUT_END.search(cut_text) or ".." in other or "…" in other:
        return None
    head, tail = match.group(1), match.group(2)
    if len(head) < MIN_CUT_PREFIX or len(tail) < MIN_CUT_TAIL or len(other) <= len(head) + len(tail):
        return None
    return head + tail, other[:len(head)] + other[-len(tail):]


_LEADING_CUT = re.compile(r"^[\s|.…]+(?=\S)")
MIN_LEADING_REST = 15


def _leading_cut_pair(cut_text, other):
    """Texts to compare when the display replaced the beginning of a path with '...' ('| ... | A | B').

    The shown text is compared with the end of the other text; the OCR reads the '| ...' as a few dots.
    """
    match = _LEADING_CUT.match(cut_text)
    if not match or _LEADING_CUT.match(other):
        return None
    rest = cut_text[match.end():]
    if len(rest) < MIN_LEADING_REST or len(other) <= len(rest) + 3:
        return None
    # the other text may have a few characters more or less (separators the cleaning removed)
    ends = [other[-length:] for length in range(len(rest) - 3, len(rest) + 4) if length > 0]
    return rest, max(ends, key=lambda end: SequenceMatcher(None, rest, end).ratio())


def cut_text_pair(text1, text2):
    """Compare only the part of two texts that both show when the display cut a long text.

    - One text ends with '..' (the display cut the text, or the documentation itself ends with '...'): compare
      the shorter text with the start of the other one.
    - No text ends with '..' but the read text (text1) is the start of the documentation text (text2); the OCR
      does not read the small dots of the cut text. It must be long and show most of the documentation text.
    The part that is compared has to be long enough, so a short or different text is never accepted just because
    it begins the same.
    """
    cut1, cut2 = _cut_prefix(text1), _cut_prefix(text2)
    if cut1 is None and cut2 is None:
        for cut_text, other, read_first in ((text1, text2, True), (text2, text1, False)):
            for make_pair in (_middle_cut_pair, _leading_cut_pair):
                pair = make_pair(cut_text, other)
                if pair:
                    return pair if read_first else pair[::-1]
        single_dot = _SINGLE_DOT_END.search(text1)
        # the OCR reads the '..' of a cut text as one dot, a sentence of the documentation ends with a dot too
        if single_dot and not text2.endswith(".") and len(text2) > single_dot.start() >= MIN_CUT_PREFIX:
            return text1[:single_dot.start()], text2[:single_dot.start()]
        if MIN_SHOWN_TEXT <= len(text1) < len(text2) and len(text1) >= MIN_SHOWN_RATIO * len(text2):
            return text1, text2[:len(text1)]
        return text1, text2
    if cut1 is not None and cut2 is not None:
        return text1, text2
    cut, other = (cut1, text2) if cut1 is not None else (cut2, text1)
    if len(cut) < MIN_CUT_PREFIX:
        return text1, text2
    if len(other) > len(cut):
        new_cut, new_other = cut, other[:len(cut)]
    elif len(other) >= MIN_CUT_PREFIX and len(other) * 2 >= len(cut):
        new_cut, new_other = cut[:len(other)], other
    else:
        return text1, text2
    return (new_cut, new_other) if cut1 is not None else (new_other, new_cut)


def install_ocr_homoglyphs():
    case = unittest_addons.TestCase
    original = case.get_similarity
    if getattr(original, "_homoglyphs", False):
        return

    def get_similarity(self, text1, text2):
        return original(self, *cut_text_pair(same_looking(text1), same_looking(text2)))

    get_similarity._homoglyphs = True
    case.get_similarity = get_similarity
