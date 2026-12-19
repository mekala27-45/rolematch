"""Core data types shared across the matching pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Requirement:
    skill: str
    category: str
    weight: float
    source_line: str
    surface: str
    min_years: int | None = None
    rationale: str = ""


@dataclass(frozen=True)
class Evidence:
    requirement: Requirement
    strength: float
    status: str  # strong, partial, weak, or missing
    line: str | None
    line_number: int | None
    surface: str | None
    reasons: tuple[str, ...] = ()

    @property
    def matched(self) -> bool:
        return self.strength >= 0.5


@dataclass(frozen=True)
class UnsupportedClaim:
    line: str
    line_number: int
    skill: str | None
    reason: str


@dataclass(frozen=True)
class Suggestion:
    skill: str
    kind: str  # mirror_term, add_detail, add_metric, adjacent, no_evidence
    text: str
    evidence_line: str | None = None


@dataclass(frozen=True)
class MatchResult:
    coverage: float
    matched_fraction: float
    evidence: tuple[Evidence, ...]
    gaps: tuple[Evidence, ...]
    unsupported: tuple[UnsupportedClaim, ...]
    suggestions: tuple[Suggestion, ...]
    total_weight: float = 0.0

    @property
    def matched(self) -> tuple[Evidence, ...]:
        return tuple(item for item in self.evidence if item.matched)

    def to_dict(self) -> dict:
        return {
            "coverage": round(self.coverage, 4),
            "matched_fraction": round(self.matched_fraction, 4),
            "total_weight": round(self.total_weight, 4),
            "requirements": [
                {
                    "skill": item.requirement.skill,
                    "category": item.requirement.category,
                    "weight": round(item.requirement.weight, 4),
                    "min_years": item.requirement.min_years,
                    "job_line": item.requirement.source_line,
                    "status": item.status,
                    "strength": round(item.strength, 4),
                    "evidence_line": item.line,
                    "evidence_line_number": item.line_number,
                    "reasons": list(item.reasons),
                }
                for item in self.evidence
            ],
            "gaps": [item.requirement.skill for item in self.gaps],
            "unsupported_claims": [
                {
                    "line": claim.line,
                    "line_number": claim.line_number,
                    "skill": claim.skill,
                    "reason": claim.reason,
                }
                for claim in self.unsupported
            ],
            "suggestions": [
                {
                    "skill": suggestion.skill,
                    "kind": suggestion.kind,
                    "text": suggestion.text,
                    "evidence_line": suggestion.evidence_line,
                }
                for suggestion in self.suggestions
            ],
        }


@dataclass
class RunRecord:
    run_id: str
    created_at: str
    coverage: float
    matched: int
    gaps: int
    resume_hash: str
    job_hash: str
    rows: list[dict] = field(default_factory=list)
