# QualityRecordBench v2 protocol

One independent audit per fictional administrative package. Use the prompt from
`qrb2.protocol.prompt(case)` in a fresh context. Provide only that string to the
solver, with no file tools, examples, feedback or retries. Retain the exact model,
runtime, prompt, sampling settings and output limit for each run. Parse one JSON
object per completion. Reject duplicate object keys and nonstandard JSON constants.
Record parse failures as null. Keep one case_id and response per JSONL line, even
for timeouts. Record any subset by ID before inference and report its denominator.

## Design fixed before scoring

Eight public practice examples include answers. Two private partitions each have
1,024 fresh draws from separate fixed random streams. Use development for iteration.
Use heldout once per prespecified method. Families and policies overlap by design.
This tests new packages within familiar rules. No claim of unseen-policy transfer.

Each family has 32 packages per difficulty. Short uses a single subject and only
relevant rows. Filtered adds excluded details and an exempt control. Mixed adds
a second entity with independently varied faults. Dense also adds another qualifying
control and misleading notes. Row order, amounts, thresholds, identities and dates
vary. Within each block of 32, cover all 16 subsets of the four rules once plus
10 extra clean and 6 extra missing-only cases. The resulting 11 READY, 7 REVIEW
and 14 HOLD packages per block are intentional design weights. Multi-fault cases
can require two different citations. One missing field triggers REVIEW unless a
violation takes priority. Cite missing data even when HOLD takes priority.

Keys follow injected conditions. A separately written reader calculates findings
from visible records. Before scoring require agreement on every case, unique IDs,
unique normalized subject records across all partitions, all masks in every block
and matching SHA-256 commitments (LF line endings). Keep private inputs, keys,
generator, reader and per-case outputs outside public assets and solver access.

## Scoring

Primary outcome is fraction of packages with correct decision and exact unordered
set of (code, evidence_id) pairs. Secondary outcomes include valid response rate,
decision accuracy, micro pair precision and recall, code-only recall, unsupported
pair count and missed pair count. Undefined ratios are null. A wrong citation
counts as one unsupported pair and one miss. An unknown nonempty code is unsupported.
Reject extra fields, wrong types, empty strings, repeated codes, findings on READY
or empty findings on HOLD or REVIEW. Invalid answers fail exact and decision credit,
miss every expected pair and contribute zero predicted pairs. Always report validity
alongside precision. Break out scores by family, stratum and expected decision.
Use descriptive rates for this fixed finite suite. Treat shared templates as a
limit on extrapolation.

Compare always READY, a reader that ignores entity and eligibility filters using
the first summary, and a family-specific deterministic reader using all rules.
The last is a consistency check. All policies and data are invented.
