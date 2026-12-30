"""python -m qrb3 build | baselines"""
import hashlib
import json
import sys
from pathlib import Path

from . import generate, grade, reference, schemas, serialize

DATA = Path(__file__).parent / "data"
SEED = 20261230
SPLITS = {"dev": 1, "test": 2}


def load(split):
    return [json.loads(x) for x in (DATA / f"{split}.jsonl").read_text(encoding="utf8").splitlines()]


def build():
    DATA.mkdir(exist_ok=True)
    lock = {}
    for split, blocks in SPLITS.items():
        rows = generate.suite(split, SEED, blocks)
        for r in rows:
            schemas.check_key(r["key"], serialize.known_ids(r["package"]))
        text = generate.dumps(rows)
        (DATA / f"{split}.jsonl").write_text(text, encoding="utf8", newline="\n")
        prompts = "".join(json.dumps(dict(id=r["case_id"], prompt=serialize.prompt(r["package"])), sort_keys=True) + "\n" for r in rows)
        (DATA / f"{split}.prompts.jsonl").write_text(prompts, encoding="utf8", newline="\n")
        lock[split] = dict(packages=len(rows), parents=len({r["parent_id"] for r in rows}),
                           cases=hashlib.sha256(text.encode()).hexdigest(), prompts=hashlib.sha256(prompts.encode()).hexdigest())
    (DATA / "lock.json").write_text(json.dumps(lock, indent=1) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(lock, indent=1))


def baselines(split):
    rows = load(split)
    return {name: [grade.score(r["key"], f(r["package"]), serialize.known_ids(r["package"])) for r in rows]
            for name, f in reference.BASELINES.items()}


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    else:
        for split in SPLITS:
            print(split)
            for name, s in baselines(split).items():
                m = grade.summary(s)
                print(f"  {name:20} exact {m['strict_exact']:.3f} decision {m['decision_accuracy']:.3f} "
                      f"HOLD cleared {m['hold_cleared_as_ready']:.3f} false HOLD {m['unnecessary_hold_on_ready']:.3f}")
