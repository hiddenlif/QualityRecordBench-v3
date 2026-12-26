"""Score one response against a private key. No access to the builder."""
from collections import Counter


def valid(response):
    if type(response) is not dict or set(response) != {"decision", "findings"}:
        return False
    if response["decision"] not in ("READY", "HOLD", "REVIEW"):
        return False
    findings = response["findings"]
    if type(findings) is not list or (response["decision"] == "READY") != (not findings):
        return False
    if not all(type(f) is dict and set(f) == {"code", "evidence_id"}
               and all(type(s) is str and s.strip() for s in f.values()) for f in findings):
        return False
    return len(set(f["code"] for f in findings)) == len(findings)


def pairs(response):
    return {(f["code"], f["evidence_id"]) for f in response["findings"]}


def score(reference, response):
    ok = valid(response)
    expected = pairs(reference)
    actual = pairs(response) if ok else set()
    decision = ok and response["decision"] == reference["decision"]
    return dict(valid=int(ok), decision=int(decision), exact=int(decision and actual == expected),
                supported=len(expected & actual), unsupported=len(actual - expected),
                missed=len(expected - actual), codes=len({c for c, _ in expected} & {c for c, _ in actual}))


def summary(scores):
    counts = sum_counts(scores)
    result = {name: counts[name] / len(scores) for name in ("valid", "decision", "exact")}
    tp = counts["supported"]
    predicted = tp + counts["unsupported"]
    required = tp + counts["missed"]
    result.update(n=len(scores), unsupported=counts["unsupported"], missed=counts["missed"],
                  precision=tp / predicted if predicted else None,
                  recall=tp / required if required else None,
                  code_recall=counts["codes"] / required if required else None)
    return result


def sum_counts(scores):
    total = Counter()
    for item in scores:
        total.update(item)
    return total
