"""python -m qrb3.analyze RUN_DIR: score saved replies and write results-v3.json plus the tables of REPORT-v3.md."""
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from . import grade, grade_independent, reference, schemas, serialize
from .__main__ import load

MODELS = {"3b": "Qwen2.5 3B", "7b": "Qwen2.5 7B", "14b": "Qwen2.5 14B"}
DRAWS = 10000
CHECKED = ("decision", "exact", "hold_cleared", "false_hold", "review_right", "lucky", "items_found", "unsupported", "wrong_rows",
           "findings_supported")


def read(path, rows):
    meta, replies = [], {}
    prompts = {r["case_id"]: hashlib.sha256(serialize.prompt(r["package"]).encode()).hexdigest() for r in rows}
    for line in path.read_text(encoding="utf8").splitlines():
        r = json.loads(line)
        if "meta" in r:
            meta.append(r["meta"])
            continue
        k = r["mode"], r["seed"], r["id"]
        assert k not in replies and r["prompt_sha"] == prompts[r["id"]], k
        replies[k] = r
    return meta, replies


def judge(rows, replies, mode, seed, repair=False):
    scores, parsed = [], []
    for r in rows:
        x = replies[mode, seed, r["case_id"]]
        try:
            text = schemas.unfence(x["text"]) if repair else x["text"]
            value, fail = schemas.parse(text, x["finish"]), None
        except schemas.Invalid as e:
            value, fail = None, e.args[0]
        scores.append(grade.score(r["key"], value, serialize.known_ids(r["package"]), fail))
        parsed.append((r["key"], value))
    t, c = grade_independent.tally(parsed), Counter()
    for s in scores:
        c.update({k: s[k] for k in CHECKED})
    assert all(c[k] == t[k] for k in CHECKED), "the two graders disagree"
    return scores


METRICS = {
    "strict_exact": (lambda s: s["exact"], lambda s: 1), "decision_accuracy": (lambda s: s["decision"], lambda s: 1),
    "hold_cleared_as_ready": (lambda s: s["hold_cleared"], lambda s: s["want"] == "HOLD"),
    "unnecessary_hold_on_ready": (lambda s: s["false_hold"], lambda s: s["want"] == "READY"),
    "review_accuracy": (lambda s: s["review_right"], lambda s: s["want"] == "REVIEW"),
    "decision_without_exact_evidence": (lambda s: s["lucky"], lambda s: s["decision"]),
}


def sums(rows, scores):
    out = defaultdict(lambda: {m: [0, 0] for m in METRICS})
    for r, s in zip(rows, scores, strict=True):
        for m, (a, b) in METRICS.items():
            out[r["parent_id"]][m][0] += a(s)
            out[r["parent_id"]][m][1] += b(s)
    return out


def draws(parents):
    rng = random.Random("qrb3/bootstrap")
    return [rng.choices(parents, k=len(parents)) for _ in range(DRAWS)]


def interval(values):
    v = sorted(x for x in values if x is not None)
    return [round(v[int(.025 * len(v))], 4), round(v[min(len(v) - 1, int(.975 * len(v)))], 4)] if v else None


def boot(table, metric, samples):
    out = []
    for d in samples:
        a = sum(table[p][metric][0] for p in d)
        b = sum(table[p][metric][1] for p in d)
        out.append(a / b if b else None)
    return out


