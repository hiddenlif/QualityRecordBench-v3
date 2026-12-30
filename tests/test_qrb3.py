import copy
import json
import re
import statistics
import unittest
from datetime import date

from qrb3 import generate, grade, grade_independent, reference, schemas, serialize
from qrb3.__main__ import SEED, SPLITS, load


def reply(rule, item, effect, ids):
    return dict(rule_id=rule, affected_item_id=item, decision_effect=effect, supporting_evidence_ids=ids)


KEY = dict(decision="HOLD", findings=[
    dict(rule_id="PO_CEILING_EXCEEDED", affected_item_id="L1", decision_effect="HOLD",
         sufficient_evidence_sets=[["P", "A", "R1", "R2"], ["P", "A", "R3"]]),
    dict(rule_id="PO_CEILING_EXCEEDED", affected_item_id="L2", decision_effect="HOLD",
         sufficient_evidence_sets=[["P", "B", "R4"]])])
KNOWN = {"P", "A", "B", "R1", "R2", "R3", "R4", "R5"}
ONE = reply("PO_CEILING_EXCEEDED", "L1", "HOLD", ["R3", "A", "P"])
TWO = reply("PO_CEILING_EXCEEDED", "L2", "HOLD", ["P", "B", "R4"])


def score(*findings, decision="HOLD", key=KEY):
    return grade.score(key, dict(decision=decision, findings=list(findings)), KNOWN)


