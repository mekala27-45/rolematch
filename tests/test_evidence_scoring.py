import unittest

from rolematch.evidence import unsupported_claims
from rolematch.scoring import match

RESUME = (
    "Jordan Ellis\njordan@example.com | 555-014-2200\nAustin, Texas\n"
    "- Built Python services handling 2 million requests daily for billing\n"
    "- Wrote Postgres queries over 400 million rows for reporting across finance teams\n"
    "Skills: Docker, Kubernetes, Terraform, Git, Linux, Redis\n"
)
JOB = (
    "Requirements:\n- Python\n- PostgreSQL\n- Docker\n- Kafka\n"
    "Preferred:\n- Tableau\n"
)


class EvidenceScoringTests(unittest.TestCase):
    def setUp(self):
        self.result = match(RESUME, JOB)
        self.by_skill = {
            item.requirement.skill: item for item in self.result.evidence
        }

    def test_strong_evidence_scores_full_strength(self):
        python = self.by_skill["python"]
        self.assertEqual(python.strength, 1.0)
        self.assertEqual(python.status, "strong")
        self.assertIn("2 million", python.line)

    def test_evidence_points_at_exact_resume_line(self):
        self.assertEqual(self.by_skill["python"].line_number, 4)
        self.assertEqual(self.by_skill["postgresql"].line_number, 5)

    def test_skills_list_entry_is_capped(self):
        docker = self.by_skill["docker"]
        self.assertEqual(docker.strength, 0.5)
        self.assertIn("skills list entry only", docker.reasons)

    def test_missing_skill_is_a_gap(self):
        kafka = self.by_skill["kafka"]
        self.assertEqual(kafka.status, "missing")
        self.assertIsNone(kafka.line)
        self.assertIn("kafka", [item.requirement.skill for item in self.result.gaps])

    def test_coverage_is_weighted_share(self):
        # Weights: python 2, postgresql 2, docker 2, kafka 2, tableau 0.5.
        # Earned: 2 + 2 + 1 + 0 + 0 = 5 of 8.5.
        self.assertAlmostEqual(self.result.coverage, round(5 / 8.5, 4))
        self.assertAlmostEqual(self.result.matched_fraction, 3 / 5)

    def test_alias_mismatch_produces_mirror_term_suggestion(self):
        kinds = {(item.skill, item.kind) for item in self.result.suggestions}
        self.assertIn(("postgresql", "mirror_term"), kinds)

    def test_gap_suggestion_never_invents_experience(self):
        kafka_suggestions = [
            item for item in self.result.suggestions if item.skill == "kafka"
        ]
        self.assertEqual(len(kafka_suggestions), 1)
        self.assertIn("do not claim kafka", kafka_suggestions[0].text)

    def test_no_evidence_gap_says_nothing_to_rewrite(self):
        tableau = [
            item for item in self.result.suggestions if item.skill == "tableau"
        ]
        self.assertEqual(tableau[0].kind, "no_evidence")

    def test_result_serializes_to_dict(self):
        payload = self.result.to_dict()
        self.assertEqual(payload["gaps"], ["kafka", "tableau"])
        self.assertEqual(len(payload["requirements"]), 5)


class UnsupportedClaimTests(unittest.TestCase):
    def test_expert_claim_without_detail_is_flagged(self):
        flags = unsupported_claims(
            "Jordan Ellis\n- Expert in Kubernetes\n"
            "- Built Python services for 10000 users\n"
        )
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0].skill, "kubernetes")

    def test_supported_claim_is_not_flagged(self):
        flags = unsupported_claims(
            "Jordan Ellis\n- Expert in Python\n"
            "- Built Python services handling 2 million requests daily\n"
        )
        self.assertEqual(flags, [])

    def test_vague_impact_without_metric_is_flagged(self):
        flags = unsupported_claims(
            "Jordan Ellis\n- Improved performance significantly across services\n"
        )
        self.assertEqual(len(flags), 1)
        self.assertIsNone(flags[0].skill)

    def test_vague_impact_with_metric_is_not_flagged(self):
        flags = unsupported_claims(
            "Jordan Ellis\n- Improved performance significantly, cutting latency 40 percent\n"
        )
        self.assertEqual(flags, [])


if __name__ == "__main__":
    unittest.main()
