# When a correct audit decision cites the wrong record

## Abstract

We evaluated how entity and eligibility filters affect administrative record
audits on 1,024 synthetic development packages. An unfiltered reader made 384 correct
decisions. Only 305 included the exact supporting findings. Reversing row order
changed 491 responses while raising the exact count by seven. A policy interpreter
agreed with an independently coded checker on all packages and all 6,144 paired
variants. A separate 36-policy experiment on 1,152 administrative packages
tested cross-record reasoning. Pooling unrelated details produced 50 false
alarms in an eight-policy subset of 256 cases. These fictional suites quantify
the cost of a specific implementation shortcut and expose errors that decision
accuracy alone misses.

## Question and design

An audit system may find a plausible problem on an exempt line or cite another
customer's document. Can it preserve the correct decision **and** the cited rows
when unrelated records change? Can it respond to an actual one-unit discrepancy?

We prepared the [development partition](development/cases.jsonl) for replay after freezing
the [original protocol](PROTOCOL-v2.md). The eight worked examples and 1,024
private heldout packages are separate. This private draft uses the original
development digest. The paired probes and calibration analysis are exploratory
extensions devised on development. We report the original heldout aggregates
separately.

Each of eight document families contributes 128 packages. Orders, invoices,
approvals, receipts, inventory, revisions, training and support instantiate
**four rule mechanisms** across 32 named field checks.

| Mechanism | Example violation or uncertainty | Required citation |
| --- | --- | --- |
| Filtered total | Billable charges exceed a ceiling | Invoice |
| Cross-field comparison | A ticket closes before it opens | Ticket |
| Conditional status | A mandatory credit is pending | Credit row |
| Missing field | A course lacks its roster | Course |

The 32 checks vary fields and operators. They share four reasoning patterns.
Every family has 32 packages in each of four strata. Short includes only relevant
rows. Filtered adds excluded records. Mixed adds another entity. Dense adds a
second qualifying control and a note. Each block covers all 16 subsets of checks
once, plus ten clean and six missing-only packages. This gives 352 READY, 224
REVIEW and 448 HOLD decisions. Any violation takes priority over missing data.
The 1,216 required code-row pairs include missing fields even under HOLD.

## Methods

The development checker groups records by subject and kind, then uses family-specific
columns and signed differences. A separate policy interpreter matches the four
sentence forms supplied in each case. It applies each rule to the target subject.
The unfiltered ablation uses the first matching summary and all detail and control
rows, ignoring both entity and eligibility. The constant baseline always returns
READY with no findings. All methods are deterministic. The checker and interpreter
share the policy specification. Agreement tests consistency within that design.

An exact answer requires the correct decision and every required code-row pair
with no extras. A wrong citation incurs both a miss and an unsupported pair.
Duplicate codes invalidate the response. Invalid responses earn zero decision
and exact credit. They miss all required findings and add zero predictions to
the precision denominator. Validity is therefore reported alongside precision.
All counts below come from the [development replay](development/results.json)
unless otherwise labeled.

## Results

| Reader | Valid / 1,024 | Decision / 1,024 | Exact / 1,024 | Supported / predicted | Supported / required |
| --- | ---: | ---: | ---: | ---: | ---: |
| Always READY | 1,024 | 352 | 352 | 0 / 0 | 0 / 1,216 |
| Unfiltered | 606 | 384 | 305 | 525 / 981 | 525 / 1,216 |
| Policy interpreter | 1,024 | 1,024 | 1,024 | 1,216 / 1,216 | 1,216 / 1,216 |

The unfiltered reader made 32 more correct decisions than always READY but
returned 47 fewer complete audits. It missed 691 pairs and added 456 unsupported
pairs among valid outputs. The 418 invalid outputs contained repeated codes.
Exact counts by stratum were 256/256 short, 45/256 filtered, 2/256 mixed and
2/256 dense. The strata change several properties together. Paired probes
below isolate individual changes.

### Robustness and issue-focused probes

For each source package we reverse row order, prepend a copy of its summary
under another entity or add an explicitly excluded detail worth 10,000 units.
Each transformation preserves the reference. A second experiment resets the
threshold to the eligible total. From that tie we independently add an exempt
pending control or move the threshold one unit into violation. All new rows
have distinct IDs. We compare the decision and unordered findings even for
invalid outputs. Exact scoring still rejects repeated codes.

| Perturbation | Paired control | Unfiltered changed / 1,024 | Unfiltered exact / 1,024 | Policy exact / 1,024 |
| --- | --- | ---: | ---: | ---: |
| Reverse rows | Original | 491 | 312 | 1,024 |
| Other entity's summary first | Original | 825 | 121 | 1,024 |
| Excluded detail | Original | 145 | 160 | 1,024 |
| Threshold equality | Original | 65 | 297 | 1,024 |
| Exempt pending control | Equality | 1,024 | 0 | 1,024 |
| One-unit breach | Equality | 256 | 325 | 1,024 |

The policy interpreter changed zero answers on each irrelevant transformation,
256 when resetting the threshold and 1,024 on the one-unit breach. The exempt
pending control illustrates an audit queue problem. Every unfiltered answer
changed although the control required no action. Of those responses, 303 were
structurally valid. All 303 still cited unsupported evidence. An always READY
answer is stable under every transformation yet misses all 1,024 one-unit breaches.
The probes therefore test both invariance and sensitivity.

