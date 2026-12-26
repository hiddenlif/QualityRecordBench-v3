# Administrative quality records | v2

The frozen heldout set contains 1,024 fictional packages across orders, invoices,
approvals, receipts, inventory, revisions, training and support. Each family
combines a filtered total, a cross-field comparison, a conditional status check
and a missing-data rule. Each of the 32 rules occurs alone in every stratum.
The separate development set has the same design. The eight worked practice
packages are excluded from both. The [protocol](PROTOCOL-v2.md) fixes scoring
and sampling. The [commitments](practice/v2.lock.json) identify the evaluated files.

## Deterministic runs

| Method | Valid | Decision | Exact | Pair precision | Pair recall | Unsupported | Missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Always READY | 100% | 34.38% | 34.38% | undefined | 0% | 0 | 1,216 |
| Unfiltered reader | 60.55% | 38.09% | 29.49% | 51.37% | 44.74% | 515 | 672 |
| Policy reader | 100% | 100% | 100% | 100% | 100% | 0 | 0 |

The unfiltered reader follows the arithmetic and comparison rules but accepts
every entity and every detail or control row. Exact matches fell from 256/256
on short packages to 40/256 on filtered, 2/256 on mixed and 4/256 on dense.
Repeated codes from multiple controls invalidated 404 packages. The 515
unsupported pairs count only valid responses. Even when a predicted code
matched, the cited row could belong to another entity. Code recall was 48.11%.

The policy reader agreed with the intervention keys on all 2,056 packages.
It encodes each family's rules directly. This checks fixture consistency.
Shared rule interpretations can still produce common mistakes. The strata
combine several changes, so differences cannot isolate a single cause.
The fixed suite measures these fictional policies only.

## Reproduction

Python 3.12, standard library, repository root. Run
`python -m unittest discover -s tests` for public checks. With the private
author workspace, run `python private/v2/build.py` to regenerate inputs,
`python -m private.v2.audit` to verify commitments and
`python -m private.v2.evaluate` to reproduce the [grouped results](results-v2.json).
The evaluator accepts an optional complete prediction JSONL path.
