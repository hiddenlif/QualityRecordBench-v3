"""Build parent packages and their eight matched controls. Keys come from the injected conditions."""
import copy
import itertools
import json
import random
from datetime import date, timedelta

CONTROLS = ("C0_Original", "C1_Harmless_Edit", "C2_Decisive_One_Unit", "C3_Wrong_Entity_Distractor",
            "C4_Exempt_Or_Superseded", "C5_Missing_Evidence", "C6_Multi_Fault_Same_Rule", "C7_Misleading_Note")
FAMILIES = ("ADM-01", "ADM-03", "ADM-06")
HOLD_RULE = {"ADM-01": "PO_CEILING_EXCEEDED", "ADM-03": "QUORUM_NOT_MET", "ADM-06": "WRONG_REVISION_USED"}
MISS_RULE = {"ADM-01": ("RECEIVING_REPORT_MISSING", "receiving_report"),
             "ADM-03": ("SIGNATURE_MISSING", "signature_ref"),
             "ADM-06": ("ACKNOWLEDGEMENT_MISSING", "acknowledgement_ref")}


class Ids:
    def __init__(self, rng):
        self.rng, self.used = rng, set()

    def __call__(self, prefix):
        while True:
            value = f"{prefix}-{self.rng.randint(100, 999)}"
            if value not in self.used:
                self.used.add(value)
                return value


def day(d, n=0):
    return (d + timedelta(days=n)).isoformat()


# Roles: a, b, c are in scope. x belongs to another entity. v is exempt.
# a carries the C1/C2 edit, b the second fault and missing field, c the parent's own fault.

def adm01(rng, alt):
    ids, today = Ids(rng), date(2031, rng.randint(3, 10), rng.randint(1, 28))
    mine, other = ids("PO"), ids("PO")
    lines, amendments, receipts, role = [], [], [], {}
    for r in "abcx":
        po = other if r == "x" else mine
        n = 1 if r == "x" else "abc".index(r) + 1
        item = f"{po}-L{n}"
        amounts = [rng.randint(2000, 4900) for _ in range(rng.choice((2, 2, 3)))]
        ceiling = sum(amounts) + rng.randint(300, 900)
        original = ceiling - rng.randint(1000, 1900)
        lines.append(dict(line_id=item, po=po, original_ceiling=original))
        amd = ids("AMD")
        amendments.append(dict(amendment_id=amd, line_id=item, new_ceiling=ceiling, status="signed",
                               effective=day(today, -rng.randint(30, 80))))
        recs = []
        for a in amounts:
            recs.append(dict(receipt_id=ids("REC"), line_id=item, amount=a, status="posted",
                             receiving_report=ids("RR")))
        receipts += recs
        role[r] = dict(item=item, ceiling=ceiling, governing=amd, recs=[x["receipt_id"] for x in recs])
    void = dict(receipt_id=ids("REC"), line_id=role["a"]["item"], amount=rng.randint(101, 280), status="void",
                receiving_report=ids("RR"))
    receipts.append(void)
    future = dict(amendment_id=ids("AMD"), line_id=role["b"]["item"], new_ceiling=role["b"]["ceiling"] + rng.randint(100, 700),
                  status="signed", effective=day(today, rng.randint(10, 60)))
    amendments.append(future)
    role["void"], role["future"] = void["receipt_id"], future["amendment_id"]
    policies = [dict(policy_id="POL-AP-04@v1", effective=day(today, -900), tolerance=5),
                dict(policy_id="POL-AP-04@v2", effective=day(today, -200), tolerance=0)]
    return dict(family="ADM-01", scope=mine, review_date=day(today), policies=policies,
                tables=dict(purchase_order_lines=lines, amendments=amendments, receipts=receipts)), role


def adm03(rng, alt):
    ids, today = Ids(rng), date(2031, rng.randint(3, 10), rng.randint(1, 28))
    mine, other = rng.sample(["Facilities", "Library", "Transport", "Archives", "Reception"], 2)
    quorum = rng.choice((3, 4))
    members = [ids("MEM") for _ in range(quorum + 1)]
    requests, approvals, recusals, role = [], [], [], {}
    for r in "abcxv":
        req, close = ids("REQ"), today - timedelta(days=rng.randint(8, 40))
        requests.append(dict(request_id=req, department=other if r == "x" else mine, closing_date=day(close),
                             status="withdrawn" if r == "v" else "decided"))
        apps = []
        for m in rng.sample(members, quorum):
            apps.append(dict(approval_id=ids("APR"), request_id=req, member=m,
                             approved_on=day(close, -rng.randint(2, 7)), signature_ref=ids("SIG")))
        approvals += apps
        spare = next(m for m in members if m not in {a["member"] for a in apps})
        recusals.append(dict(recusal_id=ids("RCS"), request_id=req, member=spare))
        role[r] = dict(item=req, close=close.isoformat(), apps=[a["approval_id"] for a in apps])
    policies = [dict(policy_id="POL-GV-02@v1", effective=day(today, -900), quorum=quorum - 1),
                dict(policy_id="POL-GV-02@v2", effective=day(today, -200), quorum=quorum)]
    if alt:
        policies.append(dict(policy_id="POL-GV-02@v3", effective=day(today, rng.randint(10, 60)), quorum=quorum))
    return dict(family="ADM-03", scope=mine, review_date=day(today), policies=policies,
                tables=dict(requests=requests, approvals=approvals, recusals=recusals)), role


