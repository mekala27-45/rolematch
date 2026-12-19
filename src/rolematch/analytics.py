"""Local analytics store for match runs, backed by DuckDB.

Every recorded run stores hashes of the inputs, never the resume or job
text itself. Requirement rows keep skill, category, weight, and evidence
strength so history queries can aggregate coverage by skill over time.
DuckDB is the store when it is installed. The standard library sqlite3
module covers the same schema as a fallback so the matching core and the
test suite still run on a bare interpreter.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

from .models import MatchResult

_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS runs (
        run_id VARCHAR PRIMARY KEY,
        created_at VARCHAR,
        coverage DOUBLE,
        matched INTEGER,
        gaps INTEGER,
        resume_hash VARCHAR,
        job_hash VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS requirement_results (
        run_id VARCHAR,
        skill VARCHAR,
        category VARCHAR,
        weight DOUBLE,
        strength DOUBLE,
        status VARCHAR
    )
    """,
)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AnalyticsStore:
    """Record match runs and answer history and aggregate queries."""

    def __init__(self, path: str = ":memory:") -> None:
        self.path = path
        try:
            import duckdb

            self.backend = "duckdb"
            self.backend_version = duckdb.__version__
            self._conn = duckdb.connect(path)
        except ImportError:
            import sqlite3

            self.backend = "sqlite3"
            self.backend_version = sqlite3.sqlite_version
            self._conn = sqlite3.connect(path)
        for statement in _SCHEMA:
            self._conn.execute(statement)
        if self.backend == "sqlite3":
            self._conn.commit()

    def record(self, result: MatchResult, resume_text: str, job_text: str) -> str:
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        resume_hash = _hash(resume_text)
        job_hash = _hash(job_text)
        run_id = _hash(resume_hash + job_hash + created_at + uuid.uuid4().hex)[:16]
        self._conn.execute(
            "INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                run_id,
                created_at,
                result.coverage,
                len(result.matched),
                len(result.gaps),
                resume_hash,
                job_hash,
            ),
        )
        for item in result.evidence:
            self._conn.execute(
                "INSERT INTO requirement_results VALUES (?, ?, ?, ?, ?, ?)",
                (
                    run_id,
                    item.requirement.skill,
                    item.requirement.category,
                    item.requirement.weight,
                    item.strength,
                    item.status,
                ),
            )
        if self.backend == "sqlite3":
            self._conn.commit()
        return run_id

    def history(self, limit: int = 20) -> list[dict]:
        rows = self._conn.execute(
            "SELECT run_id, created_at, coverage, matched, gaps "
            "FROM runs ORDER BY created_at DESC, run_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "run_id": row[0],
                "created_at": row[1],
                "coverage": row[2],
                "matched": row[3],
                "gaps": row[4],
            }
            for row in rows
        ]

    def skill_aggregates(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT skill, category, COUNT(*) AS seen, AVG(strength) AS avg_strength, "
            "SUM(CASE WHEN strength >= 0.5 THEN 1 ELSE 0 END) AS matched "
            "FROM requirement_results GROUP BY skill, category "
            "ORDER BY avg_strength DESC, skill"
        ).fetchall()
        return [
            {
                "skill": row[0],
                "category": row[1],
                "seen": row[2],
                "avg_strength": round(float(row[3]), 4),
                "matched": int(row[4]),
            }
            for row in rows
        ]

    def summary(self) -> dict:
        row = self._conn.execute(
            "SELECT COUNT(*), AVG(coverage) FROM runs"
        ).fetchone()
        return {
            "backend": self.backend,
            "backend_version": self.backend_version,
            "runs": int(row[0]),
            "avg_coverage": round(float(row[1]), 4) if row[1] is not None else None,
        }

    def close(self) -> None:
        self._conn.close()
