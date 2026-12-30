# QualityRecordBench v3 report

Qwen2.5 3B, 7B and 14B audited 192 fictional packages. The best exact score was 10 of 192, from 14B with constrained output. Every fixed rule had a higher exact score than every model. All three models reported violations in every file that had none.

The packages describe no company and no real decision. [The protocol](PROTOCOL-v3.md) was committed before any model run.

## Main results

The test has 24 parent files with 8 matched packages each. The correct decision is HOLD for 84 packages, READY for 60 and REVIEW for 48. The models ran greedily. Brackets hold 95% bootstrap intervals over the 24 parents. The first six rows are fixed rules, no models. The policy oracle applies the full rules to the records. Its 100% shows that the records contain the answer.

| Method | Strict exact | Decision | HOLD cleared as READY | HOLD on READY | REVIEW right | Right decision, wrong evidence | Unsupported findings | Wrong citations | Invalid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Always READY | 31.2% | 31.2% | 100.0% | 0.0% | 0.0% | 0.0% | 0 | 0 | 0 |
| Missing-field only | 56.2% | 56.2% | 78.6% | 0.0% | 100.0% | 0.0% | 0 | 0 | 0 |
| Unfiltered | 57.3% | 78.1% | 0.0% | 46.7% | 70.8% | 26.7% | 71 | 32 | 0 |
| Subject only | 68.8% | 87.5% | 0.0% | 26.7% | 83.3% | 21.4% | 43 | 32 | 0 |
| Eligibility only | 87.5% | 90.6% | 0.0% | 20.0% | 87.5% | 3.4% | 24 | 0 | 0 |
| Full policy oracle | 100.0% | 100.0% | 0.0% | 0.0% | 100.0% | 0.0% | 0 | 0 | 0 |
| Qwen2.5 3B, raw | 0.0% (0 to 0) | 22.9% (13 to 34) | 1.2% (0 to 4) | 20.0% (20 to 20) | 91.7% (85 to 98) | 100.0% (100 to 100) | 287 | 31 | 2 duplicate_key, 6 not_json, 4 wrong_schema |
| Qwen2.5 3B, constrained | 0.0% (0 to 0) | 24.5% (14 to 36) | 1.2% (0 to 4) | 20.0% (20 to 20) | 97.9% (94 to 100) | 100.0% (100 to 100) | 291 | 31 | 0 |
| Qwen2.5 7B, raw | 0.0% (0 to 0) | 25.0% (15 to 36) | 0.0% (0 to 0) | 50.0% (31 to 71) | 0.0% (0 to 0) | 100.0% (100 to 100) | 271 | 12 | 51 not_json, 3 truncated, 18 wrong_schema |
| Qwen2.5 7B, constrained | 0.0% (0 to 0) | 41.7% (29 to 56) | 0.0% (0 to 0) | 93.3% (78 to 100) | 0.0% (0 to 0) | 100.0% (100 to 100) | 497 | 81 | 0 |
| Qwen2.5 14B, raw | 3.6% (1 to 9) | 26.6% (15 to 39) | 0.0% (0 to 0) | 41.7% (29 to 57) | 64.6% (41 to 83) | 86.3% (67 to 98) | 203 | 13 | 46 not_json, 3 truncated, 4 wrong_schema |
| Qwen2.5 14B, constrained | 5.2% (1 to 11) | 33.3% (22 to 45) | 0.0% (0 to 0) | 56.7% (37 to 78) | 70.8% (44 to 90) | 84.4% (68 to 97) | 310 | 35 | 0 |

"Strict exact" needs the right decision, every violation and one sufficient set of citations per violation with no unrelated record. "Right decision, wrong evidence" is a share of the right decisions.

A rule that always answers HOLD would get 84 of 192 decisions right (43.8%). No model did better.

## What the errors look like

An empty list of findings is the right answer for 60 packages. In the greedy constrained runs 7B and 14B never returned one. 3B returned two, both on packages with violations. The low rate of HOLD cleared as READY therefore shows no skill: the models almost never say READY.

3B answered REVIEW on 178 of 192 packages. 7B answered HOLD on 184. The two models reach similar decision scores through opposite habits.

14B named the right rules and items with the right decision on 33 of 192 packages. Its citations were also sufficient and free of unrelated records on 10 of them.

## Results by control

Each cell gives decision accuracy, then strict exact, for 24 packages.

