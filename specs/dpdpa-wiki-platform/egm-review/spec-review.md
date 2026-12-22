# Spec review: dpdpa-wiki-platform (spec.md, intent.md)

date: 2026-12-22
branch: spec/wiki-platform
head: e3b56c5
target: specs/dpdpa-wiki-platform/spec.md (intent.md as context)
method: sd-plan-review (Engineering, plus Design for /updates and /sources), then three zero-context EGM reviewers on the spec (comprehension, design, codebase-details). I checked every finding below against the code myself. Findings I could not confirm are listed under "Dropped".
verdict: Revise. The scope stands. Four blockers in the contracts have to be settled before an agent builds.

## Blockers

S1. **AC4's 85% offline recall measures the mock model, not retrieval** (spec.md:169-172, intent.md:83-84).
- Offline, `MockModelClient.generate_json` cites only the first URN in the prompt (`model_client.py:578-585`: `first_urn = urns[0]`, `"cited_urns": [first_urn]`). Recall is scored only on cited labels (`real_corpus.py:275`).
- Of the 60 answer cases, 12 expect one provision, 34 expect two and 14 expect three. Each law object carries one label.
- I computed the ceilings over the real corpus with holdout:
  - If a law object ranks first, mean recall can reach at most **56.1%**.
  - With an oracle that picks the best single object, the ceiling is **91.4%**.
  - So 85% can only be reached when a multi-provision answer object ranks first in almost every case. Exact matching and law-first ranking push the number down.
- Offline sets `OFFLINE_MODE` (`real_corpus.py:363`), so the vector lane never runs and "fusion" offline means keyword plus exact.
- Only 2 of the 64 golden questions name a Section or Rule, so exact matching can move at most 2 cases.
- **Fix:** keep `provision_recall_mean` as a ratchet, and set the AC4 target on `expected_in_retrieved` (recall@k). Its baseline is 0.725 (`baselines/real_corpus_offline.json`), and a target of at least 0.85 is plausible. A separate option is to make the offline mock cite every retrieved object that holds an expected label.

S2. **The "law lane (layers 1–3)" filter reads a field that does not exist** (spec.md:15, 52, AC5 at 174-178).
- `stored_object_schema.json` has no layer. `storage/models.py` has no layer column. The retrieval dicts (`reasoning_engine.py:106-116`) carry no layer.
- The only reader, `api_service.py:568` `ko.body.get("source", {}).get("layer", 1)`, defaults to 1, so a filter written like it fails open.
- **Fix:** define the lane on a field the contract already requires, such as `source_credibility in {primary, primary-derived}`, plus gazette or registry `source_urn`. Exclude any object missing that field. Say explicitly whether the 511 Answer objects (`primary-derived`) are law lane. That decision also decides whether S1's ceiling is 56% or 91%.

S3. **The start dates and provision labels the backend needs are not in the deployed backend** (spec.md:57-59, 122-127, AC3, AC6).
- `Dockerfile:21-22` copies only `src` and `DPDPA_BIBLE.md`.
- `provisions.json` sits under `deployments/dpdpa-wiki` (`corpus_contract.py:31-32`).
- The spec also says "the law file" without naming it (spec.md:123, 142).
- **Fix:** name `deployments/dpdpa-wiki/src/data/law/provisions.json` (field `in_force_from`) as the single source. Either ship a pinned copy into the image or read `body.in_force_from` and `body.provision` from the stored law objects (`build_knowledge_objects.py:194` already writes them). Fail `/health/ready` if neither is present.

S4. **The `/v1/ask` access control is a value the caller sets** (spec.md:74-75, 89, 132-133, AC9).
- `consumer` is a field in the request body, so any caller can send `"shiksha"`. CORS does not bind server-to-server calls.
- The current CORS settings also let in any `*.vercel.app` (`api_service.py:62`), and `saralprivacy.com` is not in `DEFAULT_ALLOWED_ORIGINS` (`api_service.py:42-51`).
- **Fix:** give each consumer its own API key header, checked with `secrets.compare_digest` the way `require_admin` already is (`api_service.py:180-186`). Map key to consumer, and return 401/403 from the key. Add saralprivacy.com origins. Run sd-security at review, since this is an auth change.

