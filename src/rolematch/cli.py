"""Command line interface: demo, match, eval, and history."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from .analytics import AnalyticsStore
from .evaluation import run_evaluation
from .models import MatchResult
from .scoring import match


def _examples_dir() -> Path:
    # examples/ sits at the repository root, two levels above src/rolematch.
    return Path(__file__).resolve().parents[2] / "examples"


def format_result(result: MatchResult) -> str:
    lines: list[str] = []
    lines.append(f"Coverage score: {result.coverage:.3f}")
    lines.append(
        f"Matched requirements: {len(result.matched)} of {len(result.evidence)}"
    )
    lines.append("")
    lines.append("Matched requirements with evidence:")
    for item in result.matched:
        lines.append(
            f"- {item.requirement.skill} "
            f"(weight {item.requirement.weight:.2f}, "
            f"strength {item.strength:.2f}, {item.status})"
        )
        lines.append(f"  resume line {item.line_number}: {item.line}")
        lines.append(f"  why: {', '.join(item.reasons)}")
    lines.append("")
    lines.append("Gaps:")
    if result.gaps:
        for item in result.gaps:
            lines.append(
                f"- {item.requirement.skill} "
                f"(weight {item.requirement.weight:.2f}, {item.status})"
            )
            lines.append(f"  job line: {item.requirement.source_line}")
    else:
        lines.append("- none")
    lines.append("")
    lines.append("Unsupported claims:")
    if result.unsupported:
        for claim in result.unsupported:
            lines.append(f"- line {claim.line_number}: {claim.line}")
            lines.append(f"  {claim.reason}")
    else:
        lines.append("- none")
    lines.append("")
    lines.append("Rewrite suggestions:")
    if result.suggestions:
        for suggestion in result.suggestions:
            lines.append(f"- [{suggestion.kind}] {suggestion.text}")
            if suggestion.evidence_line:
                lines.append(f"  evidence: {suggestion.evidence_line}")
    else:
        lines.append("- none")
    return "\n".join(lines)


def _cmd_demo(_args: argparse.Namespace) -> int:
    examples = _examples_dir()
    resume_text = (examples / "resume.txt").read_text(encoding="utf-8")
    job_text = (examples / "job.txt").read_text(encoding="utf-8")
    result = match(resume_text, job_text)
    print(format_result(result))
    with tempfile.TemporaryDirectory() as tmp:
        store = AnalyticsStore(str(Path(tmp) / "demo.duckdb"))
        run_id = store.record(result, resume_text, job_text)
        summary = store.summary()
        aggregates = store.skill_aggregates()
        print("")
        print(
            f"Analytics store: {summary['backend']} "
            f"{summary['backend_version']}, run {run_id} recorded, "
            f"{summary['runs']} run stored, "
            f"average coverage {summary['avg_coverage']}"
        )
        top = ", ".join(
            f"{row['skill']} {row['avg_strength']:.2f}" for row in aggregates[:5]
        )
        print(f"Top skill strengths in store: {top}")
        store.close()
    return 0


def _cmd_match(args: argparse.Namespace) -> int:
    resume_text = Path(args.resume).read_text(encoding="utf-8")
    job_text = Path(args.job).read_text(encoding="utf-8")
    result = match(resume_text, job_text)
    if args.db:
        store = AnalyticsStore(args.db)
        run_id = store.record(result, resume_text, job_text)
        store.close()
        if not args.json:
            print(f"Recorded run {run_id} in {args.db}")
    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(format_result(result))
    return 0


def _cmd_eval(_args: argparse.Namespace) -> int:
    metrics = run_evaluation()
    print(f"Labeled cases: {metrics['cases']}")
    print(f"Requirement extraction precision: {metrics['extraction_precision']:.3f}")
    print(f"Requirement extraction recall: {metrics['extraction_recall']:.3f}")
    print(
        f"Evidence mapping accuracy: {metrics['evidence_accuracy']:.3f} "
        f"over {metrics['evidence_total']} requirement instances"
    )
    print(
        f"Fairness invariance: {metrics['fairness_invariance']:.3f} "
        f"({metrics['fairness_cases']} of {metrics['cases']} cases identical "
        "under identity swaps)"
    )
    for key, gate in metrics["gates"].items():
        status = "pass" if metrics[key] >= gate else "FAIL"
        print(f"Gate {key} >= {gate:.2f}: {status}")
    print("Evaluation passed." if metrics["passed"] else "Evaluation FAILED.")
    return 0 if metrics["passed"] else 1


def _cmd_history(args: argparse.Namespace) -> int:
    store = AnalyticsStore(args.db)
    summary = store.summary()
    print(
        f"Store: {args.db} ({summary['backend']} {summary['backend_version']}), "
        f"{summary['runs']} runs, average coverage {summary['avg_coverage']}"
    )
    for row in store.history(limit=args.limit):
        print(
            f"- {row['created_at']} run {row['run_id']} "
            f"coverage {row['coverage']:.3f} matched {row['matched']} "
            f"gaps {row['gaps']}"
        )
    aggregates = store.skill_aggregates()
    if aggregates:
        print("Skill coverage across runs:")
        for row in aggregates:
            print(
                f"- {row['skill']} ({row['category']}): seen {row['seen']}, "
                f"matched {row['matched']}, "
                f"average strength {row['avg_strength']:.2f}"
            )
    store.close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rolematch",
        description=(
            "Match a resume against a job description with evidence "
            "mapped to exact resume lines."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("demo", help="Run the bundled example end to end")

    match_parser = subparsers.add_parser(
        "match", help="Match a resume file against a job description file"
    )
    match_parser.add_argument("--resume", required=True)
    match_parser.add_argument("--job", required=True)
    match_parser.add_argument("--json", action="store_true")
    match_parser.add_argument(
        "--db",
        default=None,
        help="Record the run in this DuckDB analytics file",
    )

    subparsers.add_parser("eval", help="Run the labeled evaluation suite")

    history_parser = subparsers.add_parser(
        "history", help="Show recorded runs and skill aggregates"
    )
    history_parser.add_argument("--db", default="rolematch.duckdb")
    history_parser.add_argument("--limit", type=int, default=20)

    args = parser.parse_args(argv)
    handlers = {
        "demo": _cmd_demo,
        "match": _cmd_match,
        "eval": _cmd_eval,
        "history": _cmd_history,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
