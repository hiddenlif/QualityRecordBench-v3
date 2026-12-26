"""Evaluate the four visible rule sentence forms. No family lookup."""
import operator
import re

COMPARISONS = {"=": operator.eq, "<=": operator.le, ">=": operator.ge}
RELATIONS = {"equals": operator.eq, "differs from": operator.ne, "precedes": operator.lt}


def read(case, unfiltered=False):
    rows = [r for r in case["rows"] if unfiltered or r["entity"] == case["subject"]]
    findings = []
    decision = "READY"

    def first(kind):
        return next(r for r in rows if r["kind"] == kind)

    for code, rule in case["rules"].items():
        hits = []
        total = re.fullmatch(
            r"Require sum of (\w+) on (\w+) rows with (\w+)=true (<=|>=|=) (\w+)\.(\w+)\. Cite \5\.", rule)
        comparison = re.fullmatch(
            r"Flag if (\w+)\.(\w+) (equals|differs from|precedes) (\w+) on the same row\. "
            r"Days are integers\. Cite \1\.", rule)
        control = re.fullmatch(
            r"Flag a (\w+) with (\w+)=true and status other than (\w+)\. Cite that \1\.", rule)
        missing = re.fullmatch(r"Missing data if (\w+)\.(\w+) is null\. Cite \1\.", rule)
        if total:
            unit, kind, flag, op, head, target = total.groups()
            header = first(head)
            actual = sum(r[unit] for r in rows if r["kind"] == kind and (unfiltered or r[flag]))
            if not COMPARISONS[op](actual, header[target]):
                hits.append(header)
        elif comparison:
            head, left, op, right = comparison.groups()
            header = first(head)
            if RELATIONS[op](header[left], header[right]):
                hits.append(header)
        elif control:
            kind, flag, good = control.groups()
            hits = [r for r in rows if r["kind"] == kind and (unfiltered or r[flag]) and r["status"] != good]
        elif missing:
            head, field = missing.groups()
            header = first(head)
            if header[field] is None:
                hits.append(header)
        else:
            raise ValueError(f"Unknown policy sentence: {rule}")
        if hits:
            if not missing:
                decision = "HOLD"
            elif decision == "READY":
                decision = "REVIEW"
            findings.extend(dict(code=code, evidence_id=r["id"]) for r in hits)
    return dict(decision=decision, findings=findings)
