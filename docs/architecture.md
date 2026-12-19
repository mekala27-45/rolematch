# Architecture

rolematch is a small pipeline with strict stage boundaries. Each stage
takes plain data in and returns plain data out, which keeps every stage
testable on its own.

## Pipeline

```text
job text
  -> requirements.extract_requirements
  -> list[Requirement] with skill, category, weight, source line

resume text
  -> text.resume_lines (identity stripping, original line numbers kept)
  -> evidence.map_evidence(requirements, resume)
  -> list[Evidence] with strength, status, exact line, reasons

evidence
  -> scoring.match
  -> MatchResult with coverage, gaps, unsupported claims, suggestions

MatchResult
  -> analytics.AnalyticsStore.record (DuckDB)
  -> history and skill aggregate queries
```

## Design decisions

Taxonomy first. Requirement extraction is only as honest as the skill
list behind it, so skills, categories, and aliases live in one module
with word bounded matching. Ambiguous bare forms stay out. The verb
form of Go is the classic trap, so only golang counts for that skill.
Short names never fire inside longer words, which keeps sql out of
mysql and java out of javascript.

Weights from wording. Required, plain, and preferred mentions carry
different weight, and a stated years floor raises weight in a bounded
way. Every requirement keeps its source line and a short rationale, so
a reader can audit why a skill weighed what it weighed.

Evidence over mentions. A skills list entry is capped at partial
credit. Full strength needs context, an action verb, and a metric on
the same line. The reasons list on each evidence record names exactly
which signals fired.

Identity stripping before scoring. Fairness holds by construction
rather than by correction after the fact. Name, contact, location, and
school name never reach the matcher, so they cannot move the score.
Degree words survive because they can be legitimate requirements.

Suggestions never invent. Each suggestion points at a line already in
the resume or states plainly that no evidence exists. Adjacent skill
evidence is named as adjacent, never presented as the missing skill.

Analytics separate from scoring. DuckDB stores run records and
requirement rows for history and aggregate queries. The matching core
imports nothing from the analytics layer, so tests for scoring run fast
and the store can fall back to sqlite3 with the same schema when DuckDB
is absent. Stored rows carry input hashes, not resume text.

Adapter boundary. `adapter.ModelAdapter` is the seam for a future
hosted model. The deterministic adapter ships as the default. Any other
adapter must return the same result shapes and pass the same evaluation
gates, including identity invariance.

## Module map

| Module | Responsibility |
| --- | --- |
| `taxonomy.py` | Skills, categories, aliases, bounded matching |
| `text.py` | Line splitting, identity stripping |
| `requirements.py` | Weighted requirement extraction |
| `evidence.py` | Evidence mapping, unsupported claim flags |
| `scoring.py` | Coverage, gaps, rewrite suggestions |
| `fairness.py` | Identity swaps, invariance check |
| `analytics.py` | DuckDB run store, history, aggregates |
| `evaluation.py` | Labeled cases, metrics, gates |
| `adapter.py` | Model adapter interface, deterministic adapter |
| `cli.py` | demo, match, eval, history subcommands |
| `models.py` | Shared dataclasses |