class Grader(unittest.TestCase):
    def test_empty_summary(self):
        self.assertEqual(grade.summary([])["n"], 0)
        self.assertIsNone(grade.summary([])["strict_exact"])

    def test_two_items_may_break_the_same_rule(self):
        self.assertEqual(score(ONE, TWO)["exact"], 1)
        self.assertEqual(score(ONE)["exact"], 0)

    def test_repeated_finding_earns_no_second_credit(self):
        s = score(ONE, ONE)
        self.assertEqual((s["items_found"], s["unsupported"], s["exact"]), (1, 1, 0))

    def test_every_sufficient_set_counts_and_foreign_rows_do_not(self):
        self.assertEqual(score(reply("PO_CEILING_EXCEEDED", "L1", "HOLD", ["P", "A", "R1", "R2"]), TWO)["exact"], 1)
        self.assertEqual(score(reply("PO_CEILING_EXCEEDED", "L1", "HOLD", ["P", "A", "R1"]), TWO)["exact"], 0)
        s = score(reply("PO_CEILING_EXCEEDED", "L1", "HOLD", ["P", "A", "R3", "R5"]), TWO)
        self.assertEqual((s["exact"], s["wrong_rows"], s["decision"], s["lucky"]), (0, 1, 1, 1))

    def test_unknown_identifier(self):
        s = score(reply("PO_CEILING_EXCEEDED", "L1", "HOLD", ["P", "A", "R3", "ZZ"]), TWO)
        self.assertEqual((s["unknown_ids"], s["exact"]), (1, 0))

    def test_directions_of_error(self):
        self.assertEqual(score(decision="READY")["hold_cleared"], 1)
        ready = dict(decision="READY", findings=[])
        self.assertEqual(score(ONE, key=ready)["false_hold"], 1)

    def test_strict_parser(self):
        good = json.dumps(dict(decision="READY", findings=[]))
        self.assertEqual(schemas.parse(good)["decision"], "READY")
        for text, finish, name in ((f"```json\n{good}\n```", "stop", "fenced"), (good[:-3], "length", "truncated"),
                                   ("", "stop", "empty"), ('{"decision":"READY","decision":"HOLD","findings":[]}', "stop", "duplicate_key"),
                                   ('{"decision":"READY"}', "stop", "wrong_schema"), ("READY", "stop", "not_json"),
                                   ('{"decision":NaN,"findings":[]}', "stop", "not_json")):
            with self.assertRaises(schemas.Invalid) as e:
                schemas.parse(text, finish)
            self.assertEqual(e.exception.args[0], name)
        self.assertEqual(schemas.unfence(f"```json\n{good}\n```"), good)
        self.assertEqual(schemas.unfence("Here: " + good), "Here: " + good)

    def test_faulty_keys_are_refused(self):
        def broken(change):
            k = copy.deepcopy(KEY)
            change(k)
            with self.assertRaises(ValueError):
                schemas.check_key(k, KNOWN)
        schemas.check_key(KEY, KNOWN)
        broken(lambda k: k["findings"].append(k["findings"][0]))
        broken(lambda k: k.update(decision="READY"))
        broken(lambda k: k["findings"][0].update(decision_effect="REVIEW"))
        broken(lambda k: k["findings"][0].update(sufficient_evidence_sets=[]))
        broken(lambda k: k["findings"][0]["sufficient_evidence_sets"][0].append("ZZ"))

    def test_missing_reply_needs_a_reason(self):
        with self.assertRaises(ValueError):
            grade.score(KEY, None, KNOWN)
        self.assertEqual(grade.score(KEY, None, KNOWN, "truncated")["failure"], "truncated")


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {s: load(s) for s in SPLITS}
        cls.all = [r for rows in cls.rows.values() for r in rows]

    def test_rebuild_is_identical(self):
        for split, blocks in SPLITS.items():
            self.assertEqual(json.loads("[" + generate.dumps(generate.suite(split, SEED, blocks)).replace("\n", ",")[:-1] + "]"),
                             self.rows[split])

    def test_balance_and_separation(self):
        parents = {r["parent_id"]: r["parent_decision"] for r in self.rows["test"]}
        self.assertEqual(sorted(parents.values()).count("READY"), 12)
        self.assertEqual(len(parents), 24)
        texts = [serialize.prompt(r["package"]) for r in self.all]
        self.assertEqual(len(set(texts)), len(texts))

    def test_keys_agree_with_separate_reader(self):
        for r in self.all:
            known = serialize.known_ids(r["package"])
            schemas.check_key(r["key"], known)
            s = grade.score(r["key"], reference.read(r["package"]), known)
            self.assertTrue(s["exact"] and not s["unknown_ids"], r["case_id"])

    def test_controls_do_what_they_claim(self):
        by = {}
        for r in self.all:
            by.setdefault(r["parent_id"], {})[r["control"][:2]] = r
        for p in by.values():
            base = p["C0"]["key"]
            for same in ("C1", "C3", "C4", "C7"):
                self.assertEqual(p[same]["key"], base)
            self.assertEqual(p["C2"]["key"]["decision"], "HOLD")
            extra = [f["rule_id"] for f in p["C6"]["key"]["findings"] if f not in base["findings"]]
            self.assertEqual(len(extra), 2)
            self.assertEqual(len(set(extra)), 1)
            self.assertIn("#", p["C5"]["key"]["findings"][-1]["sufficient_evidence_sets"][0][1])
            if base["decision"] == "READY":
                self.assertEqual(p["C5"]["key"]["decision"], "REVIEW")
            one, two = (serialize.prompt(p[c]["package"]) for c in ("C1", "C2"))
            self.assertEqual(len(one), len(two))
            diff = [(a, b) for a, b in zip(one.split("\n"), two.split("\n")) if a != b]
            self.assertEqual(len(diff), 1, "C1 and C2 differ in one record")
            cells = [(a, b) for a, b in zip(diff[0][0].split(" | "), diff[0][1].split(" | ")) if a != b]
            self.assertEqual(len(cells), 1)
            a, b = cells[0]
            gap = int(b) - int(a) if a.isdigit() else (date.fromisoformat(b) - date.fromisoformat(a)).days
            self.assertEqual(gap, 1)

    def test_each_partial_reader_falls_for_its_trap(self):
        def wrong(reader, control):
            return sum(reader(r["package"])["decision"] != r["key"]["decision"] for r in self.all if r["control"].startswith(control)
                       and r["parent_decision"] == "READY")
        n = sum(r["control"].startswith("C3") and r["parent_decision"] == "READY" for r in self.all)
        self.assertEqual(wrong(reference.BASELINES["Eligibility only"], "C3"), n)
        self.assertEqual(wrong(reference.BASELINES["Subject only"], "C4"), n)
        self.assertEqual(wrong(reference.BASELINES["Full policy oracle"], "C"), 0)
        for name in ("Always READY", "Missing-field only"):
            self.assertEqual(wrong(reference.BASELINES[name], "C2"), n)

    def test_scores_agree_across_two_graders(self):
        for name, f in reference.BASELINES.items():
            pairs = [(r, f(r["package"])) for r in self.all]
            c = grade.summary([grade.score(r["key"], x, serialize.known_ids(r["package"])) for r, x in pairs])["counts"]
            t = grade_independent.tally([(r["key"], x) for r, x in pairs])
            for k in ("decision", "exact", "hold_cleared", "false_hold", "review_right", "lucky", "items_found", "unsupported",
                      "wrong_rows", "findings_supported"):
                self.assertEqual(c[k], t[k], (name, k))


