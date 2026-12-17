# Passage selection evaluation

## Recorded data

Replayed the inventory summaries in saved GitHub check annotations for
[49931745032](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/49931745032)
and [49933198295](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/49933198295).
The 71 review flags were distributed across peppers (21), communication
(3 then 12), and tomatoes (35). The only eligible flag reason present in
the recorded rejection counts was irrelevant. There were 128 such first-pass
rejections out of 213 inputs. The second pass received 20 excerpts and
retained 16. No per-passage source text was available for the flags.
No checkpoint conflict could be tied to an individual task in these saved
summaries. These are incomplete annotations, not a full run log.

Use `python replay822.py FILE...` with saved parsed annotation arrays or
individual targeted884 run snapshots. Never add local snapshots to git.
The snapshot comparison joins seen pairs by URL and text digest. It checks
the saved input and verified-row digests, not page provenance. A lower rank
for a previously supported excerpt is a review signal only.

## Synthetic comparison

With the same three synthetic URLs, distribute (GOOD + NOISE)[i::3] from
test_precision822.py across the three pages. Use the communication question,
an auto guide with terms communication and language, no prior approvals,
and targeted884.ranked with whole=True. Compare against 6a6b604.

| Measure | Before | After |
| --- | ---: | ---: |
| Local pool | 9 | 7 |
| Distractors in pool | 6 | 1 |
| Useful fixtures retrieved out of 6 | 3 | 6 |
| Useful fixtures in first six | 0 | 6 |
| Institutions in pool | 3 | 3 |

These are authored regression fixtures, not historical model verdicts.
Neither pool requires more than one screening batch. No API savings are
demonstrated. No model inference, photo approval, or new evidence is implied.

## Next live check

Restore the 12 existing passages and confirm the 4 institutions against live
sources. Retain the old request ledger. Review new independent sources for
listening, clarification, nonverbal communication and contextual limits.
Do not propose a ready task unless the two semantic passes and the existing
photo and duplicate checks succeed. Compare yield per billed attempt, not
just volume. Preserve any conflicts for diagnosis.
