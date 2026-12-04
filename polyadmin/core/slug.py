from __future__ import annotations

import re
import unicodedata

CYRILLIC_ASCII = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}  # fmt: skip

_NON_SLUG = re.compile(r"[^\w]+", re.UNICODE)


def slugify(value: str) -> str:
    # Mirrors the client-side rule so browser and server slugs agree.
    return _slugify(_transliterate(value))


def slugify_unicode(value: str) -> str:
    return _slugify(value)


def _slugify(value: str) -> str:
    # \w keeps the underscore, which is not slug punctuation here.
    return _NON_SLUG.sub("-", value.lower().replace("_", "-")).strip("-")


def _transliterate(value: str) -> str:
    mapped = "".join(CYRILLIC_ASCII.get(ch.lower(), ch) for ch in value)
    decomposed = unicodedata.normalize("NFD", mapped)
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return "".join(ch for ch in without_marks if ch.isascii())
