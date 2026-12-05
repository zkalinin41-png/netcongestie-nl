"""Small text helpers shared by search, feeds, and the CLI."""

from __future__ import annotations

import re
import unicodedata

_PC6 = re.compile(r"^(\d{4})([a-z]{2})$")
_PC4 = re.compile(r"^\d{4}$")
_APOSTROPHES = ("'", "'", "`", "\u00b4", "\u2019", "\u2018")


def fold(value: str) -> str:
    """Case-fold and treat apostrophe variants as the same character."""

    text = unicodedata.normalize("NFC", value).casefold()
    for char in _APOSTROPHES:
        text = text.replace(char, "'")
    return " ".join(text.split())


def classify_query(query: str) -> tuple[str, str]:
    """Return ``pc4``, ``pc6``, or ``text`` and the lookup key.

    A PC6 such as ``3011 AB`` is stored as its postcode4. The colour on that
    postcode4 is a rollup, not a measurement of the two letters.
    """

    compact = fold(query).replace(" ", "")
    pc6 = _PC6.fullmatch(compact)
    if pc6 is not None:
        return "pc6", pc6.group(1)
    if _PC4.fullmatch(compact):
        return "pc4", compact
    return "text", fold(query)


def slugify(value: str) -> str:
    chars = [char.lower() if char.isalnum() else "-" for char in value]
    slug = "".join(chars).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug or "unknown"


def as_str(value: object) -> str | None:
    if isinstance(value, str) and value.strip():
        return value
    return None


def as_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def as_number(value: object) -> int | float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value
    return None
