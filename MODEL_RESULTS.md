# Six checkpoints on 32 audit packages

A correct disposition can hide a wrong citation. Phi-3.5 Mini chose the right disposition 13 times. Just one answer included every required finding with its supporting row and no other finding.

## Primary run

The [protocol](MODEL_PROTOCOL.md) fixed one case in each of 32 family and difficulty combinations before inference. Every count below uses all 32 cases. A valid reply satisfies the schema. A decision also gets the disposition right. Exact credit requires the full set of code and evidence pairs. Each model faced the same 33 required pairs across the 32 cases.

| Checkpoint | Valid | Decision | Exact | Hit pairs | Extra | Missed | Capped |
|---|---:|---:|---:|---:|---:|---:|---:|
| SmolLM2 1.7B | 14 | 4 | 0 | 1 | 30 | 32 | 1 |
| Qwen2.5 1.5B | 0 | 0 | 0 | 0 | 0 | 33 | 0 |
| Qwen2.5 3B | 12 | 4 | 0 | 6 | 21 | 27 | 0 |
| Phi-3.5 Mini | 27 | 13 | 1 | 17 | 51 | 16 | 0 |
| Mistral 7B v0.3 | 5 | 4 | 0 | 3 | 9 | 30 | 27 |
| Qwen2.5 7B | 26 | 12 | 1 | 13 | 21 | 20 | 0 |

The primary decoder used greedy generation. Each fresh context contained a single prompt. A truncated reply gets no credit. We audited the first stop token against each checkpoint’s generation settings. The initial length check counted padded answers as capped. We corrected that check before reporting. An invalid answer contributes no proposed pairs, so zero extra pairs can mean total failure to parse.

## How much does formatting matter?

Qwen2.5 1.5B enclosed all 32 primary answers in Markdown fences. A separate check removed exactly one enclosing fence, with an optional lowercase JSON tag. It recovered 31 valid answers. Nine decisions and two entire answers were correct. For Qwen2.5 7B this diagnostic raised the valid count to 30 and decisions to 14. Phi gained one valid reply. Neither gained an exact answer. All other counts stayed fixed. The primary scores above retain every failure.

Mistral reached the 128-token limit without a stop token in 27 cases. The budget alone prevents a clean interpretation of its evidence errors. A follow-up could vary the budget on fresh packages. Reusing these 32 after tuning would make that comparison exploratory.

## Sensitivity and replay

Two additional draws per checkpoint used seeds 29 and 71. No package changed its exact-credit indicator across the three draws. This says little about stability of individual fields given the floor on exact credit. Reweighting the eight families 5,000 times with seed 1781 gave central 95% ranges of 0–9.375% for both one-hit models and 0–0% for all others. Resampling observed zeros cannot reveal unobserved successes. The shared templates and different precisions rule out a general ranking.

Run `python model_check.py --check` and `python fence_check.py` to check the published arithmetic. [Grouped counts](model_evidence.json) include the checkpoint revisions, runner digest and environment. The [summary](model_summary.json) includes precision, recall and code-only recall. The [fence totals](fence_flags.json) record gains separately. Margins by family and difficulty describe the same cases. Never add them together.

Only the private replay can regrade generations, check each stop token or match all three answers by ID. It checks prompt digests, pins and the ordered grid before reducing results to group totals. The downloadable [development experiment](PAPER.md) lets anyone rerun the underlying scoring task on a separate partition.