## Majors

S5. **`fetch` cannot fill the registry** (spec.md:40-41, Q2 at 245, intent.md:78-81).
- `record()` (`official_sources.py:459-472`) only writes hashes into entries that already exist. The registry is `[]`.
- **Fix:** the human gate is "Dilip writes the entries, then runs fetch". Correct the Q2 and A1 wording.

S6. **The registry fields are named wrongly, and the page rules are undefined** (spec.md:10-11, 34, AC10).
- The real fields are `authority` (not issuer), `issued_on` (optional, not date), `sha256` and `text_sha256` (both null until fetched), `kind` and `status`.
- **Fix:** specify:
  - which `kind`s count as "developments" on /updates (suggested: everything except act and rules);
  - the sort order for undated entries;
  - how superseded entries show;
  - which hash /sources shows, and what an unfetched entry shows;
  - display names for authority codes.

S7. **"Opens the provision pages it affects" has no data behind it** (spec.md:32-33).
- The registry has no link to provisions, and spec.md:40 says no fields are added.
- `in_force_source` in `provisions.json` is official-sources T4 work and is not built yet.
- **Fix:** drop this step this cycle, or derive the link from `in_force_source` once it exists.

S8. **The `/v1/ask` response contract collides with the existing one** (spec.md:77-89).
- `QueryResponse` already has `citations` (`api_service.py:218-224`), each with urn, title, version and evidence. The spec adds a different `citations` list on top.
- Outages today return `{"detail": ...}` through `HTTPException` (`api_service.py:280-284`), not `{"error": "model_unavailable"}`.
- `trace` and `raw_output` (`reasoning_engine.py:312, 335`) would reach third parties.
- `trace_id` does not exist (`tracer.py:55-61`).
- **Fix:** write an explicit v1 response model in which each citation gains `in_force_from` and `status_on_as_of`, and drop `trace` and `raw_output`. Add a `JSONResponse` for 503. List 422 (bad `as_of_date` or `language`), 429 and 500. Generate `trace_id` with uuid4.

S9. **The existing prompt contradicts AC6.** `reasoning_engine.py:232` writes `Date: {ko['date']}`, and Act objects carry 2023-08-11 (`real_corpus.py:96`, `build_knowledge_objects.py:192`). S8 would show "start date not yet verified" and a date in the same block. **Fix:** replace the `Date:` line with the status line, and have AC6 assert that no other date appears for S8.

S10. **The context block cannot represent an Answer object.** Its contract has a single `label` and `in_force_from` (spec.md:46-54), but an Answer object cites several provisions (`body.cited`, `body.rules_in_force_from`). **Fix:** give one status per cited provision, or exclude Answer objects (see S2).

S11. **`as_of_date` and `language` have no path through the engine.** `retrieve_context(self, query)` (`reasoning_engine.py:88`) and `query(self, query_text, trace_context=None)` (`:267`) take neither. **Fix:** state the new signatures, keep `/knowledge/query` behaving as before, and name the "today" timezone (Asia/Kolkata).

S12. **AC7 will flag correct answers** (spec.md:187-192).
- An answer that correctly says "the Act has no 'legitimate interest' basis; Section 7 lists legitimate uses" would be marked ungrounded.
- `build_knowledge_objects.py:355-358` already has a terminology check with an exception for echoing the asker's own words.
- **Fix:** move that check into one shared term list, keep the asker-echo exception, and also allow negated mentions. Define the 6-hour rule as a regex that fires only when the deadline is tied to a DPDP Rule citation and CERT-In is not named. Add a matching Behavior item.

S13. **AC1 names the wrong thing.**
- `publishing_agent.py` does not produce objects. It validates against `knowledge_object_schema` (`:20, :59`) and stores them.
- The factory's evidence carries `coordinates.hash` of a page chunk (`structuring_agent.py:59`). The contract needs `chunk_sha256` of the whole provision text and a gazette `source_urn` (`corpus_contract.py:95-110`).
- `source_credibility` belongs to the object, not the evidence item; the item-level field is `source_tier`.
- Objects from any non-gazette source fail the contract until official-sources T3 lands.
- **Fix:** name a `to_stored_row()` transform, limit AC1 to gazette sources, and list official-sources T3 as a prerequisite for everything else.