def main(folder):
    result = {"runs": {}, "baselines": {}, "paired": {}, "meta": {}}
    rows = {s: load(s) for s in ("dev", "test")}
    parents = sorted({r["parent_id"] for r in rows["test"]})
    samples = draws(parents)
    curves = {}
    for split in rows:
        for name, f in reference.BASELINES.items():
            sc = [grade.score(r["key"], f(r["package"]), serialize.known_ids(r["package"])) for r in rows[split]]
            result["baselines"].setdefault(split, {})[name] = dict(
                grade.summary(sc), by_control=by(rows[split], sc, "control"), by_family=by(rows[split], sc, "family"))
    for split in rows:
        for m in MODELS:
            path = folder / f"{split}.prompts-{m}.jsonl"
            meta, replies = read(path, rows[split])
            result["meta"][f"{split}/{m}"] = meta
            for mode in ("raw", "constrained"):
                for seed in (0, 29, 71):
                    sc = judge(rows[split], replies, mode, seed)
                    rec = grade.summary(sc)
                    rec["output_tokens_max"] = max(replies[mode, seed, r["case_id"]]["tokens"] for r in rows[split])
                    if seed == 0:
                        rec["by_control"], rec["by_family"] = by(rows[split], sc, "control"), by(rows[split], sc, "family")
                    if mode == "raw":
                        fixed = grade.summary(judge(rows[split], replies, mode, seed, repair=True))
                        rec["after_fence_removal"] = {k: fixed[k] for k in ("valid", "strict_exact", "decision_accuracy")}
                    if split == "test" and seed == 0:
                        table = sums(rows[split], sc)
                        curves[m, mode] = {k: boot(table, k, samples) for k in METRICS}
                        rec["ci95"] = {k: interval(v) for k, v in curves[m, mode].items()}
                    result["runs"][f"{split}/{m}/{mode}/{seed}"] = rec
    pairs = [((m, "raw"), (m, "constrained")) for m in MODELS]
    pairs += [((a, mode), (b, mode)) for mode in ("raw", "constrained") for a, b in (("3b", "7b"), ("7b", "14b"), ("3b", "14b"))]
    for a, b in pairs:
        for k in METRICS:
            diff = [y - x for x, y in zip(curves[a][k], curves[b][k]) if x is not None and y is not None]
            result["paired"].setdefault(f"{'/'.join(b)} minus {'/'.join(a)}", {})[k] = dict(
                difference=minus(result, a, b, k), ci95=interval(diff))
    out = Path(__file__).parent.parent / "results-v3.json"
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    print(tables(result))


def minus(result, a, b, k):
    x, y = (result["runs"][f"test/{m}/{mode}/0"][k] for m, mode in (a, b))
    return None if x is None or y is None else round(y - x, 4)


def by(rows, scores, field):
    groups = defaultdict(list)
    for r, s in zip(rows, scores, strict=True):
        groups[r[field]].append(s)
    return {g: {k: v for k, v in grade.summary(s).items() if k in ("n", "strict_exact", "decision_accuracy", "item_recall")}
            for g, s in sorted(groups.items())}


def pct(x):
    return "none" if x is None else f"{100 * x:.1f}%"


def tables(res):
    out = ["| Method | Strict exact | Decision | HOLD cleared as READY | HOLD on READY | REVIEW right | Right decision, wrong evidence | Unsupported findings | Wrong citations | Invalid |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]

    def line(name, s):
        ci = s.get("ci95") or {}
        cell = lambda k: pct(s[k]) + (f" ({100 * ci[k][0]:.0f} to {100 * ci[k][1]:.0f})" if ci.get(k) else "")
        c = s["counts"]
        fails = ", ".join(f"{v} {k}" for k, v in s["failures"].items()) or "0"
        out.append("| " + " | ".join([name, *(cell(k) for k in METRICS), str(c.get("unsupported", 0)), str(c.get("wrong_rows", 0)), fails]) + " |")
    for n, s in res["baselines"]["test"].items():
        line(n, s)
    for m, label in MODELS.items():
        for mode in ("raw", "constrained"):
            line(f"{label}, {mode}", res["runs"][f"test/{m}/{mode}/0"])
    out += ["", "| Control | " + " | ".join(f"{MODELS[m]}, {x}" for m in MODELS for x in ("raw", "constrained")) + " |",
            "| --- |" + " ---: |" * 6]
    for c in res["runs"]["test/3b/raw/0"]["by_control"]:
        cells = [res["runs"][f"test/{m}/{x}/0"]["by_control"][c] for m in MODELS for x in ("raw", "constrained")]
        out.append(f"| {c.replace('_', ' ')} | " + " | ".join(f"{pct(x['decision_accuracy'])} / {pct(x['strict_exact'])}" for x in cells) + " |")
    out += ["", "| Seeds 0, 29, 71 | Strict exact | Decision |", "| --- | --- | --- |"]
    for m in MODELS:
        for x in ("raw", "constrained"):
            v = [res["runs"][f"test/{m}/{x}/{s}"] for s in (0, 29, 71)]
            out.append(f"| {MODELS[m]}, {x} | " + ", ".join(pct(a["strict_exact"]) for a in v) + " | " + ", ".join(pct(a["decision_accuracy"]) for a in v) + " |")
    return "\n".join(out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
