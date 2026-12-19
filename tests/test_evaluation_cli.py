import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rolematch.adapter import DeterministicAdapter
from rolematch.evaluation import labeled_cases, run_evaluation

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "rolematch", *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=ROOT,
        timeout=120,
    )


class EvaluationTests(unittest.TestCase):
    def test_labeled_set_has_at_least_40_cases(self):
        self.assertGreaterEqual(len(labeled_cases()), 40)

    def test_evaluation_passes_gates(self):
        metrics = run_evaluation()
        self.assertTrue(metrics["passed"], metrics)
        self.assertEqual(metrics["fairness_invariance"], 1.0)

    def test_deterministic_adapter_matches_core(self):
        adapter = DeterministicAdapter()
        result = adapter.score(
            "Jordan Ellis\n- Built Python services handling billing for 10000 users daily\n",
            "Requirements:\n- Python\n",
        )
        self.assertEqual(result.coverage, 1.0)
        self.assertEqual(adapter.extract("Requirements:\n- Python\n")[0].skill, "python")


class CliTests(unittest.TestCase):
    def test_demo_runs_end_to_end(self):
        completed = run_cli("demo")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Coverage score:", completed.stdout)
        self.assertIn("Gaps:", completed.stdout)
        self.assertIn("Rewrite suggestions:", completed.stdout)
        self.assertIn("Analytics store:", completed.stdout)

    def test_match_json_output(self):
        completed = run_cli(
            "match",
            "--resume",
            "examples/resume.txt",
            "--job",
            "examples/job.txt",
            "--json",
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertGreater(payload["coverage"], 0.5)
        self.assertIn("terraform", payload["gaps"])

    def test_eval_command_exits_zero(self):
        completed = run_cli("eval")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Evaluation passed.", completed.stdout)

    def test_history_after_recording_a_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "runs.duckdb")
            matched = run_cli(
                "match",
                "--resume",
                "examples/resume.txt",
                "--job",
                "examples/job.txt",
                "--db",
                db,
            )
            self.assertEqual(matched.returncode, 0, matched.stderr)
            history = run_cli("history", "--db", db)
            self.assertEqual(history.returncode, 0, history.stderr)
            self.assertIn("1 runs", history.stdout)
            self.assertIn("python", history.stdout)


if __name__ == "__main__":
    unittest.main()
