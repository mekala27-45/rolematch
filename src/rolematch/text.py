"""Text handling: line splitting and identity stripping.

Identity stripping is the fairness core. Name, contact details, location,
and school names are removed before any scoring runs, so changing only
those fields cannot move the score. Degree words stay, since a degree can
be a real requirement; the institution name does not stay.
"""

from __future__ import annotations

import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
_URL = re.compile(r"(https?://|www\.|linkedin\.com|github\.com)", re.IGNORECASE)
_LABEL = re.compile(
    r"^\s*(name|email|phone|mobile|location|address|contact|linkedin|github)\s*:",
    re.IGNORECASE,
)
_SCHOOL = re.compile(
    r"\b(?:[A-Z][A-Za-z&.'-]+\s+){1,4}(University|College|Institute|School)\b"
)
_STATES = (
    "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|"
    "Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|"
    "Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|"
    "Missouri|Montana|Nebraska|Nevada|Hampshire|Jersey|Mexico|York|Carolina|"
    "Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|Tennessee|Texas|"
    "Utah|Vermont|Virginia|Washington|Wisconsin|Wyoming"
)
_CITY_STATE = re.compile(
    r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)?,\s*(?:[A-Z]{2}|(?:" + _STATES + r"))\b"
)


def split_lines(text: str) -> list[tuple[int, str]]:
    """Return (1-based line number, stripped line) for non-empty lines."""
    lines: list[tuple[int, str]] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip().lstrip("-*•").strip()
        if stripped:
            lines.append((number, stripped))
    return lines


def _looks_like_name(line: str) -> bool:
    words = line.split()
    if not 2 <= len(words) <= 4:
        return False
    if any(char.isdigit() for char in line):
        return False
    return all(word[:1].isupper() and word.replace(".", "").isalpha() for word in words)


def is_identity_line(line: str, is_first: bool) -> bool:
    if _EMAIL.search(line) or _URL.search(line) or _LABEL.match(line):
        return True
    if _PHONE.search(line) and sum(char.isdigit() for char in line) >= 10:
        return True
    if is_first and _looks_like_name(line):
        return True
    return False


def strip_identity_from_line(line: str) -> str:
    """Remove school names and city/state pairs inside a kept line."""
    cleaned = _SCHOOL.sub(r"\1", line)
    cleaned = _CITY_STATE.sub("", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,|-")
    return cleaned


def resume_lines(text: str) -> list[tuple[int, str]]:
    """Resume lines that may carry evidence, with identity removed.

    Line numbers refer to the original text so evidence can be pointed
    back at the exact resume line. Returned text has school names and
    city/state pairs removed; the rest is verbatim.
    """
    kept: list[tuple[int, str]] = []
    lines = split_lines(text)
    for index, (number, line) in enumerate(lines):
        if is_identity_line(line, is_first=(index == 0)):
            continue
        cleaned = strip_identity_from_line(line)
        if cleaned:
            kept.append((number, cleaned))
    return kept
