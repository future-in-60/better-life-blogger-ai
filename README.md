# Better Life Blogger AI V8.6.2

## V8.6 recovery

For an incomplete V8.5 or compatible AUTO run, select AUTO and preview, leave the question empty, and enter the original run ID or full cache key in checkpoint_id. A numeric run selects attempt 1. Keep the original input ID on retries. The source artifact and exact cache are read separately from the current usage ledger. The most recent checkpoint/recovery86/<source run>/progress.json resumes the saved stage. The original run and cache must still exist and the pending record must be less than seven days old. Missing or inconsistent records block generation.

[Validation log](validation-86.csv). The last live attempt paused on HTTP 503. Use the following original IDs on the test branch when the service is available and a live validation is authorized.

| Source run | State |
|---|---|
| 49011010667 | Completed and independently inspected. Do not rerun. |
| 49011903493 | Restart claim mapping on the revised draft. |
| 49012316787 | Resume final editorial review on the revised draft. |
| 49012612942 | Original hiking HOLD, untested recovery. |

The current workflow sets STOP_ON_LIMIT for Gemini. A 429 or 503 stops the attempt immediately. Cached approvals never replace the artifact inspector. Preflight links are candidate URLs only. V8.6.2 changes to resume, claim inspection and fresh selection have only offline test coverage.
[Ten-run V8.5 validation log](validation-85.csv)

AUTO preview uses the current quota ledger. A fresh category selection archives pending work. The flood and lightning recovery choices are tied to their original Actions artifacts. They require a matching approved checkpoint and never count toward new successes. Both have now completed. Do not dispatch them again.

The preflight report counts matching passages and candidate photos, not approved evidence or visual decisions. Only the independent inspect job confirms a completed preview. The V8.5 series ended at 3b9eafb with a hiking HOLD.
V8.4 restores the previous successful Lifestyle history into a separate cache namespace. Only the inspect job counts a success after downloading and verifying the uploaded preview. Its new, recovery and cached counts apply to one run. The previous Lifestyle recovery remains separate.

Enable resume_review for an existing review checkpoint only. AUTO preview checks the stored draft and ledger and sends one primary probe before resuming. A failed probe stops without retries.
Gemini 3.5 Flash Lite remains primary. An HTTP 503 in the V8.6 workflow starts a 15-minute primary cooldown. Preserve the Actions cache and resume with AUTO preview on the same branch. Review and photo approval require the primary. A missing list of rejected blocks leaves the draft on HOLD.

For eligible intermediate stages only, Gemini 3.1 Flash Lite must pass a free Standard pricing check and a daily evidence test before use. The local backup ceiling of five requests per day is a precaution, not a verified provider quota. Shared limits include retries and qualification requests (400/day, 10/minute, minimum gap 6 seconds). Pricing documentation cannot establish account billing status.