### Calibration and uncertainty

We estimated the probability of an exact response from difficulty alone.
For each omitted family, the predictor used the empirical success rate among
the 224 packages in the same stratum from the other seven families. The mean
squared probability error (Brier score) over 1,024 out-of-family predictions was
0.04147 for the unfiltered method, 0.22559 for always READY and zero for the
policy interpreter. This diagnostic estimates group success using known strata.
It cannot measure a solver's self-reported confidence.

The fixed data have no sampling uncertainty for these deterministic runs. As
a sensitivity check, excluding one family at a time moved unfiltered exact
accuracy from 260/896 to 272/896 (29.02% to 30.36%). These are deletion bounds.
Only eight families share the same four mechanisms. The 6,144 variants are
paired observations on the original 1,024 packages. Treating all variants as
independent would overstate the amount of evidence.

### Separate heldout consistency check

On the [frozen private evaluation](results-v2.json), the unfiltered reader
returned 302/1,024 exact answers and 390/1,024 correct decisions. Always READY
matched 352/1,024 exactly. The family-specific reader agreed with all 1,024
injection keys. The heldout reader encodes columns directly. Its aggregate
results are included for comparison. The heldout replay requires the separate
author workspace.

## Independent experiment on administrative relations

The four mechanisms above leave important forms of record linkage unexplored.
In a separate [relations experiment](relations/GUIDE.md) we tested 36 specified
policies. Each requires a different operation or combination of operations.
For example, approval by two distinct voters requires deduplication. Staffing
three shifts requires a feasible assignment across candidate lists. Each shift
may have a candidate while two shifts depend on the same sole candidate.
Other tests cover interruption of service, route budgets, per-step truncation
and allocation of rounding remainders. The catalog counts each combined policy
once. Some policies reuse simpler operations such as addition.

Each policy has eight parameter settings with four interventions per setting.
The ordinary pass and near miss both require READY. Two injected violations
require HOLD with the policy code and one designated target citation.
The 1,152 packages therefore require 576 findings. Each includes a second
entity whose records use the same row kinds. The generator records the
intervention and target before grading. A separately implemented reader
uses the visible policy ID and scoped records. All 1,152 answers agreed with
the planned decisions and citations. Reversing every row list or removing
the other entity preserved all 1,152 answers in each probe.

| Method | Exact / cases | Required found | Unsupported | Missed |
| --- | ---: | ---: | ---: | ---: |
| Always READY | 576 / 1,152 | 0 / 576 | 0 | 576 |
| Six single-row policies, otherwise READY | 672 / 1,152 | 96 / 576 | 0 | 480 |
| Scoped policy reader | 1,152 / 1,152 | 576 / 576 | 0 | 0 |
| Scoped reader on eight selected policies | 256 / 256 | 128 / 128 | 0 | 0 |
| Pooled details on the same eight | 190 / 256 | 112 / 128 | 50 | 16 |

The last comparison keeps the correct target summary but pools detail rows
across entities. We used eight policies that permit pooled detail rows without
duplicating singleton records. Scope errors produced 50 false holds among 128
passing packages and 16 false clearances among 128 defective packages.
For example, an unrelated person's affirmative vote can create a false quorum.
The citation contract names one corrective row per policy, so the deterministic
methods always cite the right target when they flag a real defect.

### Distractor range diagnostic

An audit found a shortcut in this eight-policy subset. The subject generator
uses settings 20 through 27, while distractors use 30 through 89. An integer
between 20 and 29 in a business field identifies the subject on **256/256**
packages even if the subject field is hidden. This confound limits the original
scope comparison. The reader itself filters on the explicit entity field.

In a separate post hoc probe, we kept every target package and replaced the
other entity with another target from the same policy. We used each package
once as a distractor in a shuffled cycle per policy. The range heuristic now
marked both entities on 256/256 packages. The scoped checker stayed exact on
256/256. Pooling matched 193/256, three more than before. It produced 48 false
holds and 15 false clearances. The small net change masks 29 improvements and
26 regressions. This intervention changed the mix of distractor faults and
the overlap of identifiers as well as the range. It cannot isolate the causal
effect of numeric ranges. The matched packages reuse existing records.
Run `python -m qrb2.relations.scope_probe --check` to replay the
[paired counts](relations/scope-results.json).

This is an open-design consistency exercise prepared for future public replay.
The generator and checker share a specification. Eight settings can differ
only in identifiers for some policies. The 32 cases per policy share four
construction patterns, which limits extrapolation beyond the fixed data.
The [separate 32-package model study](MODEL_RESULTS.md) used the original
four-mechanism design. The [offline measurements](scoreboard/index.html)
compare checkpoints by family or level with paired runs shown separately.
No model results or denominators are combined across experiments.
Run `python -m qrb2.relations verify` to reproduce the
[per-policy results](relations/results.json).

## Limits and next steps

These records omit ambiguous wording, free-form attachments and real operating
costs. Shared templates and fixed fault frequencies make the observed rates
specific to this suite. Agreement between two implementations can miss a joint
misreading. A next test would freeze new policy forms and disjoint document
layouts before comparing readers. A second would allow multiple actionable
controls of the same kind with a revised citation contract.

[Reproduce the development experiment](development/REPLAY.md) with Python 3.12
and `python -m qrb2.dev verify`. The [heldout report](REPORT-v2.md) records the
original author-side checks.
