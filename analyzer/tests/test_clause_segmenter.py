from django.test import SimpleTestCase

from analyzer.services.clause_segmenter import ClauseSegmenter


class ClauseSegmenterTests(SimpleTestCase):
    def test_filters_zero_and_noise_clauses(self):
        text = """LOAN AGREEMENT

1. Loan Amount
INR 50,00,000.

0
0.
Page 3

2. Interest
12% annual interest.
"""
        clauses = ClauseSegmenter.segment(text)
        texts = [c["text"] for c in clauses]
        joined = "\n---\n".join(texts)

        self.assertFalse(any(t.strip() in {"0", "0.", "0,"} for t in texts))
        self.assertNotIn("Page 3", joined)
        self.assertTrue(any("Loan Amount" in t for t in texts))
        self.assertTrue(any("Interest" in t for t in texts))

    def test_supports_subclauses_numbering(self):
        text = """1. Main Clause
Hello.

3.1 Subclause
Details.

3.1.2 Nested
More.
"""
        clauses = ClauseSegmenter.segment(text)
        texts = [c["text"] for c in clauses]

        self.assertTrue(any(t.lstrip().startswith("1. Main Clause") for t in texts))
        self.assertTrue(any(t.lstrip().startswith("3.1 Subclause") for t in texts))
        self.assertTrue(any(t.lstrip().startswith("3.1.2 Nested") for t in texts))

    def test_merges_heading_into_first_numbered_clause(self):
        text = """LOAN AGREEMENT

1. Loan Amount
INR 50,00,000.
"""
        clauses = ClauseSegmenter.segment(text, merge_heading=True)
        self.assertGreaterEqual(len(clauses), 1)

        first = clauses[0]["text"]
        self.assertIn("LOAN AGREEMENT", first)
        self.assertIn("1. Loan Amount", first)

    def test_confidence_is_in_range(self):
        text = """SERVICE AGREEMENT

1. Payment Terms
Net 30 days.

2. Termination
Either party may terminate with 30 days notice.
"""
        clauses = ClauseSegmenter.segment(text)
        for c in clauses:
            conf = c["confidence"]
            self.assertIsInstance(conf, float)
            self.assertGreaterEqual(conf, 0.0)
            self.assertLessEqual(conf, 1.0)