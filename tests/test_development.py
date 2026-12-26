import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from qrb2.dev.data import packages, submissions
from qrb2.dev.policy import read
from qrb2.dev.probes import stress


class DevelopmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packs = packages()

    def test_coverage(self):
        self.assertEqual(len(self.packs), 1024)
        self.assertEqual(len({code for c, _ in self.packs for code in c["rules"]}), 32)
        self.assertEqual(sum(len(key["findings"]) for _, key in self.packs), 1216)

    def test_rule_sensitivity(self):
        case, _ = self.packs[0]
        rules = dict(case["rules"])
        code = next(iter(rules))
        rules[code] = "Approve all"
        with self.assertRaises(ValueError):
            read(dict(case, rules=rules))

    def test_invariance_and_threshold(self):
        results = stress(self.packs, read)
        for name, result in results.items():
            self.assertEqual(result["exact"], 1024)
            self.assertEqual(result["changed"], {"threshold_tie": 256, "one_unit_breach": 1024}.get(name, 0))

    def test_strict_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "predictions.jsonl"
            lines = [json.dumps(dict(case_id=c["case_id"], response=k)) for c, k in self.packs]
            path.write_text("\n".join(lines))
            self.assertEqual(len(submissions(path, self.packs)), 1024)
            for invalid in [lines[:-1], lines + [lines[0]], ['{"case_id":"X","response":NaN}'],
                            ['{"case_id":"X","response":{"a":1,"a":1}}']]:
                path.write_text("\n".join(invalid))
                with self.assertRaises(ValueError):
                    submissions(path, self.packs)
