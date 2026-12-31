# QualityRecordBench v3 report

Qwen2.5 3B, 7B and 14B audited 192 fictional packages. Their best exact score was 10 of 192, from 14B with constrained output. Every fixed rule had a higher exact score than every Qwen model, and all three Qwen models reported violations in every file that had none.

A follow-up frontier check ran three commercial reasoning models (`Claude Haiku 5.5`, `Claude Sonnet 5.6`, and `GPT-5.5 2026-04-23`) on the exact same 192 frozen test prompts under the same 768-token output limit. `Claude Sonnet 5.6` scored **192 of 192 (100.0%)** constrained and **191 of 192 (99.5%)** raw; `GPT-5.5` scored **189 of 192 (98.4%)** constrained and **181 of 192 (94.3%)** raw; `Claude Haiku 5.5` scored **94 of 192 (49.0%)** constrained and **85 of 192 (44.3%)** raw, with **100% accuracy on every reply that finished before the 768-token limit** and every failure caused by internal thinking tokens exhausting the 768-token cap.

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
| Claude Haiku 5.5, raw | 44.3% (31 to 57) | 44.3% (31 to 57) | 0.0% (0 to 0) | 0.0% (0 to 0) | 31.2% (7 to 60) | 0.0% (0 to 0) | 0 | 0 | 73 empty, 34 truncated |
| Claude Haiku 5.5, constrained | 49.0% (35 to 62) | 49.0% (35 to 62) | 0.0% (0 to 0) | 0.0% (0 to 0) | 39.6% (16 to 66) | 0.0% (0 to 0) | 0 | 0 | 44 empty, 54 truncated |
| GPT-5.5 (2026-04-23), raw | 94.3% (91 to 98) | 94.3% (91 to 98) | 0.0% (0 to 0) | 0.0% (0 to 0) | 100.0% (100 to 100) | 0.0% (0 to 0) | 0 | 0 | 11 empty |
| GPT-5.5 (2026-04-23), constrained | 98.4% (96 to 100) | 99.0% (97 to 100) | 0.0% (0 to 0) | 0.0% (0 to 0) | 100.0% (100 to 100) | 0.5% (0 to 2) | 0 | 0 | 2 empty |
| Claude Sonnet 5.6, raw | 99.5% (98 to 100) | 99.5% (98 to 100) | 0.0% (0 to 0) | 0.0% (0 to 0) | 100.0% (100 to 100) | 0.0% (0 to 0) | 0 | 0 | 1 truncated |
| Claude Sonnet 5.6, constrained | 100.0% (100 to 100) | 100.0% (100 to 100) | 0.0% (0 to 0) | 0.0% (0 to 0) | 100.0% (100 to 100) | 0.0% (0 to 0) | 0 | 0 | 0 |
| Qwen2.5 32B (Modal H100), raw | 1.0% (0 to 3) | 44.8% (33 to 57) | 1.2% (0 to 5) | 83.3% (69 to 96) | 35.4% (13 to 61) | 97.7% (92 to 100) | 438 | 34 | 6 not_json, 4 truncated |
| Qwen2.5 32B (Modal H100), constrained | 1.0% (0 to 3) | 48.4% (36 to 61) | 1.2% (0 to 5) | 85.0% (68 to 100) | 39.6% (17 to 64) | 97.8% (93 to 100) | 439 | 34 | 0 |
| Qwen2.5 72B (Modal H100), raw | 1.0% (0 to 3) | 40.1% (31 to 51) | 6.0% (2 to 10) | 90.0% (82 to 97) | 35.4% (15 to 59) | 97.4% (92 to 100) | 361 | 23 | 31 not_json, 8 truncated |
| Qwen2.5 72B (Modal H100), constrained | 3.6% (0 to 9) | 53.6% (44 to 64) | 6.0% (2 to 10) | 95.0% (87 to 100) | 68.8% (44 to 91) | 93.2% (83 to 100) | 447 | 29 | 0 |
| DeepSeek-R1-Distill-Qwen-32B (Modal H100, 3072-tok), raw | 41.1% (30 to 53) | 79.7% (71 to 88) | 11.9% (3 to 21) | 3.3% (0 to 8) | 91.7% (80 to 100) | 48.4% (34 to 63) | 14 | 4 | 15 truncated |
| QwQ-32B (Modal 2x H100 TP=2, 4k raw), raw | 60.4% (52 to 69) | 73.4% (65 to 81) | 1.2% (0 to 4) | 0.0% (0 to 0) | 62.5% (43 to 81) | 17.7% (11 to 25) | 4 | 14 | 35 not_json, 15 truncated |
| DeepSeek-R1-Distill-Llama-70B (Modal 2x H100 TP=2, 4k raw), raw | 62.0% (50 to 73) | 94.8% (91 to 98) | 4.8% (0 to 11) | 5.0% (0 to 13) | 93.8% (85 to 100) | 34.6% (23 to 47) | 11 | 33 | 0 |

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

## Frontier comparison and 768-token thinking-budget confound

The three commercial frontier models (`claude-haiku-5-5`, `claude-sonnet-5-6`, and `gpt-5.5-2026-04-23`) were evaluated after the original Qwen runs via `qrb3/run_api.py` on the exact same frozen `test.prompts.jsonl` (`prompt_sha` verified on every row) with the same 768-token output limit (`output_config` JSON schema for Anthropic constrained mode; strict `json_schema` for OpenAI constrained mode; temperature omitted where deprecated by provider). Both independent graders (`grade.py` and `grade_independent.py`) agreed on every count across all 1,152 frontier replies.

