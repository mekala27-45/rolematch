"""Evidence mapping and unsupported claim flags.

Each requirement is mapped to the single strongest resume line that
mentions the skill. Strength is scored from visible signals only: a plain
mention, surrounding context, an action verb, and a metric. A skill that
appears only inside a long comma separated skills list is capped at weak
partial credit, because a list entry is a claim, not evidence of work.
"""

from __future__ import annotations

import re

from .models import Evidence, Requirement, UnsupportedClaim
from .taxonomy import SKILLS, find_surface, skills_in
from .text import resume_lines

_ACTION_VERBS = (
    "built", "designed", "shipped", "led", "improved", "reduced", "increased",
    "launched", "migrated", "implemented", "developed", "delivered", "owned",
    "created", "scaled", "optimized", "maintained", "wrote", "deployed",
)
_METRIC = re.compile(r"(\d|%|\$)")
_CLAIM_WORDS = (
    "expert", "proficient", "extensive experience", "deep expertise",
    "specialist", "mastery", "advanced knowledge", "seasoned",
)
_VAGUE_WORDS = (
    "significantly", "dramatically", "world-class", "world class",
    "best-in-class", "best in class", "huge impact", "massive",
)


def _line_strength(line: str) -> tuple[float, tuple[str, ...]]:
    lowered = line.lower()
    reasons: list[str] = ["skill mentioned"]
    strength = 0.6
    if len(line) >= 60:
        strength += 0.1
        reasons.append("surrounding work context")
    if any(re.search(r"\b" + verb + r"\b", lowered) for verb in _ACTION_VERBS):
        strength += 0.1
        reasons.append("action verb")
    if _METRIC.search(line):
        strength += 0.2
        reasons.append("metric present")
    if line.count(",") >= 4 and not _METRIC.search(line):
        if strength > 0.5:
            strength = 0.5
            reasons = ["skills list entry only"]
    return min(strength, 1.0), tuple(reasons)


def _status(strength: float) -> str:
    if strength >= 0.8:
        return "strong"
    if strength >= 0.5:
        return "partial"
    if strength > 0:
        return "weak"
    return "missing"


def map_evidence(
    requirements: list[Requirement], resume_text: str
) -> list[Evidence]:
    lines = resume_lines(resume_text)
    results: list[Evidence] = []
    for requirement in requirements:
        skill = SKILLS[requirement.skill]
        best: Evidence | None = None
        for number, line in lines:
            surface = find_surface(line.lower(), skill)
            if surface is None:
                continue
            strength, reasons = _line_strength(line)
            candidate = Evidence(
                requirement=requirement,
                strength=round(strength, 4),
                status=_status(strength),
                line=line,
                line_number=number,
                surface=surface,
                reasons=reasons,
            )
            if best is None or candidate.strength > best.strength:
                best = candidate
        if best is None:
            best = Evidence(
                requirement=requirement,
                strength=0.0,
                status="missing",
                line=None,
                line_number=None,
                surface=None,
                reasons=("no resume line mentions this skill",),
            )
        results.append(best)
    return results


def unsupported_claims(resume_text: str) -> list[UnsupportedClaim]:
    """Flag strong claims with no supporting detail anywhere in the resume.

    Two shapes are flagged: an expertise claim for a skill that never
    appears with a metric or action context on any other line, and vague
    impact language with no number attached.
    """
    lines = resume_lines(resume_text)
    supported: set[str] = set()
    for _number, line in lines:
        lowered = line.lower()
        has_detail = bool(_METRIC.search(line)) or any(
            re.search(r"\b" + verb + r"\b", lowered) for verb in _ACTION_VERBS
        )
        if has_detail and line.count(",") < 4:
            for skill, _surface in skills_in(line):
                supported.add(skill.name)

    flags: list[UnsupportedClaim] = []
    for number, line in lines:
        lowered = line.lower()
        if any(word in lowered for word in _CLAIM_WORDS):
            for skill, _surface in skills_in(line):
                claim_only_here = all(
                    other_number == number
                    or find_surface(other_line.lower(), skill) is None
                    or other_line.count(",") >= 4
                    for other_number, other_line in lines
                )
                if skill.name not in supported or claim_only_here:
                    flags.append(
                        UnsupportedClaim(
                            line=line,
                            line_number=number,
                            skill=skill.name,
                            reason=(
                                "expertise claim with no supporting work "
                                "detail elsewhere in the resume"
                            ),
                        )
                    )
        if any(word in lowered for word in _VAGUE_WORDS) and not _METRIC.search(line):
            flags.append(
                UnsupportedClaim(
                    line=line,
                    line_number=number,
                    skill=None,
                    reason="vague impact language with no metric",
                )
            )
    return flags
