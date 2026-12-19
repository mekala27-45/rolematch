"""Model adapter interface.

The shipped adapter is deterministic and offline: requirement extraction,
evidence mapping, and scoring run entirely on local rules, with no
network calls and no keys. A hosted model adapter can implement the same
two methods later, but it would have to return the same shapes and pass
the same evaluation gates, including identity invariance, before its
scores could be trusted next to the deterministic ones.
"""

from __future__ import annotations

from typing import Protocol

from .models import MatchResult, Requirement
from .requirements import extract_requirements
from .scoring import match


class ModelAdapter(Protocol):
    def extract(self, job_text: str) -> list[Requirement]:
        ...

    def score(self, resume_text: str, job_text: str) -> MatchResult:
        ...


class DeterministicAdapter:
    """Offline rule based adapter. Same input, same output, every run."""

    name = "deterministic"

    def extract(self, job_text: str) -> list[Requirement]:
        return extract_requirements(job_text)

    def score(self, resume_text: str, job_text: str) -> MatchResult:
        return match(resume_text, job_text)
