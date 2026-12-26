import hashlib
import json
import unittest
from pathlib import Path

from qrb2.grade import score, summary, valid
from qrb2.protocol import prompt

ROOT = Path(__file__).resolve().parents[1]


class PracticeTests(unittest.TestCase):
    def test_commitments(self):
        for name, digest in json.loads((ROOT / "practice/v2.lock.json").read_bytes()).items():
            if not name.startswith("private/"):
                data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)

    def test_examples(self):
        examples = json.loads((ROOT / "practice/v2.json").read_bytes())
        self.assertEqual(len({p["case"]["family"] for p in examples}), 8)
        for item in examples:
            case, key = item["case"], item["reference"]
            self.assertEqual(json.loads(prompt(case).split("\n", 1)[1]), case)
            self.assertEqual(score(key, key)["exact"], 1)
            for finding in key["findings"]:
                self.assertIn(finding["code"], case["rules"])
                rows = [r for r in case["rows"] if r["id"] == finding["evidence_id"]]
                self.assertEqual([r["entity"] for r in rows], [case["subject"]])

    def test_citations(self):
        key = dict(decision="HOLD", findings=[dict(code="X", evidence_id="A"), dict(code="Y", evidence_id="B")])
        response = dict(decision="HOLD", findings=list(reversed(key["findings"])))
        self.assertEqual(score(key, response)["exact"], 1)
        response["findings"][1] = dict(code="X", evidence_id="B")
        result = score(key, response)
        self.assertEqual((result["exact"], result["unsupported"], result["missed"]), (0, 1, 1))
        self.assertEqual(summary([result])["code_recall"], 1)
        self.assertEqual(summary([result])["precision"], 0.5)

    def test_invalid(self):
        row = dict(code="X", evidence_id="A")
        for obj in [None, [], {}, dict(decision="READY", findings=[row]),
                    dict(decision="HOLD", findings=[row, row]), dict(decision="REVIEW", findings=[]),
                    dict(decision="READY", findings=[], text=""), dict(decision="HOLD", findings=[{}])]:
            self.assertFalse(valid(obj))
            self.assertEqual(score(dict(decision="READY", findings=[]), obj)["exact"], 0)