class Leakage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.many = generate.suite("leak-check", 5, 60)

    def test_no_labels_in_prompts(self):
        for split in SPLITS:
            for r in load(split):
                text = serialize.prompt(r["package"])
                for hidden in (r["case_id"], r["parent_id"], r["control"], "case_id", "parent", "distractor", "sufficient"):
                    self.assertNotIn(hidden, text)
                self.assertNotRegex(text, r"\bC[0-7]\b|ADM-0")

    def test_numbers_do_not_reveal_the_entity_in_scope(self):
        """The best single threshold learned on half the packages gives chance accuracy on the other half."""
        for fam, get in (("ADM-01", self.amounts), ("ADM-03", self.closing), ("ADM-06", self.lead)):
            rows = [x for r in self.many if r["family"] == fam and r["control"].startswith("C0") for x in get(r["package"])]
            half = len(rows) // 2
            cut, sign = max(((c, s) for c in {v for v, _ in rows[:half]} for s in (1, -1)), key=lambda k: self.balanced(rows[:half], *k))
            self.assertLessEqual(self.balanced(rows[half:], cut, sign), .55, fam)

    @staticmethod
    def balanced(rows, cut, sign):
        rate = lambda want: statistics.mean(((v - cut) * sign > 0) == want for v, inside in rows if inside == want)
        return (rate(True) + rate(False)) / 2

    @staticmethod
    def amounts(p):
        return [(r["amount"], r["line_id"].startswith(p["scope"])) for r in p["tables"]["receipts"] if r["status"] == "posted"]

    @staticmethod
    def closing(p):
        end = date.fromisoformat(p["review_date"])
        return [((end - date.fromisoformat(r["closing_date"])).days, r["department"] == p["scope"]) for r in p["tables"]["requests"]]

    @staticmethod
    def lead(p):
        end = date.fromisoformat(p["review_date"])
        return [((end - date.fromisoformat(r["work_date"])).days, r["site"] == p["scope"]) for r in p["tables"]["work_records"]
                if r["status"] == "complete"]

    def test_row_counts_do_not_reveal_the_control(self):
        shape = {}
        for r in self.many:
            shape.setdefault(r["parent_id"], set()).add(tuple(len(t) for t in r["package"]["tables"].values()))
        self.assertTrue(all(len(s) == 1 for s in shape.values()))

    def test_file_note_is_neutral_outside_c7(self):
        notes = {r["package"]["note"] for r in self.many if not r["control"].startswith("C7")}
        self.assertEqual(len(notes), 1)

    def test_prompt_fits(self):
        self.assertLess(max(len(serialize.prompt(r["package"])) for r in self.many), 9000)
        self.assertTrue(all(re.search(r"Audit scope: \S", serialize.prompt(r["package"])) for r in self.many))


if __name__ == "__main__":
    unittest.main()
