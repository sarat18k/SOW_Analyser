import unittest

import pandas as pd

from sow_analyzer.results import compliance_metrics, finalize_analysis_frame


class ResultsTests(unittest.TestCase):
    def test_finalize_merge_suffix_columns(self):
        merged = pd.DataFrame(
            {
                "id": [1, 2],
                "category": ["Mandatory", "Mandatory"],
                "header": ["A", "B"],
                "sub_header": ["s1", "s2"],
                "status_model": ["present", "missing"],
                "evidence_snippet_model": ["found it", ""],
                "comment_model": ["§1", ""],
            }
        )
        out = finalize_analysis_frame(merged)
        self.assertEqual(out.loc[0, "status"], "present")
        self.assertEqual(out.loc[1, "status"], "missing")
        self.assertEqual(out.loc[0, "evidence_snippet"], "found it")

    def test_compliance_metrics(self):
        df = pd.DataFrame({"status": ["present", "missing", "present"]})
        metrics = compliance_metrics(df)
        self.assertEqual(metrics["total"], 3)
        self.assertEqual(metrics["present"], 2)
        self.assertEqual(metrics["missing"], 1)


if __name__ == "__main__":
    unittest.main()