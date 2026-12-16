# Research inventory in V8.18

The manual workflow defaults to normal generation. A separately authorized
research run uses AUTO, preview and research_stock=true. Leave the brief and
checkpoint empty, restore_photos=none, resume_review=false and private_draft=false.
This option reads Blogger listings to detect duplicates. It does not write a
draft or run Inspect or Approve. A green research job can yield zero candidates.

## Evidence boundaries

- catalog818.json contains leads. A URL, a term match or an extracted paragraph
  cannot establish factual support. Live content is required. Page clusters
  produce provisional questions and also supply the existing discovery pipeline.
- Research uses the existing screen and independent audit. A parent paragraph
  contributes at most once. Related publisher aliases count together. Neither
  the local duplicate filter nor the alias map can establish semantic independence
  for every publisher or paraphrase.
- checkpoint/evidence818/ready contains hashed snapshots. The next run must
  recheck sources, registry, intent and image eligibility. Hold and claim markers
  are separate from the original snapshots. Count only live, rechecked records
  in output/research-stock.json, not files in the directory.
- Research readiness means at least 15 verified excerpts, three institutions,
  180 evidence words, duplicate checks and three usable photo files. Visual
  suitability is still pending. Generation retains its own visual, citation,
  editorial and delivery gates.
- At most two candidate attempts per run. Study the distribution by institution,
  newly accepted passages and transport interruptions in research-diagnostics.json
  and research-yield.jsonl. Count paid or free provider attempts from the existing
  ledger, not the number of completed semantic decisions. The research ceiling
  remains 12 requests, retries included.

## Offline checks

Run bash scripts/offline864.sh with the project dependencies installed.
The suite copies source and fixtures to a temporary directory, clears credentials
and blocks socket connections. Synthetic inventory checks are not live results.
