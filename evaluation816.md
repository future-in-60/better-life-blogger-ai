# V8.16 offline evaluation

Use a checkout containing 6a00217 and 8421895 with requirements.txt installed.
Run `python evaluate816.py` and `bash scripts/offline864.sh`. Neither dispatches a
workflow. The comparison script reads the two earlier research893.py modules
from local Git history. It replaces network discovery and potential estimates
with the same inputs for all three portfolio functions. No API keys are needed.

## Observations

history816.json contains sanitized summaries of 53 completed runs. Each run ID
maps to https://github.com/future-in-60/better-life-blogger-ai/actions/runs/RUN_ID .
The data comes from article job annotations and overall conclusions. Recovery
is identified by recovery input or the manuscript recovery counter (49449227391).
Tally new runs separately from the four recoveries. An empty coverage array
means no completed coverage report. It does not establish zero available facts.
A report with at least 15 verified passages, 3 institutions and 180 words counts
as sufficient supply for the historical comparison. It may include earlier
verified passages. These counts cannot be used as marginal yields.

| Cohort | New runs | Sufficient supply | Approvals | Requests incl. failed runs |
|---|---:|---:|---:|---:|
| 813 | 19 | 16 | 11 | 224 |
| 814 | 19 | 10 | 6 | 218 |
| 815 including 8151 | 11 | 6 | 2 | 126 |

Use the verified counts only as outcomes. Candidate sets, page texts, image
bytes and preselection forecasts are incomplete. The three cohorts were run
at different times against different supplies and server conditions. No
historical approval uplift can be inferred from a ranking change.

## Controlled tests

The five pairs in evaluate816.py ask which synthetic input the ranking selects.
Expected preferences are complete evidence, one remaining audit, multiple
direct institutions over weak prior yield, an affordable gap and the sole
feasible alternative. V8.13 matched 2/5, 8421895 matched 3/5 and V8.16 matched
5/5. These are regression expectations chosen for this change. They are not
a held-out predictor of article approval or provider responses.

## Cost and safety

A completed pool can avoid both research calls. A pending group needs at least
one audit. An unseen group needs a screen and audit. Per-question estimates
use earlier completed responses when available and otherwise use these floors.
A matching zero-admission proposal pack avoids one logical call while present
in the bounded cache. Keep one initial photo call and eight downstream slots
within daily, run and manuscript limits. This reserve cannot guarantee success
through multiple outages. With two visually suitable photos, at least three
other distinct checked files across two queries, and ten remaining calls,
defer the other files to the mandatory final body review. This can eliminate
one preliminary batch, but may spend writing calls on an eventual photo HOLD.
The final gate still requires three reviewed, licensed files.

## Two-run validation after authorization

1. Run AUTO preview once. Compare candidate provenance, prior conversion,
   verified count and host distribution, remaining calls, supply change,
   visual batches, actual manuscript length and all three job conclusions.
   Check the previous ledger digest against the restored cache.
2. Continue only after checking the first result. Confirm that an exhausted
   topic has new distinct relevant material before re-entry and that pending
   data passes the unchanged source and context checks. Inspect deferred
   images and final audit results when that path occurs. Stop on quota,
   fees, invalid ledger or an unresolved repeat failure. Two runs can test
   specific paths, but cannot establish sustained approval performance.