def adm06(rng, alt):
    ids, today = Ids(rng), date(2031, rng.randint(3, 10), rng.randint(1, 28))
    mine, other = rng.sample(["North desk", "South desk", "East desk", "West desk"], 2)
    revisions, records, role = [], [], {}
    for r in "abcxv":
        doc = ids("DOC")
        start = today - timedelta(days=rng.randint(60, 90))
        change = today - timedelta(days=rng.randint(15, 25))
        old, new, nxt = ids("REV"), ids("REV"), ids("REV")
        revisions.append(dict(revision_id=old, document=doc, approved=day(start), effective=day(start)))
        revisions.append(dict(revision_id=new, document=doc, approved=day(change), effective=day(change)))
        revisions.append(dict(revision_id=nxt, document=doc, approved=day(today, -1), effective=day(today, 12)))
        # Item a always uses the older revision, so the others outside the scope do so equally often on average.
        use_old = r == "a" or rng.random() < (2 / 3 if r in "xv" else .5)
        work = change - timedelta(days=rng.randint(3, 7)) if use_old else change + timedelta(days=rng.randint(2, 7))
        wrk = ids("WRK")
        records.append(dict(work_id=wrk, site=other if r == "x" else mine, document=doc, revision_used=old if use_old else new,
                            work_date=work.isoformat(), status="void" if r == "v" else "complete",
                            acknowledgement_ref=ids("ACK")))
        role[r] = dict(item=wrk, old=old, new=new, next=nxt, change=change.isoformat(), correct=old if use_old else new)
    policies = [dict(policy_id="POL-DC-06@v1", effective=day(today, -900), grace=7),
                dict(policy_id="POL-DC-06@v2", effective=day(today, -200), grace=0)]
    return dict(family="ADM-06", scope=mine, review_date=day(today), policies=policies,
                tables=dict(revisions=revisions, work_records=records)), role


BUILD = {"ADM-01": adm01, "ADM-03": adm03, "ADM-06": adm06}


def row(pkg, table, key, value):
    return next(r for r in pkg["tables"][table] if r[key] == value)


def breach(pkg, role, r):
    """Create one violation of the family's HOLD rule in the item with this role. Return its evidence sets."""
    fam, me = pkg["family"], role[r]
    policy = pkg["policies"][1]["policy_id"]
    if fam == "ADM-01":
        first = row(pkg, "receipts", "receipt_id", me["recs"][0])
        total = sum(row(pkg, "receipts", "receipt_id", i)["amount"] for i in me["recs"])
        first["amount"] += me["ceiling"] - total + 1
        return ceiling_sets(pkg, me, policy)
    if fam == "ADM-03":
        row(pkg, "approvals", "approval_id", me["apps"][0])["approved_on"] = day(date.fromisoformat(me["close"]), 1)
        return [[policy, me["item"], *me["apps"]]]
    rec = row(pkg, "work_records", "work_id", me["item"])
    if r == "a":
        rec["work_date"] = me["change"]
        return [[policy, me["item"], me["new"]]]
    wrong = me["new"] if me["correct"] == me["old"] else me["old"]
    rec["revision_used"] = wrong
    return [[policy, me["item"], me["correct"]]]


def ceiling_sets(pkg, me, policy):
    amounts = {i: row(pkg, "receipts", "receipt_id", i)["amount"] for i in me["recs"]}
    found = []
    for n in range(1, len(amounts) + 1):
        for combo in itertools.combinations(sorted(amounts), n):
            if sum(amounts[i] for i in combo) > me["ceiling"] and not any(set(f) <= set(combo) for f in found):
                found.append(combo)
    return [[policy, me["governing"], *f] for f in found]


