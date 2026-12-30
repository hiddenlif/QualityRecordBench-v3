"""Deterministic readers. They see the package and never the injected conditions or the key.

subject=False audits every entity. eligible=False ignores void and withdrawn status, effective dates of
amendments and policies, and treats approval as effect for revisions."""
from itertools import combinations


def finding(rule, item, effect, sets):
    return dict(rule_id=rule, affected_item_id=item, decision_effect=effect, supporting_evidence_ids=sets)


def current_policy(pkg, eligible):
    pool = [p for p in pkg["policies"] if not eligible or p["effective"] <= pkg["review_date"]]
    return max(pool, key=lambda p: p["effective"])


def read(pkg, subject=True, eligible=True, missing=True, rules=True):
    pol, t, out = current_policy(pkg, eligible), pkg["tables"], []
    pid, scope = pol["policy_id"], pkg["scope"]
    if pkg["family"] == "ADM-01":
        for line in t["purchase_order_lines"]:
            if subject and line["po"] != scope:
                continue
            item = line["line_id"]
            amds = [a for a in t["amendments"] if a["line_id"] == item and a["status"] == "signed"
                    and (not eligible or a["effective"] <= pkg["review_date"])]
            gov = max(amds, key=lambda a: a["effective"]) if amds else None
            ceiling = gov["new_ceiling"] if gov else line["original_ceiling"]
            source = gov["amendment_id"] if gov else item
            recs = [r for r in t["receipts"] if r["line_id"] == item and (not eligible or r["status"] == "posted")]
            if rules and sum(r["amount"] for r in recs) * 100 > ceiling * (100 + pol["tolerance"]):
                size = next(n for n in range(1, len(recs) + 1)
                            if any(sum(r["amount"] for r in c) > ceiling for c in combinations(recs, n)))
                pick = next(c for c in combinations(recs, size) if sum(r["amount"] for r in c) > ceiling)
                out.append(finding("PO_CEILING_EXCEEDED", item, "HOLD", [pid, source, *(r["receipt_id"] for r in pick)]))
            out += [finding("RECEIVING_REPORT_MISSING", r["receipt_id"], "REVIEW", [pid, r["receipt_id"] + "#receiving_report"])
                    for r in recs if missing and not r["receiving_report"]]
    elif pkg["family"] == "ADM-03":
        for q in t["requests"]:
            if subject and q["department"] != scope or eligible and q["status"] != "decided":
                continue
            apps = [a for a in t["approvals"] if a["request_id"] == q["request_id"]]
            out_of = {r["member"] for r in t["recusals"] if r["request_id"] == q["request_id"]}
            good = [a for a in apps if a["approved_on"] <= q["closing_date"] and a["member"] not in out_of]
            if rules and len(good) < pol["quorum"]:
                out.append(finding("QUORUM_NOT_MET", q["request_id"], "HOLD", [pid, q["request_id"], *(a["approval_id"] for a in apps)]))
            out += [finding("SIGNATURE_MISSING", a["approval_id"], "REVIEW", [pid, a["approval_id"] + "#signature_ref"])
                    for a in apps if missing and not a["signature_ref"]]
    else:
        when = "effective" if eligible else "approved"
        for w in t["work_records"]:
            if subject and w["site"] != scope or eligible and w["status"] != "complete":
                continue
            revs = [r for r in t["revisions"] if r["document"] == w["document"] and r[when] <= w["work_date"]]
            right = max(revs, key=lambda r: r[when])["revision_id"]
            if rules and w["revision_used"] != right:
                out.append(finding("WRONG_REVISION_USED", w["work_id"], "HOLD", [pid, w["work_id"], right]))
            if missing and not w["acknowledgement_ref"]:
                out.append(finding("ACKNOWLEDGEMENT_MISSING", w["work_id"], "REVIEW", [pid, w["work_id"] + "#acknowledgement_ref"]))
    effects = {f["decision_effect"] for f in out}
    return dict(decision="HOLD" if "HOLD" in effects else "REVIEW" if effects else "READY", findings=out)


BASELINES = {
    "Always READY": lambda p: dict(decision="READY", findings=[]),
    "Missing-field only": lambda p: read(p, rules=False),
    "Unfiltered": lambda p: read(p, subject=False, eligible=False),
    "Subject only": lambda p: read(p, eligible=False),
    "Eligibility only": lambda p: read(p, subject=False),
    "Full policy oracle": lambda p: read(p),
}
