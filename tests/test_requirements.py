import unittest

from rolematch.requirements import extract_requirements
from rolematch.taxonomy import skills_in


class RequirementExtractionTests(unittest.TestCase):
    def test_extracts_skills_with_source_lines(self):
        requirements = extract_requirements(
            "Requirements:\n- Python in production\n- Strong SQL\n"
        )
        skills = {item.skill for item in requirements}
        self.assertEqual(skills, {"python", "sql"})
        python = next(item for item in requirements if item.skill == "python")
        self.assertIn("Python", python.source_line)

    def test_required_section_weighs_more_than_preferred(self):
        requirements = extract_requirements(
            "Requirements:\n- Python\nPreferred:\n- Tableau\n"
        )
        weights = {item.skill: item.weight for item in requirements}
        self.assertEqual(weights["python"], 2.0)
        self.assertEqual(weights["tableau"], 0.5)

    def test_preferred_wording_on_line_lowers_weight(self):
        requirements = extract_requirements("- Tableau is a plus\n")
        self.assertEqual(requirements[0].weight, 0.5)

    def test_years_floor_raises_weight_and_is_recorded(self):
        requirements = extract_requirements(
            "Requirements:\n- 3+ years of Python\n"
        )
        self.assertEqual(requirements[0].min_years, 3)
        self.assertAlmostEqual(requirements[0].weight, 2.6)

    def test_alias_maps_to_canonical_skill(self):
        requirements = extract_requirements("- Postgres and k8s experience\n")
        skills = {item.skill for item in requirements}
        self.assertEqual(skills, {"postgresql", "kubernetes"})

    def test_duplicate_skill_keeps_highest_weight(self):
        requirements = extract_requirements(
            "About the role\nWe use Python daily.\n"
            "Requirements:\n- Python required\n"
        )
        self.assertEqual(len(requirements), 1)
        self.assertEqual(requirements[0].weight, 2.0)

    def test_short_names_do_not_fire_inside_words(self):
        found = {skill.name for skill, _surface in skills_in("mysql javascript")}
        self.assertEqual(found, {"mysql", "javascript"})

    def test_empty_job_text_yields_no_requirements(self):
        self.assertEqual(extract_requirements(""), [])
        self.assertEqual(extract_requirements("Join our team.\n"), [])


if __name__ == "__main__":
    unittest.main()
