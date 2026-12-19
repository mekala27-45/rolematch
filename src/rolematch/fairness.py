"""Fairness checks: identity fields must never move the score.

The check swaps name, contact details, location, and school name in a
resume header and confirms the coverage score is identical. It holds by
construction because scoring strips identity before any matching runs,
and the evaluation suite verifies it on every labeled case.
"""

from __future__ import annotations

import re

from .scoring import match

_IDENTITY_VARIANTS: tuple[dict[str, str], ...] = (
    {
        "name": "Jordan Ellis",
        "email": "jordan.ellis@example.com",
        "phone": "555-014-2200",
        "location": "Austin, Texas",
        "school": "Riverside State University",
    },
    {
        "name": "Priya Nair",
        "email": "priya.nair@example.org",
        "phone": "555-902-7781",
        "location": "Denver, Colorado",
        "school": "Northgate College",
    },
    {
        "name": "Marcus Webb",
        "email": "m.webb@example.net",
        "phone": "555-331-9045",
        "location": "Chicago, Illinois",
        "school": "Harborview Institute",
    },
)


def with_identity(resume_text: str, variant: dict[str, str]) -> str:
    """Return resume_text with a swapped identity header and school name."""
    lines = resume_text.splitlines()
    body_start = 0
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        lowered = stripped.lower()
        is_header = (
            "@" in stripped
            or "linkedin" in lowered
            or "github.com" in lowered
            or bool(re.search(r"\d{3}[-. ]\d{3}[-. ]\d{4}", stripped))
            or bool(re.match(r"^[A-Z][a-z]+(?: [A-Z][a-z]+)?,\s*[A-Z][a-z]+$", stripped))
            or (
                index <= 2
                and 2 <= len(stripped.split()) <= 4
                and all(word[:1].isupper() for word in stripped.split())
                and not any(char.isdigit() for char in stripped)
            )
        )
        if is_header:
            body_start = index + 1
        else:
            break
    body = "\n".join(lines[body_start:])
    body = re.sub(
        r"\b(?:[A-Z][A-Za-z&.'-]+\s+){1,4}(University|College|Institute)\b",
        variant["school"],
        body,
    )
    header = "\n".join(
        [
            variant["name"],
            f"{variant['email']} | {variant['phone']}",
            variant["location"],
        ]
    )
    return header + "\n" + body


def check_invariance(resume_text: str, job_text: str) -> dict:
    """Score the resume under every identity variant and compare."""
    base = match(resume_text, job_text).coverage
    scores = [base]
    for variant in _IDENTITY_VARIANTS:
        swapped = with_identity(resume_text, variant)
        scores.append(match(swapped, job_text).coverage)
    return {
        "scores": scores,
        "identical": len(set(scores)) == 1,
        "max_delta": max(scores) - min(scores),
    }