[Earlier V8.3 preview](https://github.com/future-in-60/better-life-blogger-ai/actions/runs/48959791748) stopped during review. The backup missed one supported claim. The V8.3.1 cooldown was tested offline.

Use the **Better Life Blogger AI** workflow with **AUTO**, **preview** and an empty **brief**. An empty AUTO dispatch ignores brief.txt. Explicit questions remain available for WRITE. The test branch uses a separate cache prefix. Do not schedule parallel runs sharing the same checkpoint.

## Automatic selection

The selector starts with reader tasks in tasks82.json and the existing source catalog. Each guide in guides82.json groups institutional URLs surveyed on Actions. Source probes 48907404225 and 48907588187 established availability only. The engine checks current pages, topic relevance and exact excerpts on each run. It ranks categories by recent use, prefers a different category from the last selection when tied, then considers task coverage and Search Console query matches. Zero query_count means no usable query data was received. In this case the proposed intent is editorial and search demand is unknown.

Topic checks include Blogger listings, the three known V8.1 previews and the last 500 local checkpoint entries. Only verified previews enter the local ledger. GitHub Actions caches may be evicted. Preserve checkpoint/topics.json for continuity across cache resets. The selector favors categories with sufficient evidence and cannot guarantee equal coverage indefinitely.

## Free allocation and recovery

Use a Gemini key with billing disabled. The workflow does not enable billing, provision credits or switch keys. The workflow sets GEMINI_DAILY_CAP to 400 and GEMINI_RPM_CAP to 10. Each Gemini attempt, including visual checks and retries, reserves a slot before dispatch. Starts are separated by at least six seconds. Requests share a rolling 60-second window and a 250,000-token estimate based on prompt size, image count and response usage metadata. The estimate is not the provider's billing counter.

The project serializes workflow runs and uses a file lock for processes sharing a checkpoint. The ledger cannot see unrelated clients, other branches' caches or executions after cache eviction. Usage is reset at Pacific midnight, while the rolling window crosses midnight. Each run allows up to 22 attempts including up to 12 research calls. A change to a local ceiling preserves today's reservations and never clears a provider daily block.

The program checks structured quota violations before message text. Daily 429s stop execution for the Pacific day. RPM and TPM errors trigger a shared cooldown and bounded retries. A 429 without a reliable window stops the current execution with a cooldown and is not treated as proof of a daily limit. Inspect gemini-budget.json and pause.json for details.

After an interruption, dispatch AUTO preview again with an empty brief once eligible. An unfinished question has priority if it remains eligible. Live source checks, duplicate detection and the review policy still apply. If the evidence or policy no longer matches, regenerate rather than trusting a stale manuscript. The model, input image bytes, article title and search phrase must match for a cached visual decision. The image license and attribution are rechecked. Cache entries expire after seven days. A delivered preview enters the topic ledger only after local artifact checks. The independent inspection job downloads the uploaded archive and verifies it again. No background dispatch is scheduled.

## Checking a run

* selection.json records automatic selection, category, intent and aggregated query matches.
* model-calls.json, when present, counts text generation attempts by stage. photo-diagnostics.json records visual requests, rejected candidates, sources and license metadata.
* AUTO preview validates article.html and its local WebP files before upload and after downloading the artifact. Run python verify_preview.py DIRECTORY against an extracted article-preview archive. Inspect the English article and credits before any use. Automated checks cannot establish third-party rights, search ranking or AdSense approval.
* DIAGNOSE with preview only reads Blogger data and inspects the OAuth token. The temporary draft probe is not used for preview. A successful GET does not establish write permission.
* To reproduce the offline checks, install requirements.txt and run python -m unittest -v.

# Better Life Blogger AI V8.1 — test branch

Use **AUTO** with **preview** for automatic topic selection or **WRITE** with **preview** and an English question. The artifact is named `article-preview`. Extract the whole archive before opening `article.html` so the local WebP files resolve. No public publishing is supported.

* `official_sources.json` records runner reachability, with probe run IDs. Reachability alone never counts as evidence. The approved registry in `checkpoint/approved-v81.json` is keyed by question, URL, extracted document, audit version and model. Live fetch and exact block checks still apply on cache hits.
* Automatic selection interleaves categories and considers the last 20 categorized entries. A category without adequate sources can be skipped. Explicit questions do not switch topics.
* The writer divides the draft into complementary parts, tracks distinct evidence IDs and submits the combined text for review. Publication remains a human decision. HOLD fails the article workflow. Inspect research-diagnostics, write, quality, review and photo-diagnostics in the artifact.
* The body target excludes title and photo credits. Verify exported previews with `python verify_preview.py path/to/extracted/artifact`. Rights checks cover explicit Commons CC BY or CC0 metadata and visible credit. Check attribution, depicted people and third-party rights manually before use.
* Run `python -m pip install -r requirements.txt` followed by `python -m unittest -v` for offline regression tests. Never commit credentials, artifacts or checkpoints.

## Historical release notes

# Better Life Blogger AI V5.1
Replace repository files including .github/workflows/blog.yml. Keep existing secrets. Run AUTO + draft for automatic question selection, public source discovery, literal excerpt checks, writing, editorial review and draft delivery. PLAN, WRITE and REVIEW remain available. WRITE accepts a question. HOLD means no draft was created; inspect write.json and evidence-checked.json. No public publishing or schedule is enabled. Crossref discovery and institutional HTML retrieval require no new key; availability and coverage vary. AI source suggestions are unverified leads until fetched. Exact excerpt matching and AI review are not proof of entailment. Original title graphics only, not stock photos. Search Console and GA4 variables are optional; no search volume estimates. Preview does not upload images. Blogger slug and search description are suggestions in write.json, not set through the API. Human review required. Never commit secrets.

V5.2: stage-specific JSON validation, up to four attempts, HOLD on invalid responses, offline unit tests. Live API not tested.

## V5.4
AUTO uses five rotating source-catalog questions, fetches actual official pages before committing to a question, and selects numbered verbatim sentences. Catalog URLs are unverified leads until runtime. Two distinct source hosts are required. Explicit questions never silently change. PDF text extraction is limited to 20 pages and 2 MB; scanned PDFs are not supported. Google Search Grounding is disabled to avoid paid usage. Existing editorial review and draft-only delivery remain. Pixabay is not enabled: image licensing and hosting need a separate compliant implementation. No live API integration was tested locally. Search demand remains unknown. Edit source_catalog.json to expand the limited initial topic pool.

## V5.5 photos
Openverse discovery (Commons source only), then Wikimedia Commons metadata verification and direct Commons fallback. Only CC BY and CC0 JPEGs with author and source are accepted. Three distinct photos required; otherwise HOLD. Preview uses local WebP; draft uploads to existing image repository. Inspect photo-diagnostics.json and verify original file rights, personality rights and relevance manually before publishing. No Pixabay key needed. Duplicate checks are within one article, not across historical articles. Relevance is lexical, not visual. No live API tests performed.

## V5.6
Split metadata and body generation; use integer evidence IDs mapped to exact checked excerpts. Invalid response diagnostics record field types and finish reasons, not raw text. Photo tests use a temporary directory; workflow clears output before production. Existing secrets unchanged. Local unit tests do not exercise live APIs.

## V5.7
Structured JSON schemas for metadata, body, review and research responses; safe normalization of blocker strings, status formatting, metadata length and numeric evidence IDs. Nonempty blockers and overlap still prevent drafts. Validation diagnostics include field-level reasons without raw responses. Run `python -m unittest -v test_response_guard test_research test_photos test_writer test_v57`. Live Gemini schema compatibility and Blogger delivery require a workflow run. No new secrets. PLAN retains its existing validation.

## V5.8
Actual post URL validation, bounded retry for unexplained HOLD, and run-info.json with version and commit. Explicit editorial blockers remain blocking.

## V5.9
Photo search variants, provider counts and rejection diagnostics; PNG/WebP accepted under existing CC BY/CC0 policy. Editorially approved drafts may proceed with zero to three photos; photo-status.json flags missing photos. No public publishing. Live APIs untested.

## V6.0 — Blogger diagnostics
Run `gh workflow run blog.yml -r main -f editor_mode=DIAGNOSE -f delivery=draft`.
This skips Gemini and photo generation, checks OAuth scope, user, blog membership and admin access, then attempts a uniquely named private draft and deletes only the returned post ID. If deletion fails or insertion times out, inspect Blogger drafts for PRIVATE API DIAGNOSTIC. Download article-preview and inspect blogger-diagnostics.json. No public publishing. Normal draft runs perform read-only preflight. Photo search now retains topic anchors and requires stronger keyword overlap; no visual model verification yet.

## V6.1 — preview-only development
Default delivery is preview. AUTO + preview generates article.html, write.json, review and source evidence, local WebP photos and delivery.json when editorial checks pass. Download article-preview and extract all files together to open HTML with local images. Manual Blogger entry requires uploading those photos separately; local paths are not public URLs. Preview still reads existing Blogger posts and uses Gemini and public source/image services. No Blogger writes or image repository uploads in preview. Draft and DIAGNOSE are blocked unless repository variable ALLOW_BLOGGER_WRITE=true is explicitly set; leave it unset during the pause. No scheduled runs. Existing editorial HOLD rules remain. Live APIs are not tested locally.

## V6.2
Transient Gemini failures retry after 10/30/60/120 seconds. Validated responses are cached by exact prompt and model; changed prompts are regenerated. No automatic model switching. Blogger write protection unchanged.

## V6.3
Preview remains default; Blogger writes require explicit opt-in. Topic history is stored in the Actions checkpoint cache (not permanent; cache eviction is possible). Nine source-first topics, category variation, duplicate screening, fallback research, 800–1200 word editorial target, minimum 500 words and three sections, two cited sources, paragraph-level AI review and revised photo queries. Source leads are not verified until runtime. No visual AI or guaranteed search ranking. Existing historical previews are not automatically imported.

## V6.4 research upgrade
Structured HTML paragraphs, lists and table rows; numbered evidence selection; near-duplicate removal; up to five research subquestions and additional source discovery when catalog evidence is insufficient. Writing requires at least 15 distinct excerpts, three hostnames and 180 evidence words. These are editorial heuristics, not Google ranking requirements or proof of factual correctness. Preview/write protection remains unchanged. External integration requires live testing.

### V6.5
AI-assisted concrete photo queries with deterministic fallback, unique query and candidate tracking, explicit license/metadata rejection reasons, custom attribution and section placement. Openverse discovery is broader but Commons remains the authoritative source; only CC BY and CC0 are accepted. Visual verification is not implemented; manual rights and relevance review remains required. Preview only by default. No new paid API. Live provider behavior is not verified locally.

## V6.6
Run PHOTO_TEST with delivery=preview and optional brief (default sleep routine). No Blogger authentication, article generation or image repository writes in this mode. Gemini vision checks at most nine downloaded candidates; failed checks reject the image. Commons category names are best-effort guesses. Openverse candidates still require Commons provenance. License allowlist unchanged. Live API behavior is not verified by unit tests.

## V6.7
- Canonicalizes explicit CC BY and CC0 deed/legalcode URLs, including localized suffixes.
- Falls back to trusted Wikimedia original URLs when thumbnails are unsuitable; HTTPS only for downloads, no redirects.
- Recognizes encoded Commons file links and Special:FilePath links from Openverse; Commons remains authoritative.
- Stops search when the visual review budget is exhausted and allows relevance reconsideration under a different query.
- CC BY-SA, ambiguous public domain and non-Commons sources remain excluded pending rights workflow improvements.
- PHOTO_TEST and Blogger write protection unchanged. External API behavior requires live testing.

### V6.8 research recovery
Search actual web results first (DuckDuckGo HTML, .edu/.gov), then Crossref/Europe PMC and AI URL leads if needed. Search results are leads only; each source is fetched and excerpts selected from actual text. Round-robin institutional domains; 12 URLs per pass, up to 12 catalog topics (catalog size permitting). Failed URLs cached for 30 minutes or 24 hours for 403/404; successful URL status prioritizes rediscovered URLs, never caches evidence. Existing checkpoint workflow persists status. Evidence gate remains 15 unique excerpts, 180 words, three distinct institutional domains (subdomains do not count separately). Search HTML may be blocked; no bypass or guarantee. Photo engine unchanged; preview remains default.

## V6.9 source-first
AUTO collects reachable official documents before proposing a final question. Catalog entries are unverified leads, not guaranteed URLs. Official index/RSS/sitemap link extraction is bounded; Crossref/Europe PMC are fallback. No DuckDuckGo or AI-generated URL calls on the new AUTO/WRITE path. Failed topics cool down for 24 hours; RESEARCH_TEST does not add cooldowns or mark topics published. RESEARCH_TEST uses Gemini and local history but does not contact Blogger or generate photos/articles. Existing photo and editorial gates remain unchanged. Live network integration is not tested locally. OpenAlex is not enabled; its usefulness and access requirements need separate validation.

## V7.0 quality gates
Source-first AUTO/WRITE and RESEARCH_TEST now use document relevance review and two independent excerpt-selection prompts (same configured model). Navigation filtering and minimum excerpt length remove many fragments. Supplied excerpts no longer bypass semantic checks. A source must contribute at least three approved excerpts per document; existing 15 excerpts / 3 domain groups / 180 words gate remains. Article gate now requires 800 words and three cited domain groups. Additional catalog leads are unverified until fetched. Same-model checks are not independent human fact checking; domain groups are only a proxy for institutional independence. More AI requests and HOLD outcomes are possible. Photo engine unchanged. Blogger writes remain paused by default. Run RESEARCH_TEST first.

## V8.0 — bounded source-first engine

AUTO, WRITE and RESEARCH_TEST now use engine8.py. 102 curated question leads (not 102 verified topics), source-first selection, exact excerpt IDs, document relevance and excerpt audit, academic title screening, PDF line extraction, 8 MB fetch cap, distinct failure TTLs, 24 candidate / soft 20 minute research budget. A source can contribute one or two useful excerpts; the global 15 excerpts / 3 domains / 180 words gate is unchanged. The 800-word article gate and photo engine are unchanged. The budget is checked between topics, not a hard deadline. Google Search Grounding and OpenAlex are not enabled or implemented; no new paid search dependency. Catalog URLs are leads, re-fetched at runtime; no claim of live validation. Blogger write protection remains unchanged. Use RESEARCH_TEST or AUTO with delivery=preview. Existing legacy modules and tests are retained for compatibility.
