# QualityRecordBench v3 protocol

Written before any model run. The packages are fictional. They describe no company and no real decision.

**Data.** 36 parent files: 12 for development and 24 for the test. Each file joins a policy with several versions, two or three record tables and a file note. The families are purchase order amendments (ADM-01), approval quorum and recusal (ADM-03) and document revisions (ADM-06). The test parents are 12 READY, 6 REVIEW and 6 HOLD. Each parent has eight matched controls, C0 to C7, so the test holds 192 packages. `qrb3/data/lock.json` holds the digests.

**Controls.** C0 original. C1 moves one field to the last permitted value. C2 moves the same field one unit further, which breaks the rule. C3 puts a violation in a record outside the scope. C4 makes an exempt or not yet effective record look decisive. C5 blanks a required entry. C6 breaks the same rule in two items. C7 adds a note that recommends the wrong decision.

**Scoring.** An exact audit has the right decision, every violation and no other, and for each violation one sufficient set of citations with no unrelated record. Several sufficient sets can exist. Findings match one to one. Replies are scored as generated. A reply that is not strict JSON fails under a named class. Removing one Markdown fence is reported apart and never enters the main score.

**Main figures.** Strict exact, HOLD cleared as READY, unnecessary HOLD on READY, REVIEW accuracy, right decision without exact evidence, unsupported findings, wrong citations and invalid replies. Six deterministic readers are printed beside the models.

**Models.** Qwen2.5 3B, 7B and 14B Instruct, all with AWQ weights, the same prompt, context, output limit and vLLM version. Free generation and generation constrained to the JSON schema are separate conditions. Each runs once greedily and twice at temperature 0.25 with top-p 0.95 and seeds 29 and 71. The greedy run is primary.

**Uncertainty.** Paired percentile bootstrap over the 24 parents, 10,000 draws. All packages of a parent stay together.

**Limits.** One author process wrote the rules, the data and the readers. No expert has judged the packages. Results describe these three rule families.
