"""Paired scope diagnostic, separate from the locked relations replay."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random
import sys

from .check import review
from .experiment import POOLED, measurement, pooled
from .generate import generate

SNAPSHOT = Path(__file__).resolve().parents[2] / "relations/scope-results.json"


def numeric_marker(row):
    for key, value in row.items():
        if key in ("entity", "id"):
            continue
        values = value if isinstance(value, list) else [value]
        if any(type(v) is int and 20 <= v <= 29 for v in values):
            return True
    return False


def match(case, donor, rng):
    subject = case["subject"]
    other, = {r["entity"] for r in case["rows"] if r["entity"] != subject}
    rows = [dict(r) for r in case["rows"] if r["entity"] == subject]
    rows.extend(dict(r, entity=other) for r in donor["rows"] if r["entity"] == donor["subject"])
    rng.shuffle(rows)
    for i, row in enumerate(rows, 1):
        row["id"] = f"R{i}"
    return dict(case, rows=rows)


def diagnostic():
    rng = Random(77131)
    groups = defaultdict(list)
    for case, _, key in generate():
        if case["code"] in POOLED:
            groups[case["code"]].append((case, key))
    counts = defaultdict(Counter)
    shifts = Counter()
    for code, group in groups.items():
        rng.shuffle(group)
        for i, (source, expected) in enumerate(group):
            donor, _ = group[i - 1]
            variant = match(source, donor, rng)
            pair = []
            for name, case in [("original", source), ("matched", variant)]:
                marked = {row["entity"] for row in case["rows"] if numeric_marker(row)}
                a, = [r for r in case["rows"] if r["kind"] == case["cite"] and r["entity"] == case["subject"]]
                key = a["id"] if expected is not None else None
                if review(case) != key:
                    raise ValueError("Scoped answer changed under distractor replacement")
                stats = measurement(case, key, pooled(case))
                stats.update(identified=int(marked == {case["subject"]}), ambiguous=int(len(marked) == 2))
                counts[name].update(stats)
                counts[name + "_" + code].update(stats)
                pair.append(stats["exact"])
            shifts[("lost", "gained")[pair[1]]] += int(pair[0] != pair[1])
    return dict(scores=dict(counts), paired=shifts)


if __name__ == "__main__":
    result = diagnostic()
    if sys.argv[1:] == ["--check"]:
        if result != json.loads(SNAPSHOT.read_bytes()):
            raise ValueError("Scope diagnostic differs from snapshot")
        print("Verified original and matched entities for 256 pairs")
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
