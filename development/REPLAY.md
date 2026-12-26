# Development challenge for public replay

Use Python 3.12 from the repository root. The standard library is sufficient.
The [1,024 packages](cases.jsonl) are the development partition prepared for replay after
the [original protocol](../PROTOCOL-v2.md) was frozen. The separate heldout
partition stays private. The data file contains inputs only. Its LF-normalized
SHA-256 matches the original development commitment. Use the fixed file for
byte-level reproducibility. Two included implementations recompute answers
from the records on every run. The replay needs no author files or network.

## Replay the paper

```sh
python -m unittest discover -s tests
python -m qrb2.dev verify
python -m qrb2.dev replay
```

The last command prints grouped scores, paired perturbations and calibration for
all three methods. Verification compares the full result with
[results.json](results.json). A data digest mismatch, incomplete factorial design,
checker disagreement or changed metric stops verification. The paper's paired
probes were added after the original protocol. They apply to development only.

## Score a submission

```sh
python -m qrb2.dev prompts prompts.jsonl
python -m qrb2.dev example sample.jsonl
python -m qrb2.dev score sample.jsonl
```

The first two commands create new files. Use the prompt string alone for each
independent solver call. Keep case_id in the harness. The example command runs
the unfiltered baseline. Replace its responses with your solver's output to
score another method. Score expects UTF-8 JSON Lines, in any order, with one
record per development ID. Return null for a parse error or timeout. Reject
duplicate keys and nonstandard constants before writing the file. For example,

```json
{"case_id":"C325073","response":{"decision":"REVIEW","findings":[{"code":"INVOICE_TAX_ZONE","evidence_id":"E1"}]}}
```

A malformed envelope, missing ID or duplicate ID stops grading. Invalid responses
stay in the denominator. The decision must be READY with no findings, HOLD with
violations or REVIEW for missing-only records. List missing evidence even on HOLD.
Cite only the requested row per rule. Each finding uses one code and one evidence_id.
The primary score requires the right decision and the exact unordered citation set.
See [the paper](../PAPER.md) for denominator conventions and stress results.

## Source map

* [Policy reader](../qrb2/dev/policy.py) interprets the four sentence forms in each prompt.
* [Checker](../qrb2/dev/checker.py) uses family columns and signed differences.
* [Scorer](../qrb2/grade.py) checks decisions and cites pairs.
* [Probes](../qrb2/dev/probes.py) create six variants per input in memory.
* [Data checks](../qrb2/dev/data.py) verify coverage and strict submission structure.

The answer logic is open. Run unfamiliar solvers separately with only their
prompt stream for a comparable prompt-only result. Identify any use of public
answers or implementations in reported development scores.
