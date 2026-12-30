"""Response contract, strict parsing and reference-key validation."""
import json

DECISIONS = ("READY", "REVIEW", "HOLD")
RULES = {
    "PO_CEILING_EXCEEDED": "HOLD", "RECEIVING_REPORT_MISSING": "REVIEW",
    "QUORUM_NOT_MET": "HOLD", "SIGNATURE_MISSING": "REVIEW",
    "WRONG_REVISION_USED": "HOLD", "ACKNOWLEDGEMENT_MISSING": "REVIEW",
}
FIELDS = {"rule_id", "affected_item_id", "decision_effect", "supporting_evidence_ids"}
JSON_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["decision", "findings"],
    "properties": {
        "decision": {"enum": list(DECISIONS)},
        "findings": {"type": "array", "maxItems": 6, "items": {
            "type": "object", "additionalProperties": False,
            "required": ["rule_id", "affected_item_id", "decision_effect", "supporting_evidence_ids"],
            "properties": {
                "rule_id": {"enum": list(RULES)},
                "affected_item_id": {"type": "string", "maxLength": 40},
                "decision_effect": {"enum": ["REVIEW", "HOLD"]},
                "supporting_evidence_ids": {"type": "array", "minItems": 1, "maxItems": 10,
                                            "items": {"type": "string", "maxLength": 40}}}}}}}


class Invalid(ValueError):
    """A reply that earns no credit. The first argument names the failure class."""


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Invalid("duplicate_key")
        out[key] = value
    return out


def _constant(_):
    raise Invalid("not_json")


def parse(text, finish_reason="stop"):
    """Parse an unmodified reply. Nothing is repaired here."""
    if type(text) is not str or not text.strip():
        raise Invalid("empty")
    try:
        value = json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant)
    except Invalid:
        raise
    except (ValueError, RecursionError):
        if finish_reason == "length":
            raise Invalid("truncated") from None
        raise Invalid("fenced" if text.strip().startswith("```") else "not_json") from None
    return check_response(value)


def unfence(text):
    """Remove one enclosing Markdown fence. Used only for the separate repair metric."""
    lines = text.strip().split("\n")
    if len(lines) > 2 and lines[0].strip() in ("```", "```json") and lines[-1].strip() == "```":
        return "\n".join(lines[1:-1])
    return text


def check_response(value):
    if type(value) is not dict or set(value) != {"decision", "findings"}:
        raise Invalid("wrong_schema")
    if value["decision"] not in DECISIONS or type(value["findings"]) is not list:
        raise Invalid("wrong_schema")
    for item in value["findings"]:
        if type(item) is not dict or set(item) != FIELDS:
            raise Invalid("wrong_schema")
        ids = item["supporting_evidence_ids"]
        if type(ids) is not list or not ids or not all(type(i) is str and i.strip() for i in ids):
            raise Invalid("wrong_schema")
        if not all(type(item[k]) is str and item[k].strip() for k in FIELDS - {"supporting_evidence_ids"}):
            raise Invalid("wrong_schema")
    return value


def check_key(key, known_ids):
    """Refuse a faulty reference key before anything is scored against it."""
    if key["decision"] not in DECISIONS:
        raise ValueError("unknown decision in key")
    seen = set()
    for f in key["findings"]:
        name = (f["rule_id"], f["affected_item_id"])
        if name in seen:
            raise ValueError(f"finding repeated in key: {name}")
        seen.add(name)
        if RULES.get(f["rule_id"]) != f["decision_effect"]:
            raise ValueError(f"wrong effect in key: {name}")
        sets = f["sufficient_evidence_sets"]
        if not sets or any(not s for s in sets):
            raise ValueError(f"no evidence set in key: {name}")
        if any(len(set(s)) != len(s) for s in sets):
            raise ValueError(f"evidence repeated in key: {name}")
        unknown = {i for s in sets for i in s} - set(known_ids)
        if unknown:
            raise ValueError(f"unknown evidence in key: {sorted(unknown)}")
    effects = {f["decision_effect"] for f in key["findings"]}
    expected = "HOLD" if "HOLD" in effects else "REVIEW" if effects else "READY"
    if key["decision"] != expected:
        raise ValueError("key decision does not follow from its findings")
    return key
