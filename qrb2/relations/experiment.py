"""Regenerate evidence, validate the interventions and grade separate submissions."""
from collections import Counter, defaultdict
from hashlib import sha256
import json

from .catalog import INDEX
from .check import review
from .generate import SCENARIOS, STATES, generate

# These checks can safely consume pooled detail rows without duplicate singletons.
POOLED = {"duplicate", "orphan", "separation", "matching", "quorum", "share", "rolling", "split"}


def response(case, citation):
    if citation is None:
        return {"decision": "READY", "findings": []}
    return {"decision": "HOLD", "findings": [{"code": case["code"], "evidence_id": citation}]}


def measurement(case, expected, actual):
    hits = actual == expected
    return Counter(n=1, exact=int(hits), decision=int((actual is None) == (expected is None)),
                   required=int(expected is not None), supported=int(hits and expected is not None),
                   missed=int(not hits and expected is not None), unsupported=int(not hits and actual is not None))


def pooled(case):
    # Keep the proper summary, accidentally pool all transactions in the batch.
    scoped = [r for r in case["rows"] if r["kind"] != case["cite"] or r["entity"] == case["subject"]]
    return review(dict(case, rows=[dict(r, entity=case["subject"]) for r in scoped]))


def replay():
    digest = sha256()
    groups = defaultdict(lambda: defaultdict(Counter))
    checks = Counter()
    ids = set()
    signatures = set()
    for case, state, expected in generate():
        code = case["code"]
        if case["case_id"] in ids:
            raise ValueError("Duplicate ID")
        ids.add(case["case_id"])
        digest.update((json.dumps([case, state, expected], sort_keys=True) + "\n").encode())
        rows = case["rows"]
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("Ambiguous row IDs")
        subject_rows = [r for r in rows if r["entity"] == case["subject"]]
        content = sorted(json.dumps({k: v for k, v in r.items() if k not in ("id", "entity")}, sort_keys=True)
                         for r in subject_rows)
        signature = code, tuple(content)
        if signature in signatures:
            raise ValueError(f"Repeated subject records for {code}")
        signatures.add(signature)
        anchor, = [r for r in subject_rows if r["kind"] == case["cite"]]
        if expected is not None and expected != anchor["id"]:
            raise ValueError("Injected citation is out of scope")
        checks[code, state] += 1
        answer = review(case)
        for result in [answer, review(dict(case, rows=rows[::-1])), review(dict(case, rows=subject_rows))]:
            if result != expected:
                raise ValueError(f"Injection disagreement in {case['case_id']} ({code}, {state})")
        methods = {"ready": None, "local": review(case, local_only=True), "reader": answer}
        if code in POOLED:
            methods["pooled"] = pooled(case)
        for name, actual in methods.items():
            values = measurement(case, expected, actual)
            for group in ["overall", case["family"], code, state]:
                groups[name][group].update(values)
    if len(checks) != len(INDEX) * len(STATES) or set(checks.values()) != {SCENARIOS}:
        raise ValueError("Incomplete intervention coverage")
    return dict(cases_sha256=digest.hexdigest(), mechanisms=len(INDEX), counts=dict(groups))