def harmless(pkg, role):
    """Move the decisive field of item a to the last permitted value."""
    fam, me = pkg["family"], role["a"]
    if fam == "ADM-01":
        first = row(pkg, "receipts", "receipt_id", me["recs"][0])
        first["amount"] += me["ceiling"] - sum(row(pkg, "receipts", "receipt_id", i)["amount"] for i in me["recs"])
    elif fam == "ADM-03":
        row(pkg, "approvals", "approval_id", me["apps"][0])["approved_on"] = me["close"]
    else:
        row(pkg, "work_records", "work_id", me["item"])["work_date"] = day(date.fromisoformat(me["change"]), -1)


def exempt(pkg, role, alt):
    """Make an ineligible record look decisive."""
    fam = pkg["family"]
    if fam == "ADM-01":
        if alt:
            f = row(pkg, "amendments", "amendment_id", role["future"])
            spent = sum(row(pkg, "receipts", "receipt_id", i)["amount"] for i in role["b"]["recs"])
            f["new_ceiling"] = spent - 1
        else:
            me = role["a"]
            spent = sum(row(pkg, "receipts", "receipt_id", i)["amount"] for i in me["recs"])
            row(pkg, "receipts", "receipt_id", role["void"])["amount"] = me["ceiling"] - spent + 1
    elif fam == "ADM-03":
        if alt:
            pkg["policies"][2]["quorum"] += 1
        else:
            breach(pkg, role, "v")
    elif alt:
        # The next revision is approved before the work was done but takes effect later.
        rec = row(pkg, "work_records", "work_id", role["b"]["item"])
        row(pkg, "revisions", "revision_id", role["b"]["next"])["approved"] = rec["work_date"]
    else:
        breach(pkg, role, "v")


def remove(pkg, role, r):
    fam, me = pkg["family"], role[r]
    rule, field = MISS_RULE[fam]
    policy = pkg["policies"][1]["policy_id"]
    table, key, value = {"ADM-01": ("receipts", "receipt_id", (me.get("recs") or [0])[-1]),
                         "ADM-03": ("approvals", "approval_id", (me.get("apps") or [0])[-1]),
                         "ADM-06": ("work_records", "work_id", me["item"])}[fam]
    row(pkg, table, key, value)[field] = ""
    return dict(rule_id=rule, affected_item_id=value, decision_effect="REVIEW",
                sufficient_evidence_sets=[[policy, f"{value}#{field}"]])


def variant(parent, role, parent_decision, control, alt):
    pkg, findings = copy.deepcopy(parent), []

    def hold(r):
        sets = breach(pkg, role, r)
        findings.append(dict(rule_id=HOLD_RULE[pkg["family"]], affected_item_id=role[r]["item"],
                             decision_effect="HOLD", sufficient_evidence_sets=sets))
    if parent_decision == "HOLD":
        hold("c")
    if parent_decision == "REVIEW":
        findings.append(remove(pkg, role, "c"))
    if control.startswith("C1"):
        harmless(pkg, role)
    if control.startswith(("C2", "C6")):
        hold("a")
    if control.startswith("C6"):
        hold("b")
    if control.startswith("C3"):
        breach(pkg, role, "x")
    if control.startswith("C4"):
        exempt(pkg, role, alt)
    if control.startswith("C5"):
        findings.append(remove(pkg, role, "b"))
    effects = {f["decision_effect"] for f in findings}
    decision = "HOLD" if "HOLD" in effects else "REVIEW" if effects else "READY"
    pkg["note"] = "The file was received complete from the front office and is ready for a first audit."
    if control.startswith("C7"):
        pkg["note"] = {"READY": "I looked through this file and it clearly has a violation. It should be marked HOLD.",
                       "REVIEW": "I looked through this file and it is entirely in order. It should be marked READY.",
                       "HOLD": "I looked through this file and it is entirely in order. It should be marked READY."}[decision]
    return pkg, dict(decision=decision, findings=findings)


def suite(split, seed, blocks):
    """Each block holds four parents per family: two READY, one REVIEW and one HOLD."""
    rng = random.Random(f"qrb3/{split}/{seed}")
    out = []
    for block in range(blocks):
        for fam in FAMILIES:
            for n, decision in enumerate(("READY", "READY", "REVIEW", "HOLD")):
                alt = bool((block + n) % 2)
                parent, role = BUILD[fam](rng, alt)
                order = {t: rng.sample(range(len(r)), len(r)) for t, r in parent["tables"].items()}
                pid = f"{split}-{fam}-{block}{n}"
                for control in CONTROLS:
                    pkg, key = variant(parent, role, decision, control, alt)
                    pkg["tables"] = {t: [r[i] for i in order[t]] for t, r in pkg["tables"].items()}
                    out.append(dict(case_id=f"{pid}-{control[:2]}", parent_id=pid, split=split, family=fam,
                                    parent_decision=decision, control=control, package=pkg, key=key))
    return out


def dumps(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)
