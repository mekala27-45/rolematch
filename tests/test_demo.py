"""Keep the public reader and the Python scoring engine in sync."""

import unittest

from rolematch.scoring import match
from rolematch.taxonomy import SKILLS, find_surface
from rolematch.text import split_lines
from scripts.build_demo import JOB, OUTPUT, SAMPLES, build_data, render


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build_data()

    def test_checked_in_examples_are_current(self):
        self.assertEqual(
            OUTPUT.read_text(encoding="utf-8"), render(),
            "Rebuild the reader with PYTHONPATH=src python scripts/build_demo.py",
        )

    def test_scores_and_citations_belong_to_the_selected_sample(self):
        job_lines = {line for _, line in split_lines(JOB)}
        self.assertEqual(len(self.data["samples"]), len(SAMPLES))
        for sample in self.data["samples"]:
            with self.subTest(sample=sample["title"]):
                lines = SAMPLES[sample["title"]]
                self.assertEqual(sample["lines"], lines)
                result = match("\n".join(lines), JOB)
                self.assertEqual(sample["coverage"], result.coverage)
                self.assertEqual(sample["gaps"], [g.requirement.skill for g in result.gaps])
                self.assertEqual(sample["evidence"].keys(), self.data["requirements"].keys())
                for item in result.evidence:
                    skill = item.requirement.skill
                    req = self.data["requirements"][skill]
                    entry = sample["evidence"][skill]
                    self.assertIn(req["quote"], job_lines)
                    self.assertEqual(req["quote"], item.requirement.source_line)
                    self.assertEqual(req["weight"], item.requirement.weight)
                    self.assertEqual(entry["status"], item.status)
                    self.assertEqual(entry["strength"], item.strength)
                    self.assertEqual(entry["line"], item.line_number)
                    if skill in sample["gaps"]:
                        self.assertIsNone(entry["line"])
                        self.assertIsNone(entry["term"])
                        continue
                    line = lines[entry["line"] - 1]
                    self.assertEqual(line, item.line)
                    self.assertIsNotNone(entry["term"])
                    self.assertEqual(find_surface(line.lower(), SKILLS[skill]), entry["term"])
                self.assertEqual(len(sample["flags"]), len(result.unsupported))
                for flag, claim in zip(sample["flags"], result.unsupported, strict=True):
                    self.assertEqual(lines[flag["line"] - 1], claim.line)
                    self.assertEqual(flag["skill"], claim.skill)
                for note, suggestion in zip(sample["suggestions"], result.suggestions, strict=True):
                    self.assertEqual(note["skill"], suggestion.skill)
                    line = lines[note["line"] - 1] if note["line"] else None
                    self.assertEqual(line, suggestion.evidence_line)

    def test_sample_switch_changes_the_actual_source(self):
        mixed, brief, detailed = self.data["samples"]
        self.assertLess(brief["coverage"], mixed["coverage"])
        self.assertLess(mixed["coverage"], detailed["coverage"])
        self.assertEqual(mixed["gaps"], ["tableau", "terraform"])
        self.assertEqual([flag["skill"] for flag in mixed["flags"]], ["kubernetes"])
        self.assertEqual(detailed["gaps"], [])
        self.assertEqual(detailed["flags"], [])
        for skill in ("kubernetes", "terraform", "tableau"):
            entry = detailed["evidence"][skill]
            self.assertEqual(entry["status"], "strong")
            self.assertIn(skill, detailed["lines"][entry["line"] - 1].lower())

    def test_all_identity_swaps_keep_the_score(self):
        for sample in self.data["samples"]:
            self.assertEqual(sample["identityScores"], [sample["coverage"]] * 4)
