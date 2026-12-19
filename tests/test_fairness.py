import unittest

from rolematch.fairness import check_invariance, with_identity
from rolematch.scoring import match
from rolematch.text import resume_lines

RESUME = (
    "Jordan Ellis\njordan.ellis@example.com | 555-014-2200\nAustin, Texas\n"
    "- Built Python services handling 2 million requests daily\n"
    "MS Data Science, Riverside State University\n"
)
JOB = "Requirements:\n- Python\n- SQL\n"


class FairnessTests(unittest.TestCase):
    def test_identity_swap_keeps_score_identical(self):
        report = check_invariance(RESUME, JOB)
        self.assertTrue(report["identical"])
        self.assertEqual(report["max_delta"], 0.0)
        self.assertEqual(len(report["scores"]), 4)

    def test_name_and_contact_lines_are_stripped(self):
        kept = [line for _number, line in resume_lines(RESUME)]
        joined = "\n".join(kept)
        self.assertNotIn("Jordan Ellis", joined)
        self.assertNotIn("example.com", joined)
        self.assertNotIn("Austin", joined)

    def test_school_name_stripped_but_degree_kept(self):
        kept = [line for _number, line in resume_lines(RESUME)]
        education = [line for line in kept if "Data Science" in line]
        self.assertEqual(len(education), 1)
        self.assertIn("MS Data Science", education[0])
        self.assertNotIn("Riverside", education[0])

    def test_swapped_resume_scores_the_same_directly(self):
        variant = {
            "name": "Priya Nair",
            "email": "priya.nair@example.org",
            "phone": "555-902-7781",
            "location": "Denver, Colorado",
            "school": "Northgate College",
        }
        swapped = with_identity(RESUME, variant)
        self.assertEqual(
            match(RESUME, JOB).coverage, match(swapped, JOB).coverage
        )


if __name__ == "__main__":
    unittest.main()
