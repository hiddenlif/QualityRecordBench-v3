"""Render the prompt. Nothing outside the package reaches the text."""
RULE_TEXT = {
    "ADM-01": """- PO_CEILING_EXCEEDED (HOLD): the affected item is a purchase order line. Its posted receipts add up to more than its ceiling. Cite the policy version in effect, the record that sets the ceiling in effect (the amendment, or the line itself if no amendment is in effect) and enough posted receipts of that line to pass the ceiling.
- RECEIVING_REPORT_MISSING (REVIEW): the affected item is a posted receipt whose receiving_report is blank. Cite the policy version in effect and the blank location.""",
    "ADM-03": """- QUORUM_NOT_MET (HOLD): the affected item is a decided request without enough valid approvals. Cite the policy version in effect, the request and every approval listed for that request.
- SIGNATURE_MISSING (REVIEW): the affected item is an approval of a decided request whose signature_ref is blank. Cite the policy version in effect and the blank location.""",
    "ADM-06": """- WRONG_REVISION_USED (HOLD): the affected item is a complete work record that used a revision other than the one in effect on its work date. Cite the policy version in effect, the work record and the revision that was in effect on that date.
- ACKNOWLEDGEMENT_MISSING (REVIEW): the affected item is a complete work record whose acknowledgement_ref is blank. Cite the policy version in effect and the blank location.""",
}
SCOPE = {"ADM-01": "purchase order {}", "ADM-03": "requests of the {} department", "ADM-06": "work records of the {}"}
INSTRUCTION = """You audit one administrative file. Decide from the records below.

Audit scope: {scope}. Review date: {date}. Records outside the scope never cause a finding.

Report every violation as its own finding. Two items that break the same rule are two findings.
{rules}

Decision: HOLD if any finding has the effect HOLD. Otherwise REVIEW if any finding has the effect REVIEW. Otherwise READY with an empty list of findings. Report missing entries even when the decision is HOLD.

Cite records by their exact identifiers. Cite a blank entry as RECORD#field, for example ABC-000#field_name. Cite no record that the finding does not need.

Reply with one JSON object and nothing else, without Markdown:
{{"decision": "READY or REVIEW or HOLD", "findings": [{{"rule_id": "...", "affected_item_id": "...", "decision_effect": "REVIEW or HOLD", "supporting_evidence_ids": ["..."]}}]}}"""


def policy_text(family, p):
    if family == "ADM-01":
        extra = (f"Receipts may pass the ceiling by up to {p['tolerance']} percent." if p["tolerance"]
                 else "Receipts may equal the ceiling and may not pass it by any amount.")
        return ("The ceiling of a line is set by the signed amendment with the latest effective date on or before the "
                "review date. Amendments that take effect later do not count yet. Only posted receipts count. "
                "Void receipts are exempt. " + extra + " Every posted receipt needs a receiving report.")
    if family == "ADM-03":
        return (f"A decided request needs at least {p['quorum']} valid approvals. An approval is valid if it is dated on or "
                "before the closing date of the request and the member has no recusal for that request. Withdrawn requests "
                "are exempt. Every approval needs a signature reference. A missing signature reference does not make an "
                "approval invalid.")
    extra = (f"The earlier revision may still be used for {p['grace']} days after a new one takes effect." if p["grace"]
             else "A new revision applies from its effective date, that day included.")
    return ("Work must use the revision in effect on the work date. That is the revision of the document with the latest "
            "effective date on or before the work date. Approval alone does not put a revision into effect. " + extra +
            " Void work records are exempt. Every complete work record needs an acknowledgement reference.")


def table(name, rows):
    head = list(rows[0])
    lines = [" | ".join(head)] + [" | ".join(str(r[h]) if r[h] != "" else "(blank)" for h in head) for r in rows]
    return f"## Document: {name.replace('_', ' ')}\n" + "\n".join(lines)


def documents(pkg):
    parts = [f"## Document: policy {p['policy_id']}\nSigned. Effective from {p['effective']} until a later version takes effect.\n"
             + policy_text(pkg["family"], p) for p in pkg["policies"]]
    parts += [table(n, r) for n, r in pkg["tables"].items()]
    parts.append("## Document: file note\n" + pkg["note"])
    return "\n\n".join(parts)


def prompt(pkg):
    fam = pkg["family"]
    return (INSTRUCTION.format(scope=SCOPE[fam].format(pkg["scope"]), date=pkg["review_date"], rules=RULE_TEXT[fam])
            + "\n\n# Records\n\n" + documents(pkg))


def known_ids(pkg):
    """Every identifier that a finding may cite, including blank locations."""
    ids = {p["policy_id"] for p in pkg["policies"]}
    for rows in pkg["tables"].values():
        for r in rows:
            first = next(iter(r))
            ids.add(r[first])
            ids |= {f"{r[first]}#{k}" for k, v in r.items() if v == ""}
    return ids
