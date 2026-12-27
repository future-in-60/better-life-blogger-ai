# Official source supply audit

The requested historical baseline is 3ff4735. The working branch already included
32ff1df and subsequent fixes up to ea1003b. This audit preserves those changes.

## Archived observations

[Run 50911998324](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/50911998324)
reported 58 catalogue URLs checked, 21 accessible (36.21%) and 15 relevant
across the family reports. Six accessible entries did not contribute to those
relevance counts. They are separate from the 37 inaccessible entries.
The family reports marked five proposals and two novel proposals. Neither
flag proves registration or Gemini acceptance.

[Run 51035473833](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/51035473833)
reported the same catalogue digest
`59daea3e9bb5c39c1594a94a7702355468640a19c535f2385cff5c314b25d9cb`.
Its latest_known aggregate covered 58 entries, with 18 checked in that run.

| Latest recorded result | Count |
|---|---:|
| Extracted | 21 |
| Restricted | 11 |
| Missing | 2 |
| ConnectionError | 6 |
| ConnectTimeout | 1 |
| Unknown | 17 |

The two snapshots cannot establish identical per-URL outcomes. No original
per-URL attribution to HTTP codes, redirects, DOM change, JavaScript dependence
or parsing failure is possible from these aggregates. Preserve unknowns.

## Discovery and evidence

In 50911998324, topic814.summary counted 9,586 indexed URLs outside the guide
catalogue. 82 (0.86%) occurred in matching checkpoint page keys. These keys
do not establish a model submission. 25 URLs provided verified rows (30.49%
relative to the 82) and seven were in approved candidate pools (28% relative
to the 25, 0.073% of the index). Pool membership does not establish a published
citation. These are checkpoint set counts. The reasons for the other 9,504
URLs cannot be reconstructed from the totals.

| Historical preflight | Requested | Downloaded | Extracted | Screened | Owners | Potential |
|---|---:|---:|---:|---:|---:|---:|
| Cycling | 11 | 4 | 4 | 3 | 2 | 28 |
| Stargazing | 14 | 5 | 5 | 5 | 2 | 28 |
| Birdwatching | 12 | 4 | 4 | 3 | 2 | 28 |

All three stopped at institution_gap. A historical host count alone does not
identify which institutions supplied verified advice. Candidate routes already
listed in guides82.json include [NHTSA](https://www.nhtsa.gov/road-safety/bicycle-safety),
[BLM](https://www.blm.gov/programs/recreation/stargazing) and
[Cornell Lab](https://www.allaboutbirds.org/news/building-skills-the-4-keys-to-bird-identification/).
No live fetch or new evidence credit was performed. For each candidate first
compare the owner with restored evidence, then check the exact local action,
conditions, duplication and both independent model decisions.

## Offline checks and next audit

The synthetic AUTO fixture substitutes source pages, photo results and the
question model. It intercepts portfolio handoff after registration. Deep document
URLs previously yielded zero registrations. The same three topics now reach
handoff with three distinct fixture institutions, 15 distinct potential passages
and three simulated photo file checks each. The test compares paragraph hashes
against source lines. No verified evidence or Ready stock is produced.

For future authorized runs correlate source-funnel823.jsonl (fetch, brief,
actions, group reasons, potential page and paragraph hashes, registration)
with pipeline8244.json (unique passages, submission and verdict stages)
and catalog818.json (current checks versus accumulated diagnoses). Keep repeated
visits separate from unique documents. Compare the three source families
against the current queue before considering any new topic. Never re-register
approved or held work.
