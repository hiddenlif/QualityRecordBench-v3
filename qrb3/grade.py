"""Score one reply against a key, then summarize with separate counts for each kind of error."""
from collections import Counter

from .schemas import Invalid, check_response


def supports(finding, ref):
    """The citations hold one sufficient set and nothing that belongs to none of them."""
    cited = finding["supporting_evidence_ids"]
    if len(set(cited)) != len(cited):
        return False
    pool = {i for s in ref["sufficient_evidence_sets"] for i in s}
    return set(cited) <= pool and any(set(s) <= set(cited) for s in ref["sufficient_evidence_sets"])


def same_item(finding, ref):
    return all(finding[k] == ref[k] for k in ("rule_id", "affected_item_id", "decision_effect"))


def match(findings, refs, test):
    """Maximum one-to-one matching by augmenting paths."""
    owner = {}

    def place(i, seen):
        for j, ref in enumerate(refs):
            if j not in seen and test(findings[i], ref):
                seen.add(j)
                if j not in owner or place(owner[j], seen):
                    owner[j] = i
                    return True
        return False
    return sum(place(i, set()) for i in range(len(findings)))


def score(key, response, known_ids, failure=None):
    """response is a parsed reply, or None together with the failure class."""
    refs, out = key["findings"], Counter()
    want = key["decision"]
    if response is None and failure is None:
        raise ValueError("a missing reply needs a failure class")
    if response is not None:
        try:
            check_response(response)
        except Invalid as e:
            response, failure = None, e.args[0]
    got = response["decision"] if response else None
    findings = response["findings"] if response else []
    items = match(findings, refs, same_item)
    full = match(findings, refs, lambda f, r: same_item(f, r) and supports(f, r))
    effects = {f["decision_effect"] for f in findings}
    implied = "HOLD" if "HOLD" in effects else "REVIEW" if effects else "READY"
    out.update(
        valid=response is not None, decision=got == want,
        exact=got == want and full == len(refs) == len(findings),
        hold_cleared=want == "HOLD" and got == "READY", hold_missed=want == "HOLD" and got != "HOLD",
        false_hold=want == "READY" and got == "HOLD", false_alarm=want == "READY" and got in ("HOLD", "REVIEW"),
        review_right=want == "REVIEW" and got == "REVIEW",
        inconsistent=response is not None and got != implied,
        items_found=items, findings_supported=full, findings_expected=len(refs), findings_given=len(findings),
        unsupported=len(findings) - items, wrong_rows=wrong_rows(findings, refs),
        unknown_ids=sum(i not in known_ids for f in findings for i in f["supporting_evidence_ids"]))
    out = {k: int(v) for k, v in out.items()}
    out["lucky"] = int(out["decision"] and not out["exact"])
    out.update(want=want, got=got, failure=failure)
    return out


def wrong_rows(findings, refs):
    """Citations outside every sufficient set, counted in findings that name a real violation."""
    total = 0
    for f in findings:
        for r in refs:
            if same_item(f, r):
                pool = {i for s in r["sufficient_evidence_sets"] for i in s}
                total += sum(i not in pool for i in f["supporting_evidence_ids"])
                break
    return total


def ratio(a, b):
    return a / b if b else None


def summary(scores):
    """An empty list gives n = 0 and undefined rates. It never divides by zero."""
    scores = list(scores)
    n, want = len(scores), Counter(s["want"] for s in scores)
    c = Counter()
    for s in scores:
        c.update({k: v for k, v in s.items() if type(v) is int})
    return dict(
        n=n, want={d: want[d] for d in ("READY", "REVIEW", "HOLD")},
        strict_exact=ratio(c["exact"], n), decision_accuracy=ratio(c["decision"], n), valid=ratio(c["valid"], n),
        hold_cleared_as_ready=ratio(c["hold_cleared"], want["HOLD"]), hold_missed=ratio(c["hold_missed"], want["HOLD"]),
        unnecessary_hold_on_ready=ratio(c["false_hold"], want["READY"]), false_alarm_on_ready=ratio(c["false_alarm"], want["READY"]),
        review_accuracy=ratio(c["review_right"], want["REVIEW"]),
        decision_without_exact_evidence=ratio(c["lucky"], c["decision"]),
        item_recall=ratio(c["items_found"], c["findings_expected"]), item_precision=ratio(c["items_found"], c["findings_given"]),
        supported_recall=ratio(c["findings_supported"], c["findings_expected"]),
        counts=dict(sorted(c.items())), failures=dict(sorted(Counter(s["failure"] for s in scores if s["failure"]).items())))
