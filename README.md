<h1>

**Live interactive report:** https://hiddenlif.github.io/QualityRecordBench-v3/

<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="docs/repository/cover-phone-dark.svg">
  <source media="(max-width: 560px)" srcset="docs/repository/cover-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/repository/cover-dark.svg">
  <img src="docs/repository/cover.svg" width="100%" alt="Quality Record Bench. A citation connects a review to its source record in this schematic.">
</picture>
</h1>

## Version 3: open-weight failure vs. frontier ceiling on 192 packages

Qwen2.5 3B, 7B and 14B audited 192 fictional packages. Their best exact score was **10 of 192**, and on the 60 packages with no violation each Qwen model reported at least one. A follow-up check on the exact same frozen prompts and 768-token output limit found a sharp frontier cliff: **Claude Sonnet 5.6** scored **192 of 192**, **GPT-5.5** scored **189 of 192**, and **Claude Haiku 5.5** scored **94 of 192** (`94 of 94` exact on replies that finished before internal thinking tokens hit the 768-token cap). An audit counts as exact when the decision, every violation and the cited records are all right.

| | Exact audits | Right decisions | Clean packages flagged | HOLD packages cleared as READY |
| --- | ---: | ---: | ---: | ---: |
| Always READY | 60 of 192 | 60 of 192 | 0 of 60 | 84 of 84 |
| Qwen2.5 3B | 0 of 192 | 47 of 192 | 60 of 60 | 1 of 84 |
| Qwen2.5 7B | 0 of 192 | 80 of 192 | 60 of 60 | 0 of 84 |
| Qwen2.5 14B | 10 of 192 | 64 of 192 | 60 of 60 | 0 of 84 |
| Claude Haiku 5.5 | 94 of 192 | 94 of 192 | 0 of 60 | 0 of 84 |
| GPT-5.5 (2026-04-23) | 189 of 192 | 190 of 192 | 0 of 60 | 0 of 84 |
| Claude Sonnet 5.6 | 192 of 192 | 192 of 192 | 0 of 60 | 0 of 84 |

Model rows use constrained JSON output under the same 768-token limit (greedy decoding for Qwen; provider default where temperature is deprecated on frontier reasoning models). Always READY is a fixed answer that reads nothing. Always answering HOLD would get 84 decisions right and no exact audit.

[Report](REPORT-v3.md) · [Protocol](PROTOCOL-v3.md) · [Results](results-v3.json)

```sh
python -m unittest discover -s tests
python -m qrb3 baselines
```

## Would the cited records survive an audit?

An unfiltered reader got **384 of 1,024** development decisions right. Just **305** included the exact supporting findings. Reversing the rows changed 491 answers. Its total exact score rose by only seven.

**[Read the paper](PAPER.pdf)** · [Text version](PAPER.md) · [Reader files](workstation/index.html) · [Changes](CHANGELOG.md)

**Try it offline.** Extract the full ZIP and open `workstation/index.html` in a browser. Try an audit package and inspect each missed citation. Open [the model study](scoreboard/index.html) to compare the same 32 packages across six checkpoints.

**Verify the result.** From the extracted folder, run `python -m qrb2.dev verify`.

[36-policy comparison](relations/results.json) · [Model results](MODEL_RESULTS.md) · [Held-out summary](REPORT-v2.md)

## Earlier 12-case exercise and pilot

<p align="center"><a href="#quick-start"><b>Start</b></a> · <a href="#what-is-scored"><b>Scoring</b></a> · <a href="REPORT.md"><b>Pilot</b></a> · <a href="pilot-results.json"><b>Results</b></a></p>

**Can an AI reviewer back up each decision with the right evidence?** Quality Record Bench asks a model to review fictional quality records. For every defect it reports, the model must cite the record that supports it.

## What decision accuracy misses

<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="docs/repository/practice-phone-dark.svg">
  <source media="(max-width: 560px)" srcset="docs/repository/practice-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/repository/practice-dark.svg">
  <img src="docs/repository/practice.svg" width="100%" alt="Always choosing HOLD with no findings gets 9 of 12 decisions right and 0 of 12 cases exactly right.">
</picture>

Always choosing HOLD without citing any evidence gets **9 of 12 decisions right**. It earns **zero exact matches**. The [control tests](REPORT.md#controls) show how a single citation to the wrong row costs one exact match even when all 12 decisions are correct.

### Pilot on a separate set of cases

Three models each reviewed the same 12 pilot cases once. All three got **12/12 decisions and 12/12 exact matches**. This pilot cannot support a ranking.

> **Access caveat.** The GPT-6.1 Sol client could read the grading key and earlier answers. Its event stream shows no commands. Without a session log, file access remains unresolved. The other two runs had tools disabled.

[Pilot protocol](REPORT.md#pilot-protocol) · [Recorded results](pilot-results.json)

## Quick start

Requires Python 3.10+ and Docker. Use a new destination for each run.

```sh
python3 -m unittest discover -s tests -v
python3 -m qrb.generate --seed 34 --solver runs/demo/solver --key runs/demo/author/key.json
docker build --target solver -t quality-record-bench:solver .
docker build --target verifier -t quality-record-bench:verifier .
./run-container.sh show runs/demo
```

The generator writes the case records to `runs/demo/solver/cases.json` and the rules and response format to `runs/demo/solver/instructions.txt`. Give only those two files to the system under test. Save its JSON output to `runs/demo/submission.json`, then run:

```sh
./run-container.sh grade runs/demo
```

Seed 34 is the public practice seed. For an evaluation, generate a new case set from an undisclosed seed. The generator refuses a key path inside the solver directory. The case-set digest in the grader output identifies the run. Run the system under test in an isolated environment with no access to this repository, the grading key, the grader container or past results. A read-only sandbox still allows file reads, so it cannot keep the key private on its own.

## What is scored

| Check | What counts |
| --- | --- |
| Decision | The model correctly chooses READY or HOLD. |
| Exact match | The decision is correct. Every defect code and its cited evidence ID match the key, with no extra findings. Order does not matter. |

A missing case scores zero. The grader parses JSON without executing it. One malformed review invalidates the submission. The grader rejects duplicate case IDs, duplicate findings, duplicate JSON keys and submissions over 256 KB.

### How the 12 cases are built

Each seed produces four cases per workflow. A filled circle marks a defect in the case design.

| Workflow | Clean | First defect | Second defect | Both |
| --- | :---: | :---: | :---: | :---: |
| Batch record | ○ ○ | ● ○ | ○ ● | ● ● |
| QC summary | ○ ○ | ● ○ | ○ ● | ● ● |
| Deviation closure | ○ ○ | ● ○ | ○ ● | ● ● |

The [case design](REPORT.md#design) explains which rows count as evidence in each workflow.

The benchmark uses fictional records and original rules inspired by quality assurance practice. It involves no biological procedures or real release decisions.

[Read the full report](REPORT.md) · [Inspect the tests](tests/test_qrb.py)
