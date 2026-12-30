"""Score frontier API runs on QualityRecordBench v3 using the exact unchanged dual graders
and 10,000-draw parent-clustered bootstrap from qrb3/analyze.py, then merge cleanly into results-v3.json.

Usage:
  python3 -m qrb3.analyze_frontier runs/frontier --spec claude="Claude Sonnet 4.5" --spec openai="GPT-4.1"
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import analyze, grade
from .__main__ import load


def score_frontier_file(rows: list[dict], path: Path, samples: list[list[str]]) -> tuple[list[dict], dict, dict]:
    meta, replies = analyze.read(path, rows)
    runs_out: dict = {}
    curves_out: dict = {}
    # Capture observed response_model snapshot if present
    snapshots = sorted({r.get("response_model", "") for r in replies.values() if r.get("response_model")})
    total_cost = round(sum(float(r.get("est_cost_usd", 0.0)) for r in replies.values()), 4)
    if meta:
        meta[0]["observed_snapshots"] = snapshots
        meta[0]["est_cost_usd"] = total_cost

    for mode in ("raw", "constrained"):
        if not all((mode, 0, r["case_id"]) in replies for r in rows):
            continue
        sc = analyze.judge(rows, replies, mode, 0)
        rec = grade.summary(sc)
        rec["output_tokens_max"] = max(replies[mode, 0, r["case_id"]]["tokens"] for r in rows)
        rec["by_control"] = analyze.by(rows, sc, "control")
        rec["by_family"] = analyze.by(rows, sc, "family")
        if mode == "raw":
            fixed = grade.summary(analyze.judge(rows, replies, mode, 0, repair=True))
            rec["after_fence_removal"] = {k: fixed[k] for k in ("valid", "strict_exact", "decision_accuracy")}
        table = analyze.sums(rows, sc)
        curves_out[mode] = {k: analyze.boot(table, k, samples) for k in analyze.METRICS}
        rec["ci95"] = {k: analyze.interval(v) for k, v in curves_out[mode].items()}
        runs_out[mode] = rec
    return meta, runs_out, curves_out


def format_frontier_tables(result: dict, model_labels: dict[str, str]) -> str:
    out = [
        "| Method | Strict exact | Decision | HOLD cleared as READY | HOLD on READY | REVIEW right | Right decision, wrong evidence | Unsupported findings | Wrong citations | Invalid |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    def line(name: str, s: dict) -> None:
        ci = s.get("ci95") or {}
        cell = lambda k: analyze.pct(s[k]) + (f" ({100 * ci[k][0]:.0f} to {100 * ci[k][1]:.0f})" if ci.get(k) else "")
        c = s["counts"]
        fails = ", ".join(f"{v} {k}" for k, v in s["failures"].items()) or "0"
        out.append("| " + " | ".join([name, *(cell(k) for k in analyze.METRICS), str(c.get("unsupported", 0)), str(c.get("wrong_rows", 0)), fails]) + " |")

    for m, label in model_labels.items():
        for mode in ("raw", "constrained"):
            rk = f"test/{m}/{mode}/0"
            if rk in result["runs"]:
                line(f"{label}, {mode}", result["runs"][rk])

    # By-control table for frontier models
    cols = [(m, mode) for m in model_labels for mode in ("raw", "constrained") if f"test/{m}/{mode}/0" in result["runs"]]
    if cols:
        out += [
            "",
            "| Control | " + " | ".join(f"{model_labels[m]}, {mode}" for m, mode in cols) + " |",
            "| --- |" + " ---: |" * len(cols),
        ]
        controls = list(result["runs"][f"test/{cols[0][0]}/{cols[0][1]}/0"]["by_control"].keys())
        for c in controls:
            cells = [result["runs"][f"test/{m}/{mode}/0"]["by_control"][c] for m, mode in cols]
            out.append(
                f"| {c.replace('_', ' ')} | "
                + " | ".join(f"{analyze.pct(x['decision_accuracy'])} / {analyze.pct(x['strict_exact'])}" for x in cells)
                + " |"
            )
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path, help="Directory holding test.prompts-<key>.jsonl files")
    ap.add_argument("--spec", action="append", required=True, help="key=Display Label (e.g., claude=Claude Sonnet 4.5)")
    ap.add_argument("--results", type=Path, default=Path(__file__).parent.parent / "results-v3.json")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)

    model_labels: dict[str, str] = {}
    for item in a.spec:
        k, label = item.split("=", 1)
        model_labels[k.strip()] = label.strip()

    rows = load("test")
    parents = sorted({r["parent_id"] for r in rows})
    samples = analyze.draws(parents)
    result = json.loads(a.results.read_text(encoding="utf8"))

    curves: dict[tuple[str, str], dict] = {}
    for key in model_labels:
        path = a.folder / f"test.prompts-{key}.jsonl"
        if not path.exists():
            raise SystemExit(f"Missing file: {path}")
        meta, runs_out, curves_out = score_frontier_file(rows, path, samples)
        result["meta"][f"test/{key}"] = meta
        for mode, rec in runs_out.items():
            result["runs"][f"test/{key}/{mode}/0"] = rec
            curves[(key, mode)] = curves_out[mode]

    # Paired raw vs constrained and cross-frontier diffs on the exact same 10,000 bootstrap draws
    keys = list(model_labels.keys())
    pairs = [((k, "raw"), (k, "constrained")) for k in keys if (k, "raw") in curves and (k, "constrained") in curves]
    if len(keys) >= 2:
        for mode in ("raw", "constrained"):
            if (keys[0], mode) in curves and (keys[1], mode) in curves:
                pairs.append(((keys[0], mode), (keys[1], mode)))
    for pair_a, pair_b in pairs:
        for k in analyze.METRICS:
            diff = [y - x for x, y in zip(curves[pair_a][k], curves[pair_b][k]) if x is not None and y is not None]
            result["paired"].setdefault(f"{'/'.join(pair_b)} minus {'/'.join(pair_a)}", {})[k] = {
                "difference": analyze.minus(result, pair_a, pair_b, k),
                "ci95": analyze.interval(diff),
            }

    if not a.no_write:
        a.results.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    print(format_frontier_tables(result, model_labels))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
