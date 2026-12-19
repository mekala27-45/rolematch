"""Requirement extraction from job description text.

Weights are explainable and come from the wording around each skill:
required wording weighs 2.0, plain mentions weigh 1.0, preferred wording
weighs 0.5. A stated years floor adds 10 percent per year, capped at
five years. Section headers set the mode for the lines under them until
the next header. When a skill appears more than once, the highest weight
occurrence wins and keeps its source line.
"""

from __future__ import annotations

import re

from .models import Requirement
from .taxonomy import skills_in
from .text import split_lines

_REQUIRED_WORDS = ("required", "must have", "must-have", "essential", "mandatory")
_PREFERRED_WORDS = ("preferred", "nice to have", "nice-to-have", "a plus", "bonus")
_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years|yrs)\b", re.IGNORECASE)


def _section_mode(line_lower: str, current: float) -> float:
    stripped = line_lower.strip().rstrip(":")
    is_header = line_lower.rstrip().endswith(":") or len(stripped.split()) <= 4
    if not is_header:
        return current
    if any(word in stripped for word in ("preferred", "nice to have", "bonus")):
        return 0.5
    if any(
        word in stripped
        for word in ("requirement", "qualification", "must have", "what you bring")
    ):
        return 2.0
    if any(
        word in stripped
        for word in ("responsibilit", "about", "overview", "what you will do", "role")
    ):
        return 1.0
    return current


def _line_weight(line_lower: str, section_mode: float) -> tuple[float, str]:
    if any(word in line_lower for word in _PREFERRED_WORDS):
        return 0.5, "preferred wording on the line"
    if any(word in line_lower for word in _REQUIRED_WORDS):
        return 2.0, "required wording on the line"
    if section_mode != 1.0:
        label = "required section" if section_mode > 1.0 else "preferred section"
        return section_mode, label
    return 1.0, "plain mention"


def extract_requirements(job_text: str) -> list[Requirement]:
    best: dict[str, Requirement] = {}
    mode = 1.0
    for _number, line in split_lines(job_text):
        lowered = line.lower()
        mode = _section_mode(lowered, mode)
        found = skills_in(line)
        if not found:
            continue
        base_weight, rationale = _line_weight(lowered, mode)
        years_match = _YEARS.search(line)
        min_years = int(years_match.group(1)) if years_match else None
        weight = base_weight
        if min_years:
            weight = base_weight * (1.0 + 0.1 * min(min_years, 5))
            rationale = f"{rationale}, {min_years}+ years stated"
        for skill, surface in found:
            candidate = Requirement(
                skill=skill.name,
                category=skill.category,
                weight=round(weight, 4),
                source_line=line,
                surface=surface,
                min_years=min_years,
                rationale=rationale,
            )
            existing = best.get(skill.name)
            if existing is None or candidate.weight > existing.weight:
                best[skill.name] = candidate
    return sorted(best.values(), key=lambda item: (-item.weight, item.skill))
