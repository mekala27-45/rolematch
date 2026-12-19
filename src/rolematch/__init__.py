"""rolematch: resume and job description matching with evidence mapping."""

from .adapter import DeterministicAdapter, ModelAdapter
from .analytics import AnalyticsStore
from .fairness import check_invariance
from .models import Evidence, MatchResult, Requirement
from .requirements import extract_requirements
from .scoring import match

__version__ = "0.1.0"

__all__ = [
    "AnalyticsStore",
    "DeterministicAdapter",
    "Evidence",
    "MatchResult",
    "ModelAdapter",
    "Requirement",
    "check_invariance",
    "extract_requirements",
    "match",
]
