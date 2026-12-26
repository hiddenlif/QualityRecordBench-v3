from collections import Counter
from copy import deepcopy
import unittest

from qrb2.grade import score
from qrb2.relations.catalog import INDEX
from qrb2.relations.check import review
from qrb2.relations.experiment import replay, response
from qrb2.relations.generate import generate


class RelationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = list(generate())
        cls.example = {(case["code"], state): case for case, state, _ in cls.cases}

    def test_design(self):
        self.assertEqual(len(INDEX), 36)
        self.assertEqual(len(self.cases), 1152)
        self.assertEqual(set(Counter((c["code"], s) for c, s, _ in self.cases).values()), {8})
        for c, state, key in self.cases:
            self.assertEqual(set(c), {"case_id", "family", "subject", "code", "policy", "cite", "rows"})
            self.assertEqual(key is None, state in {"clean", "boundary"})
            self.assertEqual(review(c), key)

    def test_replay(self):
        results = replay()
        self.assertEqual(results["counts"]["reader"]["overall"]["exact"], 1152)
        self.assertEqual(results["counts"]["local"]["overall"]["missed"], 480)
        self.assertGreater(results["counts"]["pooled"]["overall"]["unsupported"], 0)

    def test_citation_not_interchangeable(self):
        c, _, key = next(item for item in self.cases if item[2])
        other = next(r for r in c["rows"] if r["entity"] != c["subject"] and r["kind"] == c["cite"])
        metrics = score(response(c, key), response(c, other["id"]))
        self.assertEqual((metrics["decision"], metrics["exact"], metrics["unsupported"], metrics["missed"]),
                         (1, 0, 1, 1))

    def test_remapped_citation(self):
        for source, _, key in self.cases:
            case = deepcopy(source)
            for row in case["rows"]:
                row["id"] = "new-" + row["id"]
            self.assertEqual(review(case), "new-" + key if key else None)

    def test_interventions(self):
        # Change only a decisive field on a boundary instance.
        for code, kind, field, delta in [("route", "dispatch", "budget", -1),
                                          ("rolling", "expense", "cap", -1),
                                          ("business", "appeal", "filed", 1),
                                          ("capacity", "room", "seats", -1),
                                          ("remainder", "allocation", "budget", 1),
                                          ("handover", "handover", "opening", 1)]:
            case = deepcopy(self.example[code, "boundary"])
            self.assertIsNone(review(case))
            row, = [r for r in case["rows"] if r["entity"] == case["subject"] and r["kind"] == kind]
            row[field] += delta
            self.assertEqual(review(case), row["id"])

    def test_review_does_not_require_seed_or_identifier(self):
        for case, _, key in generate(seed=81):
            self.assertEqual(review(dict(case, case_id="unseen")), key)
