# Administrative relations challenge

This separate experiment asks one policy question about one subject in a batch
of fictional administrative records. It uses the same citation syntax as v2.
It has its own cases, generator, policies and denominator. All materials needed
for replay are included in this private release candidate. The answers are
intentionally derivable. Use the suite for inspection and debugging.

## Run from the repository root

Python 3.12, standard library. No network, model or private fixtures are needed.

```sh
python -m qrb2.relations verify
python -m qrb2.relations.scope_probe --check
python -m qrb2.relations replay
python -m qrb2.relations export cases.jsonl
python -m qrb2.relations example always-ready.jsonl
python -m qrb2.relations score always-ready.jsonl
python -m unittest discover -s tests
```

Export and example create new files. Export emits solver cases only. Example
writes all READY submissions. Replace the latter file with your responses.
The scorer expects a UTF-8 JSONL envelope for each of the 1,152 unique IDs.
Use null for a failed response. Omitted, repeated or unknown IDs and malformed
envelopes stop scoring. Response schema violations count as failures.

A case identifies the subject, policy code, complete policy text and cite kind.
Use only rows whose entity equals subject. Ignore list order. Apply the one
stated policy. On failure report HOLD with exactly one finding containing that
code and the ID of the unique target row of the requested kind. A passing case
requires READY with an empty list. All inputs have the required evidence for a
binary decision, including explicit empty sets. REVIEW earns no credit.
The citation points to the record requiring correction. It does not reproduce
every supporting calculation. An example of the submission shape follows.

```json
{"case_id":"A0000","response":{"decision":"READY","findings":[]}}
```

Only exact code and citation pairs count. A wrong citation costs one unsupported
and one missed pair. An invalid response misses all required findings and
contributes zero predicted pairs. The score command reports validity, decision
accuracy, exact accuracy, unsupported and missed counts, pair precision,
pair recall and code recall. Undefined ratios are null.

## What varies

Each mechanism has eight numeric or identity settings. Each setting produces a
clean package, a valid edge or near miss, a violation and a second violation.
There are 288 of each state. Variations within a mechanism share a template.
A second, independently chosen package for another entity shares the same
record kinds. A solver sees the shuffled rows and opaque IDs. The generator
keeps intervention labels outside the exported cases.

The [catalog](../qrb2/relations/catalog.py) specifies the exact citation for every
check. Each entry below identifies the operation and one decisive edge in its
four-way design. Families are navigation labels. Some mechanisms share operations
such as summation, but field renaming alone earns no additional entry.

| Code | Operation | Boundary or near miss |
| --- | --- | --- |
| duplicate | Reject collisions against a historical index | Adjacent unused reference |
| orphan | Resolve a required foreign key | A valid desk after a gap |
| cycle | Detect a cycle closed by adding a directed edge | Recipient with no outgoing edge |
| route | Find a path under a cumulative time budget | Indirect path exactly fits |
| separation | Detect intersecting duty assignments | One person has two compatible duties |
| matching | Find a complete one-to-one shift assignment | A flexible worker must leave the sole candidate for another shift |
| coverage | Detect uncovered days in a union of periods | Adjacent inclusive periods |
| capacity | Bound simultaneous use by counting active intervals | A departure and an arrival share an endpoint |
| handover | Reconcile two readings through signed adjustments | Adjustments cancel |
| transition | Validate each adjacent state in an event history | Return to draft followed by resubmission |
| precedence | Enforce strict prerequisite ordering | Neighbouring days pass, ties fail |
| business | Count workdays after notice | Weekend and holiday interrupt the deadline |
| month_end | Advance to the next calendar month end | Leap day |
| rounding | Apply a single half-up tax rounding | Half-cent tie |
| tiers | Integrate declining marginal rates across blocks | Last unit in block two |
| share | Bound an owner's grouped share of the whole | Exactly half |
| rolling | Apply a limit over every three-day window | First and third day hit the cap together |
| overdraft | Audit each prefix balance | Temporary zero balance |
| asof | Select the latest applicable quoted price | Same-day quote |
| weighted | Compare a vote-weighted mean | Unequal vote counts |
| median | Find central order statistics | Two central scores differ |
| remainder | Apportion leftover units by fractional rank | Equal remainders require a tie break |
| conservation | Reconcile two transaction streams after fees | Zero fee |
| exclusive | Require an exclusive evidence choice | Declaration alone qualifies |
| quorum | Count distinct eligible voters | Duplicate votes plus one other voter |
| checksum | Compute a position-weighted decimal check digit | Trailing zeroes |
| grammar | Validate mailbox syntax and reserved suffix | 001 allowed, 000 excluded |
| streak | Detect uninterrupted runs | Two pairs separated by a successful call |
| override | Resolve prioritized grants and denials | Personal grant overrides team denial |
| revision | Require contiguous versions and exact predecessor links | A single initial version |
| closure | Check completion over transitive dependencies | Unrelated incomplete task points into the project |
| changes | Recompute the exact changed-field set | No attributes changed |
| multiset | Match item occurrences with multiplicity | Repeated item, different order |
| inheritance | Resolve nearest explicit ancestor value | Fall back to the default |
| split | Detect grouped purchases needing joint review | Combined purchases equal the limit |
| conversion | Apply ordered rational exchange rates with truncation after each step | Intermediate half-cent changes the final answer |

## Reproducibility and interpretation

The [builder](../qrb2/relations/generate.py) injects faults using four explicitly
chosen conditions. It records the target ID after shuffling. The
[checker](../qrb2/relations/check.py) computes decisions from visible values.
It receives neither the intervention state nor the label. The
[replay](../qrb2/relations/experiment.py) compares these answers, reverses row
order and removes the second entity in turn. It checks unique IDs, group coverage
and unambiguous citations. A deterministic digest covers the canonical cases,
states and references. The [snapshot](results.json) also records all counts by
method, family, mechanism and state. A fresh seed changes ordering and distraction
patterns, with the same underlying intervention templates.

The local baseline applies only the six single-row checks for calendar month end,
rounding, tariff tiers, exclusive documents, check digits and mailbox syntax.
It defaults to READY elsewhere. A scope ablation deliberately pools detail rows
across entities while retaining the right summary. It runs on duplicate, orphan,
separation, matching, quorum, share, rolling and split. These eight rules allow
multiple detail rows without conflicting singleton records. Compare its 256
cases only with the same subset. The [paper](../PAPER.md) reports counts and
limitations. All policies are invented.

## Scope shortcut and matched comparison

In the original eight-policy subset, a business integer in 20 through 29
identifies the subject in 256/256 packages. Distractor parameters lie between
30 and 89. The separate [scope probe](../qrb2/relations/scope_probe.py)
shuffles the 32 subjects within each policy and uses the preceding subject in
the cycle as distractor. This preserves each policy's entire marginal record
distribution across roles. The shortcut now tags both entities in every pair.
The pooled reader gained 29 exact matches and lost 26. Its 193/256 result
includes 48 false holds and 15 false clearances. Reusing rows and changing
inter-entity overlap limit conclusions. The paired subset is separate from the
locked replay. [Scope snapshot](scope-results.json)
