"""Skill taxonomy used for requirement extraction and evidence mapping.

Each entry maps a canonical skill name to a category and the surface forms
that count as the same skill. Matching is word bounded and case insensitive,
so short names do not fire inside longer words. Ambiguous bare forms are
left out on purpose. The verb form of Go, for example, is not listed; only
golang counts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    name: str
    category: str
    aliases: tuple[str, ...]


_RAW: dict[str, tuple[str, tuple[str, ...]]] = {
    # Languages
    "python": ("language", ()),
    "java": ("language", ()),
    "javascript": ("language", ("js",)),
    "typescript": ("language", ("ts",)),
    "go": ("language", ("golang",)),
    "rust": ("language", ()),
    "scala": ("language", ()),
    "kotlin": ("language", ()),
    "swift": ("language", ()),
    "ruby": ("language", ()),
    "php": ("language", ()),
    "c++": ("language", ("cpp",)),
    "c#": ("language", ("csharp",)),
    "sql": ("language", ()),
    "html": ("language", ()),
    "css": ("language", ()),
    # Frameworks and runtimes
    "react": ("framework", ("react.js", "reactjs")),
    "angular": ("framework", ()),
    "vue": ("framework", ("vue.js", "vuejs")),
    "node.js": ("framework", ("nodejs",)),
    "django": ("framework", ()),
    "flask": ("framework", ()),
    "fastapi": ("framework", ()),
    "spring boot": ("framework", ()),
    "rails": ("framework", ("ruby on rails",)),
    ".net": ("framework", ("dotnet",)),
    # Data stores and streaming
    "postgresql": ("data", ("postgres",)),
    "mysql": ("data", ()),
    "mongodb": ("data", ("mongo",)),
    "redis": ("data", ()),
    "elasticsearch": ("data", ()),
    "kafka": ("data", ("apache kafka",)),
    "spark": ("data", ("apache spark", "pyspark")),
    "hadoop": ("data", ()),
    "airflow": ("data", ("apache airflow",)),
    "dbt": ("data", ()),
    "snowflake": ("data", ()),
    "bigquery": ("data", ()),
    "databricks": ("data", ()),
    "delta lake": ("data", ()),
    "data modeling": ("data", ("data modelling",)),
    "etl": ("data", ("extract transform load",)),
    "data pipelines": ("data", ("data pipeline",)),
    # Cloud and platform
    "aws": ("cloud", ("amazon web services",)),
    "azure": ("cloud", ("microsoft azure",)),
    "gcp": ("cloud", ("google cloud", "google cloud platform")),
    "docker": ("platform", ()),
    "kubernetes": ("platform", ("k8s",)),
    "terraform": ("platform", ()),
    "ansible": ("platform", ()),
    "jenkins": ("platform", ()),
    "github actions": ("platform", ()),
    "ci/cd": ("platform", ("continuous integration", "continuous delivery")),
    "git": ("platform", ()),
    "linux": ("platform", ()),
    "prometheus": ("platform", ()),
    "grafana": ("platform", ()),
    # Machine learning and analytics
    "machine learning": ("ml", ()),
    "deep learning": ("ml", ()),
    "natural language processing": ("ml", ("nlp",)),
    "large language models": ("ml", ("llm", "llms", "large language model")),
    "retrieval augmented generation": ("ml", ("rag",)),
    "pytorch": ("ml", ()),
    "tensorflow": ("ml", ()),
    "scikit-learn": ("ml", ("sklearn",)),
    "pandas": ("ml", ()),
    "numpy": ("ml", ()),
    "statistics": ("analytics", ("statistical analysis",)),
    "a/b testing": ("analytics", ("ab testing", "a/b tests")),
    "feature engineering": ("ml", ()),
    "mlops": ("ml", ("model deployment",)),
    "mlflow": ("ml", ()),
    "tableau": ("analytics", ()),
    "power bi": ("analytics", ()),
    "excel": ("analytics", ()),
    "data visualization": ("analytics", ("data visualisation",)),
    # Engineering practice
    "rest api": ("practice", ("rest apis", "restful api", "restful apis")),
    "graphql": ("practice", ()),
    "microservices": ("practice", ("microservices architecture",)),
    "system design": ("practice", ()),
    "distributed systems": ("practice", ()),
    "unit testing": ("practice", ("unit tests",)),
    "integration testing": ("practice", ("integration tests",)),
    "agile": ("practice", ()),
    "scrum": ("practice", ()),
    "communication": ("practice", ()),
    "leadership": ("practice", ()),
    "mentoring": ("practice", ()),
}

SKILLS: dict[str, Skill] = {
    name: Skill(name=name, category=category, aliases=(name,) + aliases)
    for name, (category, aliases) in _RAW.items()
}


def _pattern(surface: str) -> re.Pattern[str]:
    escaped = re.escape(surface.lower())
    return re.compile(r"(?<![a-z0-9])" + escaped + r"(?![a-z0-9])")


_PATTERNS: dict[str, re.Pattern[str]] = {
    surface: _pattern(surface)
    for skill in SKILLS.values()
    for surface in skill.aliases
}


def find_surface(text_lower: str, skill: Skill) -> str | None:
    """Return the surface form of skill present in lowered text, if any.

    Longer forms win so postgresql is reported over a shorter alias when
    both appear on the same line.
    """
    for surface in sorted(skill.aliases, key=len, reverse=True):
        if _PATTERNS[surface].search(text_lower):
            return surface
    return None


def skills_in(text: str) -> list[tuple[Skill, str]]:
    """Return every skill mentioned in text with the surface form used."""
    lowered = text.lower()
    found: list[tuple[Skill, str]] = []
    for skill in SKILLS.values():
        surface = find_surface(lowered, skill)
        if surface is not None:
            found.append((skill, surface))
    return found


def category_of(name: str) -> str:
    skill = SKILLS.get(name)
    return skill.category if skill else "other"
