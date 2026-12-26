"""Create a numeric-only measurement bundle. Run from the repository root."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODELS = {
    "smol17": "HuggingFaceTB/SmolLM2-1.7B-Instruct",
    "qwen15": "Qwen/Qwen2.5-1.5B-Instruct",
    "qwen3": "Qwen/Qwen2.5-3B-Instruct",
    "phi35": "microsoft/Phi-3.5-mini-instruct",
    "mistral7": "mistralai/Mistral-7B-Instruct-v0.3",
    "qwen7": "Qwen/Qwen2.5-7B-Instruct",
}
FAMILIES = ("approvals", "inventory", "invoices", "orders", "receipts", "revisions", "support", "training")
LEVELS = ("short", "filtered", "mixed", "dense")
DRAWS = {0: "greedy", 29: "draw29", 71: "draw71"}
COUNTS = ("valid", "decision", "exact", "supported", "unsupported", "missed", "at_limit")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(entries):
    require(len(entries) == len(dict(entries)), "Duplicate JSON field")
    return dict(entries)


def read(name):
    return json.loads((ROOT / name).read_bytes(), object_pairs_hook=unique)


def verify_scores(rows, report, cap=False):
    n = sum(row["n"] for row in rows)
    totals = {k: sum(row[k] for row in rows) for k in (*COUNTS, "codes")}
    predicted = totals["supported"] + totals["unsupported"]
    required = totals["supported"] + totals["missed"]
    expected = {k: totals[k] / n for k in ("valid", "decision", "exact")}
    expected.update(n=n, missed=totals["missed"], unsupported=totals["unsupported"],
                    precision=totals["supported"] / predicted if predicted else None,
                    recall=totals["supported"] / required if required else None,
                    code_recall=totals["codes"] / required if required else None)
    if cap:
        expected["at_limit"] = totals["at_limit"]
    for key, value in expected.items():
        require(key in report and report[key] == value, f"Metric mismatch in {key}")


def bundle():
    evidence = read("model_evidence.json")
    summaries = read("model_summary.json")
    require(set(evidence) == set(summaries) == set(MODELS), "Checkpoint set changed")
    requirements = {}
    packed = []
    for model, repository in MODELS.items():
        entry = evidence[model]
        report = summaries[model]
        require(entry["meta"]["model"] == repository, "Checkpoint order or identity changed")
        grid = {}
        for row in entry["records"]:
            require(set(row) == {"group", "value", "seed", "n", "codes", *COUNTS}, "Unexpected evidence fields")
            require(all(type(row[k]) is int and row[k] >= 0 for k in (*COUNTS, "codes", "n", "seed")), "Non-count field")
            group = row["group"], row["value"]
            require(row["n"] == {"family": 4, "level": 8}[group[0]], "Unexpected group size")
            require(0 <= row["exact"] <= row["decision"] <= row["valid"] <= row["n"] and row["at_limit"] <= row["n"],
                    "Inconsistent counts")
            index = row["seed"], *group
            require(index not in grid, "Repeated aggregate")
            grid[index] = row
            required = row["supported"] + row["missed"]
            require(requirements.setdefault(group, required) == required, "Inconsistent reference denominator")
        require(len(grid) == 36, "Expected 12 aggregates per run")
        runs = []
        for seed, name in DRAWS.items():
            families = [grid[seed, "family", family] for family in FAMILIES]
            levels = [grid[seed, "level", level] for level in LEVELS]
            for field in COUNTS:
                require(sum(row[field] for row in families) == sum(row[field] for row in levels), "Marginal disagreement")
            verify_scores(families, report[name], cap=True)
            if seed == 0:
                for row in families + levels:
                    verify_scores([row], report[row["group"]][row["value"]])
            runs.append([[row[k] for k in COUNTS] for row in families + levels])
        require(set(entry["switches"]) == set(FAMILIES), "Missing paired family results")
        changes = [entry["switches"][family] for family in FAMILIES]
        require(all(type(v) is int and 0 <= v <= 4 for v in changes), "Invalid switch count")
        require(sum(changes) == report["exact_credit_switches"], "Paired exact count changed")
        packed.append([runs, changes])
    require(all(type(v) is int for runs, changes in packed for run in runs for row in run for v in row),
            "Only integer counts may be exported")
    return "const MEASUREMENTS = " + json.dumps(packed, separators=(",", ":")) + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = HERE / "measures.js"
    js = bundle()
    if args.check:
        require(path.read_text(encoding="utf8") == js, "Rebuild measures.js")
    else:
        path.write_bytes(js.encode())
    print("Verified 6 checkpoints, 3 separate runs, 12 marginal groups and numeric-only output.")
