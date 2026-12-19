import importlib.util
import tempfile
import unittest
from pathlib import Path

from rolematch.analytics import AnalyticsStore
from rolematch.scoring import match

RESUME = (
    "Jordan Ellis\njordan@example.com\n"
    "- Built Python services handling 2 million requests daily for billing teams\n"
)
JOB = "Requirements:\n- Python\n- Kafka\n"


class AnalyticsTests(unittest.TestCase):
    def test_record_and_history_round_trip(self):
        store = AnalyticsStore(":memory:")
        result = match(RESUME, JOB)
        run_id = store.record(result, RESUME, JOB)
        history = store.history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["run_id"], run_id)
        self.assertEqual(history[0]["matched"], 1)
        self.assertEqual(history[0]["gaps"], 1)
        store.close()

    def test_skill_aggregates(self):
        store = AnalyticsStore(":memory:")
        store.record(match(RESUME, JOB), RESUME, JOB)
        store.record(match(RESUME, JOB), RESUME, JOB)
        aggregates = {row["skill"]: row for row in store.skill_aggregates()}
        self.assertEqual(aggregates["python"]["seen"], 2)
        self.assertEqual(aggregates["python"]["matched"], 2)
        self.assertEqual(aggregates["python"]["avg_strength"], 1.0)
        self.assertEqual(aggregates["kafka"]["matched"], 0)
        store.close()

    def test_summary_reports_backend_and_average(self):
        store = AnalyticsStore(":memory:")
        store.record(match(RESUME, JOB), RESUME, JOB)
        summary = store.summary()
        self.assertEqual(summary["runs"], 1)
        self.assertIsNotNone(summary["avg_coverage"])
        if importlib.util.find_spec("duckdb") is not None:
            self.assertEqual(summary["backend"], "duckdb")
        store.close()

    def test_file_backed_store_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "runs.duckdb")
            store = AnalyticsStore(path)
            store.record(match(RESUME, JOB), RESUME, JOB)
            store.close()
            reopened = AnalyticsStore(path)
            self.assertEqual(reopened.summary()["runs"], 1)
            reopened.close()

    def test_raw_text_is_not_stored(self):
        store = AnalyticsStore(":memory:")
        store.record(match(RESUME, JOB), RESUME, JOB)
        rows = store._conn.execute(
            "SELECT resume_hash, job_hash FROM runs"
        ).fetchall()
        self.assertEqual(len(rows[0][0]), 64)
        self.assertNotIn("Jordan", rows[0][0])
        store.close()


if __name__ == "__main__":
    unittest.main()
