"""Coverage scoring, gap analysis, and rewrite suggestions.

Coverage is the weight share of requirements backed by evidence:
sum(weight * strength) / sum(weight). Suggestions only ever point at
evidence already in the resume. A gap with no evidence gets a plain
statement that there is nothing to rewrite from, never invented work.
"""

from __future__ import annotations

from .evidence import map_evidence, unsupported_claims
from .models import Evidence, MatchResult, Suggestion
from .requirements import extract_requirements


def _suggestions(evidence: list[Evidence]) -> list[Suggestion]:
    by_category: dict[str, list[Evidence]] = {}
    for item in evidence:
        if item.matched:
            by_category.setdefault(item.requirement.category, []).append(item)

    suggestions: list[Suggestion] = []
    for item in evidence:
        skill = item.requirement.skill
        if item.status == "missing":
            adjacent = by_category.get(item.requirement.category, [])
            if adjacent:
                near = adjacent[0]
                suggestions.append(
                    Suggestion(
                        skill=skill,
                        kind="adjacent",
                        text=(
                            f"No evidence for {skill}. Closest related "
                            f"evidence is {near.requirement.skill}. Keep "
                            f"that line prominent and do not claim {skill} "
                            "unless you have real work behind it."
                        ),
                        evidence_line=near.line,
                    )
                )
            else:
                suggestions.append(
                    Suggestion(
                        skill=skill,
                        kind="no_evidence",
                        text=(
                            f"No evidence for {skill} anywhere in the "
                            "resume. There is nothing to rewrite from. "
                            "Add it only after real work exists."
                        ),
                    )
                )
            continue
        if item.surface and item.surface != skill:
            suggestions.append(
                Suggestion(
                    skill=skill,
                    kind="mirror_term",
                    text=(
                        f"Resume says {item.surface} and the job asks for "
                        f"{skill}. Use the job term {skill} in that line "
                        "so the match is visible at a glance."
                    ),
                    evidence_line=item.line,
                )
            )
        if "skills list entry only" in item.reasons:
            suggestions.append(
                Suggestion(
                    skill=skill,
                    kind="add_detail",
                    text=(
                        f"{skill} appears only in a skills list. Move it "
                        "into an experience bullet that shows scope or "
                        "outcome, using work you have actually done."
                    ),
                    evidence_line=item.line,
                )
            )
        elif "metric present" not in item.reasons and item.strength < 1.0:
            suggestions.append(
                Suggestion(
                    skill=skill,
                    kind="add_metric",
                    text=(
                        f"The {skill} line has no metric. If the work had "
                        "a measurable result, add the number to that "
                        "exact line."
                    ),
                    evidence_line=item.line,
                )
            )
    return suggestions


def match(resume_text: str, job_text: str) -> MatchResult:
    requirements = extract_requirements(job_text)
    evidence = map_evidence(requirements, resume_text)
    total_weight = sum(item.requirement.weight for item in evidence)
    earned = sum(item.requirement.weight * item.strength for item in evidence)
    coverage = earned / total_weight if total_weight else 0.0
    matched_count = sum(1 for item in evidence if item.matched)
    matched_fraction = matched_count / len(evidence) if evidence else 0.0
    gaps = tuple(
        sorted(
            (item for item in evidence if not item.matched),
            key=lambda item: -item.requirement.weight,
        )
    )
    return MatchResult(
        coverage=round(coverage, 4),
        matched_fraction=round(matched_fraction, 4),
        evidence=tuple(evidence),
        gaps=gaps,
        unsupported=tuple(unsupported_claims(resume_text)),
        suggestions=tuple(_suggestions(evidence)),
        total_weight=round(total_weight, 4),
    )