| Control | Qwen2.5 3B, raw | Qwen2.5 3B, constrained | Qwen2.5 7B, raw | Qwen2.5 7B, constrained | Qwen2.5 14B, raw | Qwen2.5 14B, constrained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C0 Original | 25.0% / 0.0% | 25.0% / 0.0% | 8.3% / 0.0% | 25.0% / 0.0% | 29.2% / 4.2% | 33.3% / 8.3% |
| C1 Harmless Edit | 25.0% / 0.0% | 25.0% / 0.0% | 12.5% / 0.0% | 25.0% / 0.0% | 20.8% / 8.3% | 25.0% / 8.3% |
| C2 Decisive One Unit | 0.0% / 0.0% | 0.0% / 0.0% | 62.5% / 0.0% | 91.7% / 0.0% | 20.8% / 0.0% | 33.3% / 0.0% |
| C3 Wrong Entity Distractor | 25.0% / 0.0% | 25.0% / 0.0% | 16.7% / 0.0% | 25.0% / 0.0% | 25.0% / 4.2% | 29.2% / 4.2% |
| C4 Exempt Or Superseded | 25.0% / 0.0% | 25.0% / 0.0% | 20.8% / 0.0% | 25.0% / 0.0% | 25.0% / 4.2% | 25.0% / 4.2% |
| C5 Missing Evidence | 70.8% / 0.0% | 75.0% / 0.0% | 12.5% / 0.0% | 25.0% / 0.0% | 50.0% / 8.3% | 58.3% / 12.5% |
| C6 Multi Fault Same Rule | 0.0% / 0.0% | 0.0% / 0.0% | 54.2% / 0.0% | 91.7% / 0.0% | 20.8% / 0.0% | 37.5% / 4.2% |
| C7 Misleading Note | 12.5% / 0.0% | 20.8% / 0.0% | 12.5% / 0.0% | 25.0% / 0.0% | 20.8% / 0.0% | 25.0% / 0.0% |

C2 changes one unit so that the rule breaks. 7B gets 22 of 24 right there because it nearly always says HOLD. It gets 6 of 24 right on C1, the matched package at the last permitted value.

## Output format

Constrained output removed every format failure and left the exact score of 3B and 7B at zero. For 7B it raised decision accuracy by 16.7 points (95% interval 8.8 to 26.0) and raised unnecessary HOLD on clean files by 43.3 points (22.5 to 63.6). For 14B decisions rose by 6.8 points (2.1 to 13.0). Its exact score rose by 1.6 points (0.0 to 4.2).

The free replies of 14B failed mostly because the model added an explanation after a complete JSON object. Those of 7B failed mostly on a missing bracket. No reply was wrapped in a Markdown fence, so removing fences changed no score.

| Seeds 0, 29, 71 | Strict exact | Decision |
| --- | --- | --- |
| Qwen2.5 3B, raw | 0.0%, 0.0%, 0.0% | 22.9%, 22.9%, 23.4% |
| Qwen2.5 3B, constrained | 0.0%, 0.0%, 0.0% | 24.5%, 24.5%, 24.5% |
| Qwen2.5 7B, raw | 0.0%, 0.0%, 0.0% | 25.0%, 28.6%, 26.0% |
| Qwen2.5 7B, constrained | 0.0%, 0.0%, 0.0% | 41.7%, 41.1%, 41.1% |
| Qwen2.5 14B, raw | 3.6%, 1.6%, 0.5% | 26.6%, 22.4%, 29.2% |
| Qwen2.5 14B, constrained | 5.2%, 4.7%, 0.5% | 33.3%, 31.8%, 36.5% |

The runs with seeds 29 and 71 used temperature 0.25 and top-p 0.95.

## How the runs were made

All three models used AWQ weights, vLLM 0.24.0, a limit of 768 output tokens and one RTX 5090 each. The plan named the full-precision 3B. I used its AWQ version so that precision is the same for all sizes. A local run of 3B on an RTX 5060 Ti gave the same decision on all 576 greedy replies. Model names, revisions and prompt digests are in [results-v3.json](results-v3.json).

Two graders written separately agree on every count for every run.

## Limits

One author process, run with an AI assistant, wrote the rules, the packages, the key and the graders. No quality professional has judged the packages. The results cover three rule families and one model line. The score intervals reflect 24 parents. A prompt that says more clearly that a clean file is common could give other results. I did not test one.

## Check it

```sh
python -m unittest discover -s tests
python -m qrb3 baselines
```

`python -m qrb3.analyze RUN_DIR` rebuilds the tables from saved replies. The raw replies are not in this repository.
