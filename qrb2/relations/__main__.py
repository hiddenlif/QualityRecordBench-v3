"""Run the separate administrative relations challenge."""
import argparse
import json
from pathlib import Path

from qrb2.grade import score, summary
from qrb2.dev.data import reject, unique
from .experiment import replay, response
from .generate import generate

EXPECTED = Path(__file__).resolve().parents[2] / "relations/results.json"


def submissions(path, packs):
    answers = {}
    with path.open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line, object_pairs_hook=unique, parse_constant=reject)
            if (type(row) is not dict or set(row) != {"case_id", "response"}
                    or type(row["case_id"]) is not str or row["case_id"] in answers):
                raise ValueError("Expected one case_id and response per unique package")
            answers[row["case_id"]] = row["response"]
    if set(answers) != {c["case_id"] for c, _ in packs}:
        raise ValueError("Supply each relations ID exactly once")
    return answers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("verify")
    modes.add_parser("replay")
    for name in ["export", "score", "example"]:
        modes.add_parser(name).add_argument("path", type=Path)
    args = parser.parse_args()
    if args.command == "verify":
        if replay() != json.loads(EXPECTED.read_bytes()):
            raise ValueError("Relations replay differs from the recorded metrics")
        print("Verified all cases, row reversals, isolated subjects and method scores")
    elif args.command == "replay":
        print(json.dumps(replay(), indent=2, sort_keys=True))
    elif args.command == "score":
        packs = [(c, response(c, k)) for c, _, k in generate()]
        answers = submissions(args.path, packs)
        results = []
        for case, key in packs:
            reply = answers[case["case_id"]]
            if isinstance(reply, dict) and reply.get("decision") == "REVIEW":
                reply = None
            results.append(score(key, reply))
        print(json.dumps(summary(results), indent=2))
    else:
        with args.path.open("x", encoding="utf8", newline="\n") as stream:
            for case, _, _ in generate():
                record = case if args.command == "export" else dict(case_id=case["case_id"], response=response(case, None))
                print(json.dumps(record), file=stream)


if __name__ == "__main__":
    main()