S14. **Per-IP rate limiting starves server-side consumers.** The limit is 10 a minute and 100 a day per IP, held in process (`api_service.py:162-177`). Shiksha's backend would share one quota for all its users. **Fix:** set per-consumer quotas keyed on the API key, and attach the dependency to `/v1/ask` explicitly.

S15. **RRF is underspecified** (spec.md:15). No k, weights, per-lane candidate count, top-N after fusion or refusal floor is given. **Fix:** use k=60 with equal weights, put exact hits first, and fuse only candidates that clear the existing BM25 `MIN_COVERAGE` floor (`keyword_ranker.py:18, 78`), which then stays the refusal gate.

S16. **Empty pages would ship as indexable public pages.**
- AC10 requires /updates and /sources in the sitemap and nav even when the registry is empty. The registry is `[]` today.
- `prerender.mjs:116` puts every public route in the sitemap.
- **Fix:** keep both routes noindex and out of the sitemap and nav until at least one entry exists, or gate launch on S5.

## Minors

- S17. spec.md:13 says the host is resolved "once per process", but AC2 retries on failure. Reword to "caches the first successful lookup".
- S18. spec.md:57 and AC6: state the date display format and that "in force" means `as_of_date >= in_force_from`.
- S19. AC3: add a statute guard case, "Section 43A of the IT Act", which must not match S43. Add Hindi patterns (धारा N, नियम N), since the benchmark has 20 Hindi cases.
- S20. Non-functional (spec.md:233-234): no baseline is measured and no AC tests the p95 of 8 s or the 300 ms budget. Note that `reasoning_engine.py:155` scans the whole table on every keyword query.
- S21. The `/v1/ask` audit log writes the raw query to a file (`api_service.py:198-203`). State redaction and retention for third-party queries.
- S22. intent.md:84: A2 `validate_by` says T3. Recall work is T4.
- S23. AC11's hash cannot exist until Q3 is answered. Mark AC11 as gated, and make `expected_status` nullable.
- S24. A workspace `ChangesFeed.jsx` already reads Supabase `regulatory_events`, with a mock fallback at lines 19-36. Say whether /updates replaces it.

## Design mode (/updates, /sources)

| # | Dimension | Score | Fix to raise it |
|---|---|---|---|
| 1 | Hierarchy | 5 | Say what leads each page: the newest development (date, authority, title) on /updates; a grouped list by authority on /sources |
| 2 | States | 4 | Only "empty registry" is designed. Add: entry registered but not fetched (no hash), undated entry, superseded entry, filter with zero results, invalid registry entry (fail the build) |
| 3 | Typography | 6 | Not stated. Reuse the provision-index list styles |
| 4 | Colour | 7 | Use system colours only. A superseded badge should be the neutral token, not red |
| 5 | Spacing | 7 | Inherit PublicShell tokens |
| 6 | Feedback | 5 | The "filterable by issuer" control has no states and no no-JS behaviour on a prerendered page |
| 7 | Copy | 4 | "No official documents fetched yet" exposes the pipeline. Suggested: "Official notifications, orders and rulings will be listed here as they are published. The Act and the Rules are at /act and /rules." Show authority names (Ministry of Electronics and IT), not codes (meity) |
| 8 | Accessibility | 5 | The filter needs a label and keyboard operation. External links need a visible "official site" cue |

The average is 5.4, below 8. The page design goes back before build. Mock it under the sd-design gate, since dpdpa.wiki has no DESIGN.md.

## Dropped (did not hold or could not be verified)

- The PR #9 live figure of 71% and the qwen2.5:3b numbers: not recorded in the repo. Not a spec defect.
- "The wiki calls no API at runtime" being wrong because of AskIntelligence: that is a workspace screen, and the sentence is about public pages.
- `validate_chain.py` "path not given": it exists at `scripts/validate_chain.py` and passes on this chain.
- The Vercel build possibly missing `../../sources`: Vercel includes files outside the root directory by default, and I could not see the project setting. It is noted under the plan's T6 for the Docker build only.
