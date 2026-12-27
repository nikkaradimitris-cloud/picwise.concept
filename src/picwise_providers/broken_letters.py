"""The letters of a title that a shop's file broke, mended: UTF-8 read as Windows' letters, once or more.

Finediam's rings stood on the cards as "Engagement Ring â€” 9K/18K Gold & Platinum" and "Marquise Cut ... with PavÃ© Setting"
(2026-12-27, seen on the look of the searches; a ring of £3,000 looks like a careless shop's). `brand_list.mend_letters` reads a
whole name again and leaves one alone that holds any other letter; a title is long, so here each broken letter is read by itself.

Only the marks that such a reading leaves are touched ("Ã", "Â", "Ä", "Å" with one more, "â" with two): "NESCAFÉ®" and "20°C" stay.
"""
from __future__ import annotations

import re

# What a byte from 0x80 to 0xBF looks like when it is read as Windows' letters, or as Latin ones where Windows has none.
_AFTER = "".join(
    dict.fromkeys(
        character
        for byte in range(0x80, 0xC0)
        for character in (bytes([byte]).decode("cp1252", errors="ignore"), bytes([byte]).decode("latin-1"))
        if character
    )
)
_BROKEN_RE = re.compile(rf"[ÂÃÄÅ][{re.escape(_AFTER)}]|â[{re.escape(_AFTER)}]{{2}}")
# Broken, read again and written in small letters between: nothing reads it back, and no word has the two together.
_LOWERED = (("ã©", "é"), ("ã¨", "è"), ("ã¶", "ö"), ("ã¼", "ü"))
# "4 × 2mm" broken three times, with letters lost on the way.
_TIMES_RE = re.compile(r"(?<=\d) ?\u00c3\u00c6\u2019\u00e2\u20ac\u00e2\u20ac\u201d? ?(?=\d)")


def _byte(character: str) -> bytes:
    try:
        return character.encode("cp1252")
    except UnicodeEncodeError:
        return character.encode("latin-1")


def _read_again(match: re.Match[str]) -> str:
    try:
        return b"".join(_byte(character) for character in match.group()).decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return match.group()


def with_letters_mended(text: str) -> str:
    """`text` with its broken letters as the shop wrote them; any other text as it is."""
    if text.isascii():
        return text
    mended = text
    # Some files were broken twice, and "PavÃƒÂ£Ã‚Â©" three times.
    for _ in range(3):
        again = _BROKEN_RE.sub(_read_again, mended)
        if again == mended:
            break
        mended = again
    mended = _TIMES_RE.sub(" \u00d7 ", mended)
    if mended != text:
        for lowered, letter in _LOWERED:
            mended = mended.replace(lowered, letter)
        mended = " ".join(mended.split())
    return mended
