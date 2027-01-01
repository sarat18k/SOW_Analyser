import unittest

from sow_analyzer.sections import extract_sections_from_text, find_best_section


class SectionTests(unittest.TestCase):
    def test_extract_numbered_sections(self):
        text = "1. Scope\nDeliver widgets.\n\n2. Payment\nNet 30.\n"
        sections = extract_sections_from_text(text)
        self.assertIn("1. Scope", sections)
        self.assertIn("Deliver widgets.", sections["1. Scope"])
        self.assertIn("2. Payment", sections)

    def test_find_best_section_synonym(self):
        sections = {"3. Risk Management Plan": "Mitigation steps listed here."}
        title, body = find_best_section(
            "risk management",
            sections,
            {"risk management": ["risks", "risk mgmt"]},
        )
        self.assertEqual(title, "3. Risk Management Plan")
        self.assertIn("Mitigation", body)


if __name__ == "__main__":
    unittest.main()