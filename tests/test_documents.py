import io
import unittest

import pandas as pd

from sow_analyzer.documents import parse_checklist_from_excel


class DocumentTests(unittest.TestCase):
    def test_parse_checklist_from_excel(self):
        df = pd.DataFrame(
            {
                "Header": ["Scope", "Scope"],
                "Requirement": ["Deliverables defined", "Timeline included"],
                "Category": ["Mandatory", "Mandatory"],
            }
        )
        buf = io.BytesIO()
        df.to_excel(buf, index=False)
        buf.seek(0)
        items = parse_checklist_from_excel(buf)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["header"], "Scope")
        self.assertEqual(items[0]["sub_header"], "Deliverables defined")


if __name__ == "__main__":
    unittest.main()