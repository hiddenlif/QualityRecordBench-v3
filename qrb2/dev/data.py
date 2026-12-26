"""Public development packages and strict submission parsing."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from qrb2.grade import score
from .checker import check
from .policy import read

DATA = Path(__file__).resolve().parents[2] / "development"


def level(case):
    if any(r["kind"] == "note" for r in case["rows"]):
        return "dense"
    if any(r["entity"] != case["subject"] for r in case["rows"]):
        return "mixed"
    if any(v is False for r in case["rows"] for v in r.values()):
        return "filtered"
    return "short"


def packages():
    raw = (DATA / "cases.jsonl").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != (DATA / "cases.sha256").read_text().strip():
        raise ValueError("Development data changed")
    seen = set()
    coverage = Counter()
    packs = []
    for line in raw.splitlines():
        case = json.loads(line)
        if case["case_id"] in seen:
            raise ValueError("Duplicate package")
        seen.add(case["case_id"])
        key = check(case)
        if not score(key, read(case))["exact"]:
            raise ValueError(f"Checker disagreement on {case['case_id']}")
        codes = list(case["rules"])
        mask = sum(1 << codes.index(f["code"]) for f in key["findings"])
        coverage[case["family"], level(case), mask] += 1
        packs.append((case, key))
    if len(coverage) != 512 or any(n != {0: 11, 8: 7}.get(m, 1) for (_, _, m), n in coverage.items()):
        raise ValueError("Unexpected factorial coverage")
    return packs


def reject(value):
    raise ValueError(f"Invalid JSON value or repeated field: {value}")


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            reject(key)
        result[key] = value
    return result


def submissions(path, packs):
    answers = {}
    with path.open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line, object_pairs_hook=unique, parse_constant=reject)
            if (type(row) is not dict or set(row) != {"case_id", "response"}
                    or type(row["case_id"]) is not str or row["case_id"] in answers):
                raise ValueError("Expected one case_id and response per unique package")
            answers[row["case_id"]] = row["response"]
    if set(answers) != {case["case_id"] for case, _ in packs}:
        raise ValueError("Provide all 1,024 development IDs exactly once")
    return answers
