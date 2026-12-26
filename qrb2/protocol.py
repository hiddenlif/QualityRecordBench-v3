"""Solver-facing contract. All names and policies are fictional."""
import json

INSTRUCTION = (
    "Audit only rows whose entity equals subject. Apply only listed rules. "
    "Return one JSON object like "
    '{"decision":"HOLD","findings":[{"code":"CODE","evidence_id":"A"}]}. '
    "Replace CODE with a rule key and A with the requested row id. "
    "List each triggered rule once. HOLD for any violation, even with missing data. "
    "Otherwise REVIEW for a triggered missing-data rule, else READY with []. "
    "No other fields or prose.\n"
)


def prompt(case):
    return INSTRUCTION + json.dumps(case, separators=(",", ":"))
