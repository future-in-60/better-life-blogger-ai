# Research admission and group photo supply, V8.24.10

## Evidence boundary

[52078007287](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/52078007287)
on fe922f2 reported volunteerfit with 9 requested pages, 2 downloaded,
2 extracted, 3 screened, 3 preflight hosts, 18 potential passages, 15 photo
candidates and 3 usable files. Discovery allocation reported zero admissions.
The visible annotations did not contain its final decision, current verified
inventory, spending history or per-excerpt trace. Four photo_metadata drops
refer to new question groups. They cannot explain this candidate's failure.

## Stock path

1. feasibility85.shortlist calls admission8234.begin after live source and
   photo checks. A pass here supplies an input to ranking.
2. engine8.choose estimates partial stock for discovery allocation. The
   separate final selection filters inventory and ready815.photo_blocked.
3. research893.portfolio calls targeted884.potential and may replenish once.
   Restore, distinct evidence, independent providers, remaining slots, yield
   and hybrid816.fresh_supply determine feasibility. A spent pool normally
   requires max(2, 15 - verified) distinct unspent instructions. The preexisting
   narrow institution-only path and pending audits retain their own rules.
4. hybrid816.admission checks actual remaining slots and low-yield trial
   completeness. engine8 checks remaining headroom, deadline, cooldown and
   similarity before collect. Only submitted screens count as submissions.
5. Compare eligible82410 with pipeline8244.json. signal_count is the direct
   signal count, fresh is the independent trial window, unspent measures the
   separate spending gate when applied, delivered counts first-pass passages.
   A null field means no recorded observation. eligible is a preflight flag.
   The summary includes all eligible decisions even beyond the 24-row preview.
   omitted_documents counts university entries outside the preview.

## Offline replay

On both the base and patched code the same synthetic question fixture
restored 11 fictional verified passages from one provider and included seven
candidate passages from two other providers. The same 18/3/15/3 preflight
counts admitted two mock calls and a simulated queue save with fresh supply.
With all seven marked spent, no calls were made. This is one sufficient
explanation for a zero-call outcome, not attribution of the historical run.
No admission threshold was changed.

The group search fixture found zero images via the label and its individual
words. A phrase from the same subject's instruction yielded five simulated
results, three retained, one missing an author and one unrelated to the subject.
No visual approval was granted. The existing ten-query ceiling applies across
all phrases. Group metadata failures are aggregated by subject/action and reason.
The source funnel records query hashes, never credentials or whole passages.

## Leads awaiting live extraction

| Institution | Document | Scope to check |
|---|---|---|
| NCVO | [Opportunities](https://www.ncvo.org.uk/get-involved/volunteering/opportunities/) | UK context, directory links versus actual selection guidance |
| University of Florida | [Service opportunities](https://www.gatorsvolunteer.ufl.edu/resources/tips-for-finding-the-right-service-opportunity/) | Student service, role fit, time requirements |
| University of Maryland | [Volunteer toolkit](https://communityengagement.umd.edu/toolkits/volunteering-toolkit) | Campus requirements versus general advice |

All three pass the local URL policy and have distinct owner keys. NCVO already
has another path in institutional_leads.json and cannot count twice. No source
bodies or production rejection records were available offline. Compare subjects,
actions, conditions, provenance, prior verified text and rejected passages at
live retrieval. The new URLs contribute no automatic evidence credit.
