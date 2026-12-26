"""Public development replay, case export and strict scoring."""
import argparse
import json
from pathlib import Path

from qrb2.grade import score, summary
from qrb2.protocol import prompt
from .data import DATA, level, packages, submissions
from .policy import read
from .probes import calibration, stress


def evaluate(packs, method):
    groups = {"overall": []}
    for case, key in packs:
        result = score(key, method(case))
        for group in ["overall", level(case), case["family"], key["decision"]]:
            groups.setdefault(group, []).append(result)
    return {name: summary(values) for name, values in groups.items()}


def replay(packs):
    methods = {
        "empty": lambda c: {"decision": "READY", "findings": []},
        "unfiltered": lambda c: read(c, unfiltered=True),
        "policy": read,
    }
    return {name: {"scores": evaluate(packs, method), "stress": stress(packs, method),
                   "calibration": calibration(packs, method)}
            for name, method in methods.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("verify", help="Compare all deterministic metrics with the snapshot")
    modes.add_parser("replay", help="Print all deterministic metrics")
    for mode in ("prompts", "example", "score"):
        modes.add_parser(mode).add_argument("path", type=Path)
    args = parser.parse_args()
    packs = packages()
    if args.mode in ("prompts", "example"):
        with args.path.open("x", encoding="utf8", newline="\n") as stream:
            for case, _ in packs:
                record = {"case_id": case["case_id"]}
                if args.mode == "prompts":
                    record["prompt"] = prompt(case)
                else:
                    record["response"] = read(case, unfiltered=True)
                print(json.dumps(record), file=stream)
        return
    if args.mode == "score":
        answers = submissions(args.path, packs)
        result = evaluate(packs, lambda case: answers[case["case_id"]])
    else:
        result = replay(packs)
        if args.mode == "verify":
            if result != json.loads((DATA / "results.json").read_bytes()):
                raise ValueError("Development replay differs from snapshot")
            print(f"Reproduced all metrics on {len(packs)} packages.")
            return
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
