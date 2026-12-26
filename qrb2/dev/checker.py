"""Second implementation using fixed column definitions and signed differences."""
from collections import defaultdict

# Header, measure row, flag, units, threshold, permitted sign of sum minus threshold,
# compared fields, forbidden sign of left minus right, status row, trigger, pass, nullable.
FIELDS = {
    "orders": ("order", "line", "included", "units", "requested", {0},
               "warehouse", "routing", {-1, 1}, "authorization", "rush", "approved", "buyer"),
    "invoices": ("invoice", "charge", "billable", "cents", "ceiling", {-1, 0},
                 "currency", "contract", {-1, 1}, "match", "payable", "matched", "tax_zone"),
    "approvals": ("request", "vote", "yes", "weight", "quorum", {0, 1},
                  "requester", "approver", {0}, "delegation", "proxy", "valid", "mandate"),
    "receipts": ("receipt", "parcel", "accepted", "count", "declared", {0},
                 "arrival", "dispatch", {-1}, "acknowledgement", "tracked", "signed", "carrier"),
    "inventory": ("stock", "bin", "available", "balance", "reserve", {0, 1},
                  "site", "register", {-1, 1}, "transfer", "outgoing", "posted", "owner"),
    "revisions": ("edition", "change", "applied", "pages", "limit", {-1, 0},
                  "published", "approved", {-1}, "archive", "replaced", "retired", "editor"),
    "training": ("course", "session", "attended", "minutes", "minimum", {0, 1},
                 "trainer", "learner", {0}, "credit", "mandatory", "verified", "roster"),
    "support": ("ticket", "entry", "public", "minutes", "reported", {0},
                "closed", "opened", {-1}, "escalation", "urgent", "assigned", "queue"),
}


def sign(value):
    return (value > 0) - (value < 0)


def check(case):
    head, detail, flag, unit, target, allowed, left, right, forbidden, control, applies, ok, field = FIELDS[case["family"]]
    grouped = defaultdict(list)
    for row in case["rows"]:
        grouped[row["entity"], row["kind"]].append(row)
    subject = case["subject"]
    header, = grouped[subject, head]
    violations = {}
    difference = -header[target]
    for row in grouped[subject, detail]:
        if row[flag] is True:
            difference += row[unit]
    if sign(difference) not in allowed:
        violations[target] = header
    if sign(header[left] - header[right]) in forbidden:
        violations[left] = header
    for row in grouped[subject, control]:
        if row[applies] is True and row["status"] != ok:
            if control in violations:
                raise ValueError("Ambiguous control citation")
            violations[control] = row
    disposition = "HOLD" if violations else "READY"
    if header[field] is None:
        violations[field] = header
        if disposition == "READY":
            disposition = "REVIEW"

    findings = [{"code": f"{head}_{name}".upper(), "evidence_id": row["id"]}
                for name, row in violations.items()]
    return {"decision": disposition, "findings": findings}
