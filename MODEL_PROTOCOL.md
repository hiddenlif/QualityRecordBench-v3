# Local model substudy

The 1,024 held-out cases support the deterministic evaluation. This separate model substudy uses one package from each family and difficulty cell. In each cell select the lowest hexadecimal SHA-256 of UTF-8 text `pilot247:` plus the case ID. Freeze all 32 IDs before any inference. Shared rules limit generalization.

Use the v2 prompt once per fresh context. No tools, grading data, examples or previous outputs enter the prompt. The solver receives only case prompts. Use three prespecified draws per model. The primary run is greedy. Two sensitivity runs sample at temperature 0.25 with top-p 0.95 and seeds 29 and 71. Batched sampling means the order and batch size matter. Batch size 8. Left-pad only. Cap new tokens at 128. Keep invalid, truncated and extra-text answers as failures. Do not repair answers. Use the v2 scoring protocol. Report exact and decision counts, validity and pair-level counts. Treat repeats as paired, never as additional cases. No leaderboard inference. The conditional bootstrap resamples the eight entire families with replacement and keeps all four difficulty cells. Percentiles describe design sensitivity with only eight clusters.

Models in fixed order: SmolLM2 1.7B, Qwen2.5 1.5B, Qwen2.5 3B, Phi-3.5 Mini, Mistral 7B v0.3, Qwen2.5 7B (all instruct). Local bfloat16 except 7B checkpoints in NF4. No fine tuning. Only aggregate scores and opaque IDs leave the private evaluation directory for the release candidate. See model manifest for pins.

IDs in order

C424863 C948109 C945529 C768881 C655216 C190230 C777319 C864546 C362806 C954797 C863783 C629094 C688224 C502685 C610549 C349262 C942292 C687984 C181872 C314166 C944176 C728456 C043061 C804032 C377701 C440745 C233515 C791820 C159078 C969371 C928032 C740128