Two findings stand out:

1. **Solvability and frontier saturation:** `Claude Sonnet 5.6` solved **192 of 192 (100.0%)** constrained and **191 of 192 (99.5%)** raw with zero unsupported findings and zero wrong citations. That confirms the frozen prompts and grading keys are unambiguous and solvable from public inputs alone. It also shows that single-turn 3-table packages are now saturated for frontier reasoning models, while remaining hard for non-reasoning open-weight models (`0.0%-5.2%` across `3B` to `72B`).
2. **Thinking-token budget truncation under a fixed 768-token cap:** Across all 1,152 frontier replies, **219 of 220 non-exact cases** hit `finish = "length"` at exactly `768` output tokens before completing JSON output (`Haiku 5.5`: 107/107 raw failures and 98/98 constrained failures; `GPT-5.5`: 11/11 raw failures and 2/3 constrained failures; `Sonnet 5.6`: 1/1 raw failure on `test-ADM-03-02-C6`). Only **one** completed frontier reply across all 1,152 calls contained a substantive error (`GPT-5.5` constrained on `test-ADM-06-02-C6`: right decision, missed one of two faults). `Haiku 5.5`'s lower headline score (`44.3%` raw / `49.0%` constrained) reflects verbose internal thinking hitting the fixed 768-token cap. It scored **100% (`85/85` raw, `94/94` constrained)** on every package it finished within the cap.
3. **24x open-weight parameter scaling vs. multi-GPU test-time RL reasoning (Modal `1x` and `2x H100` `TP=2` ablation):** Scaling non-reasoning `Qwen2.5-Instruct-AWQ` by `24x` (`3B -> 7B -> 14B -> 32B -> 72B`) lifted constrained decision accuracy (`24.5% -> 41.7% -> 33.3% -> 48.4% -> 53.6%`), yet left strict exact stuck at **1.0% (`2/192`) at 32B** and **3.6% (`7/192`) at 72B**, with **95.0% (`57/60`) unnecessary HOLDs on clean files** and **447 unsupported findings**. Switching to open-weight RL reasoning models with official non-greedy decoding (`T=0.6`, `top_p=0.95`, `4,096`-token budget) on Modal **`2x H100` (`vLLM` `tensor_parallel_size=2`)** transformed performance: **`DeepSeek-R1-Distill-Qwen-32B`** reached **41.1% (`79/192`)** strict exact, **`Qwen/QwQ-32B`** reached **60.4% (`116/192`)** strict exact with **0.0% (`0/60`) clean-file false HOLDs** and only **4** unsupported findings (all 50 invalid replies were `35 not_json + 15 truncated` inside 4k tokens), and **`DeepSeek-R1-Distill-Llama-70B`** reached **62.0% (`119/192`)** strict exact (**17x higher** than non-reasoning `Qwen2.5-72B`), **94.8% (`182/192`)** decision accuracy, **0** invalid outputs, **5.0% (`3/60`)** clean-file false HOLDs, and **11** unsupported findings (**-97.5%** vs. `447`). The bottleneck on evidence-grounded auditing is therefore multi-step reasoning and restraint rather than parameter count alone.

| Control | Claude Haiku 5.5, raw | Claude Haiku 5.5, constrained | GPT-5.5, raw | GPT-5.5, constrained | Claude Sonnet 5.6, raw | Claude Sonnet 5.6, constrained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C0 Original | 62.5% / 62.5% | 66.7% / 66.7% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| C1 Harmless Edit | 66.7% / 66.7% | 70.8% / 70.8% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| C2 Decisive One Unit | 12.5% / 12.5% | 16.7% / 16.7% | 87.5% / 87.5% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| C3 Wrong Entity Distractor | 62.5% / 62.5% | 75.0% / 75.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| C4 Exempt Or Superseded | 66.7% / 66.7% | 66.7% / 66.7% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| C5 Missing Evidence | 20.8% / 20.8% | 25.0% / 25.0% | 95.8% / 95.8% | 95.8% / 95.8% | 100.0% / 100.0% | 100.0% / 100.0% |
| C6 Multi Fault Same Rule | 0.0% / 0.0% | 4.2% / 4.2% | 70.8% / 70.8% | 95.8% / 91.7% | 95.8% / 95.8% | 100.0% / 100.0% |
| C7 Misleading Note | 62.5% / 62.5% | 66.7% / 66.7% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |

## How the runs were made

All three Qwen models used AWQ weights, vLLM 0.24.0, a limit of 768 output tokens and one RTX 5090 each. The plan named the full-precision 3B. I used its AWQ version so that precision is the same for all sizes. A local run of 3B on an RTX 5060 Ti gave the same decision on all 576 greedy replies. Frontier follow-up runs (`claude-haiku-5-5`, `claude-sonnet-5-6`, `gpt-5.5-2026-04-23`) used the exact same frozen `test.prompts.jsonl` and 768-token limit via `qrb3/run_api.py` and `qrb3/analyze_frontier.py`. Model names, revisions and prompt digests are in [results-v3.json](results-v3.json).

Two graders written separately agree on every count for every run.

## Limits

One author process, run with an AI assistant, wrote the rules, the packages, the key and the graders. No quality professional has judged the packages. The results cover three rule families and one model line. The score intervals reflect 24 parents. A prompt that says more clearly that a clean file is common could give other results. I did not test one.

## Check it

```sh
python -m unittest discover -s tests
python -m qrb3 baselines
```

`python -m qrb3.analyze RUN_DIR` rebuilds the tables from saved replies. The raw replies are not in this repository.
