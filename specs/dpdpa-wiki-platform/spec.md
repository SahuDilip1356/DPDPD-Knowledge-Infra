# Spec: dpdpa.wiki connected hub and shared grounded answer engine

**Status:** scope approved (Dilip, 2026-12-22); revision 3 after plan review and EGM review; evals and D1–D4 approved (Dilip, "Approve both", 2026-12-22)
**Intent:** ./intent.md
**Date:** 2026-12-22

## Behavior

1. **Public updates and sources.** Two prerendered pages read `sources/official.yaml`:
   `/updates` (dated documents of kind notification, direction, order, circular or
   judgment, newest first) and `/sources` (every entry, grouped by authority). While the
   registry is empty, both pages build but stay noindex and out of the sitemap and the
   public navigation; the first entry switches them on at the next build.
2. **Law-lane retrieval with exact matching.** `retrieve_context()` keeps only stored
   objects whose `source_credibility` is `primary`; objects missing the field are
   dropped. It runs four lanes and fuses them with standard Reciprocal Rank Fusion (k =
   60, equal weights), exact hits ranked first, and returns up to 10 provisions: vector,
   keyword and exact provision over the law, and **signposts**. A signpost is a stored
   answer marked `primary-derived` that matches the question; the engine reads only
   which provisions it cites and ranks those. Its words are never returned, shown to the
   model or cited. Each lane keeps its own cut: the keyword relevance floor for the
   keyword and signpost lanes, 0.35 for vectors. A question is refused only when every
   lane is empty (Dilip, 2026-12-23). An object counts as Section 8 only if its URN is
   Section 8's. A store that cannot be read, with no earlier copy held, gives 503, not a
   refusal; so does a failed vector search when no other lane found anything.
3. **Start dates in every context block.** `query()` takes `as_of_date` (default: today in
   India) and passes it to the prompt. Each block states the provision's status on that
   date, read from the stored object's `body.in_force_from`. The current `Date:` line,
   which prints the Act's 2023 date for every section, is removed.
4. **One store contract.** A `to_stored_row()` mapper turns factory output into a row that
   passes `corpus_contract.py`, tested on a gazette-only fixture.
5. **`POST /v1/ask`.** A versioned endpoint for named consumers, each with its own API key
   and daily quota, returning a v1 response model.
6. **Benchmark and bake-off.** A 100-case benchmark, drafted from day one and frozen after
   Dilip approves it, and a runner that scores configured models on identical context.

## UX flow

Current: no public page lists official developments; the workspace has `ChangesFeed.jsx`.

Desired:
- Reader opens `/updates` → sees each dated document: title, authority name in words
  (e.g. "Ministry of Electronics and IT"), date issued, kind, and a link to the official
  copy. A superseded entry is shown greyed with "replaced by" and a link to its
  replacement. An entry with no date sits at the end under "Date not printed".
- Reader opens `/sources` → sees every document grouped by authority, each with its
  status (active or superseded) and whether its copy has been hashed ("verified copy on
  file" or "not yet verified"). With scripts on, a labelled authority filter narrows the
  list; with scripts off, all groups show. A filter with no results says "No documents
  from this authority yet".
- `ChangesFeed.jsx` in the workspace stays as is this cycle.

## Contracts

### `sources/official.yaml` (owned by specs/official-sources)
Read only. Fields used: `id`, `authority`, `kind`, `title`, `issued_on` (optional),
`url`, `status`, `superseded_by`, `sha256` (null until fetched). Entries are written by
Dilip; `official_sources.py fetch` fills hashes. The wiki reads the file at build time;
`OFFICIAL_REGISTRY_PATH` overrides the path for tests.

### Retrieval context block (internal)

```json
{
  "urn": "urn:ki:in:dpdp:act:2023:s8",
  "label": "S8",
  "text": "<verbatim>",
  "in_force_from": null,
  "status_on_as_of": "start date not yet verified",
  "match": ["vector", "exact"]
}
```

`label` and `in_force_from` come from the stored object's `body.provision` and
`body.in_force_from`. `status_on_as_of`: `in_force_from` ≤ `as_of_date` (both ISO dates,
compared as dates in India) → "in force"; later → "applies from <D Month YYYY>"; null →
"start date not yet verified". `/health/ready` fails if any primary object lacks
`body.provision`.

### Exact provision matching
Recognises "Section 8(6)", "sec 8", "s. 8", "Rule 7", "R7", "rule 7(2)", and Hindi
"धारा 8" and "नियम 7". Matches only labels that exist in the store, and not when the
query names another statute ("IT Act", "Section 43A", "CERT-In").

### `POST /v1/ask`

Headers: `X-Consumer-Key: <key>`. Keys and quotas come from `V1_CONSUMER_KEYS`
(`name:key:daily_quota`, comma-separated), checked with `secrets.compare_digest` as
`require_admin` does. No key configured → 503 "v1 not configured"; bad key → 401.
Origins `https://dpdpa.shiksha` and `https://saralprivacy.com` are added to the CORS list.

Request:

```json
{ "query": "What must we do after a personal data breach?", "language": "en", "as_of_date": "2026-12-22" }
```

Response model `V1AskResponse`:

```json
{
  "api_version": "1",
  "query": "…",
  "answer": "…",
  "grounded": true,
  "as_of_date": "2026-12-22",
  "sources": [{ "urn": "…", "label": "R7", "in_force_from": "2027-05-13", "status_on_as_of": "applies from 13 May 2027" }],
  "trace_id": "…"
}
```

`sources` replaces `/knowledge/query`'s `citations` field name to avoid the collision;
`/knowledge/query` is unchanged. `trace_id` comes from the existing `TraceContext`.
Errors: model outage → 503 `{"error": "model_unavailable"}`; quota spent → 429; too
little evidence → 200 with `grounded: false`. Queries are logged without the query text
beyond its first 80 characters, kept 30 days.

### `evals/slm_benchmark.jsonl`

Per line: `id`, `category` (`core` 30, `start_date` 20, `refusal` 20, `hindi` 20,
`synthesis` 10), `question`, `as_of_date`, `expected_provisions` (labels),
`expected_status` (null unless `start_date`), `should_refuse`. Drafted as
`slm_benchmark.draft.jsonl`; frozen to `slm_benchmark.jsonl` with its sha256 only after
Dilip approves (Q3).

### Bake-off models config `evals/bakeoff_models.yaml`
Per entry: `name`, `provider` (`gemini`, `openai`, `gpt-oss`), `model`, `base_url`
(optional), `price_in`, `price_out` (USD per million tokens). `ModelClient` gains an
optional `ModelSpec` argument; with none it behaves as today. Live runs go through
`MeteredModelClient` and stop at `--max-cost-usd`.

## System context

The wiki is a static site prerendered from `provisions.json` and committed data; its
public pages call no API at runtime (the workspace's Ask does). The backend (FastAPI)
holds the store (Supabase), the vector index (Pinecone) and the reasoning engine. Stored
law objects carry `source_credibility: primary`; the 511 model-drafted answers carry
`primary-derived` and act only as signposts (D2). They do not
count as the law lane (two-lanes rule, 3 Oct 2026). The backend image does not contain
`provisions.json`, so the backend reads provision labels and start dates from the stored
objects.

## Alternatives considered

- **Public Ask now.** Rejected for this cycle (intent NG2).
- **A "layer" field on stored objects.** Rejected: no such field exists; `source_credibility`
  already marks primary law and is required by the store contract.
- **Tuned RRF weights.** Rejected: tuning on the 64 cases it is scored on overfits.
  Standard RRF with exact hits first.
- **CORS-only consumer check.** Rejected: CORS does not bind server-to-server calls; keys do.
- **Pure keyword search.** Rejected: the offline baseline shows it misses expected
  provisions in 27.5% of cases.

## Risks & mitigations

- **Answer objects dropped from retrieval lower live answer rates.** Mitigation: T4 reports
  the live before and after (Dilip runs it); if answered-when-supported falls, Dilip decides
  whether reviewed answers may join the law lane.
- **A wrong start date shown as fact.** Mitigation: dates only from `body.in_force_from`;
  null shows "not yet verified".
- **Exact matching on another statute's section.** Mitigation: the statute guard and its tests.
- **Leaked consumer key.** Mitigation: one key per consumer, rotatable by env var, with a quota.
- **Empty public pages indexed.** Mitigation: noindex and out of the sitemap until the
  registry has an entry.
- **Benchmark leaks into tuning.** Mitigation: no training exporter in this chain; ids tagged.

## Boundaries

- Always: tests offline with fixtures; law lane only in retrieval; full backend pytest and
  wiki `npx vitest run` before a task is done; `validate_chain.py` before finishing.
- Ask first: live store writes, registry entries, `fetch`, `--live` runs, model downloads,
  benchmark freezing, any public route beyond `/updates` and `/sources`.
- Never: index or show market-lane data; tune on law text; show a date the store or registry
  does not hold.

## Acceptance criteria

### AC1: Factory output passes the store contract
- traces: G3
- given: the gazette-only fixture run through the factory and `to_stored_row()`
- when: `corpus_contract.py` checks the row
- then: zero violations, with `chunk_sha256` and `source_credibility` on every evidence item;
  a row missing either fails with the field named

### AC2: The first successful host lookup is cached
- traces: G2
- given: a running engine
- when: it answers two queries, and separately when the first lookup fails
- then: one control-plane lookup for two successful queries; after a failure the next query
  looks up again

### AC3: Exact provision matching
- traces: G2
- given: the query forms in the contract, plus "Section 43A of the IT Act" and "CERT-In 6 hours"
- when: retrieval runs offline
- then: each DPDP form puts its provision in the top 3 with `match` containing "exact"; the
  other-statute queries exact-match nothing

### AC4: Fusion finds the expected provisions
- traces: G2
- given: the 64 golden cases and saved embeddings of the provisions and questions, so the
  vector lane runs offline
- when: `python3 evals/runner.py --corpus real --offline --min-expected-in-retrieved 0.85` runs
- then: it exits 0 only if expected-in-retrieved is at least 0.85 (0.725 before T4), every
  returned object is primary law, and both invariants hold; the baseline file is rewritten
  only after that run passes. Refusals are checked live, because related law is always
  retrieved and the model has to decline

### AC5: Only primary law is retrieved
- traces: G2
- given: a fixture store whose best match is an object without `source_credibility: primary`,
  and one with the field missing
- when: retrieval runs
- then: neither is returned; an answer marked `primary-derived` is not returned either, and
  only the provisions it cites can be

### AC6: Every context block states its start-date status
- traces: G2
- given: stored S8, R7 and R1 objects and `as_of_date` 2026-12-22
- when: the prompt is built
- then: R7 "applies from 13 May 2027", R1 "in force", S8 "start date not yet verified"; the
  prompt has no `Date:` line

### AC7: The answer check flags terms the DPDP law does not use
- traces: G2
- given: answers using "DSAR", "legitimate interest", or a 6-hour deadline attributed to the
  DPDP Rules; an answer saying "there is no legitimate interest ground"; a query that itself
  says "DSAR"
- when: the output check runs
- then: the first three are flagged with the phrase and not marked grounded; the negation and
  the asker's own term are not flagged

### AC8: `/v1/ask` returns the v1 contract to a keyed consumer
- traces: G4
- given: a valid consumer key
- when: it posts a question
- then: a `V1AskResponse` with law-lane `sources`, `as_of_date` and `trace_id`

### AC9: `/v1/ask` fails closed
- traces: G4
- given: no keys configured; a bad key; a spent quota; a model outage; too little evidence
- when: each request is made
- then: 503, 401, 429, 503 `model_unavailable`, and 200 `grounded: false`

### AC10: `/updates` and `/sources` follow the registry
- traces: G1
- given: a fixture registry (via `OFFICIAL_REGISTRY_PATH`) with an active, a superseded, an
  undated and an unhashed entry; and the real empty registry
- when: `npm run build` runs for each
- then: with entries, both pages prerender with authority names in words, dates, kinds,
  official links, superseded and unverified states, and appear in the sitemap and public
  navigation; empty, both carry noindex, are absent from the sitemap and navigation, and say
  "No official documents are listed yet"; `/workspace/*` stays noindex

### AC11: The benchmark is complete, and frozen once approved
- traces: G5
- given: the draft file, and after Q3 the frozen file
- when: its test runs
- then: 100 valid cases in the stated counts, every expected provision exists in
  `provisions.json`, `expected_status` set exactly for start-date cases; after freezing, the
  sha256 matches

### AC12: The bake-off scores models on identical context
- traces: G5
- given: at least three entries in `bakeoff_models.yaml`
- when: `python3 evals/slm_bakeoff.py --dry-run` runs
- then: every model gets byte-identical context per case, the scorecards report the
  listed metrics with latency and cost marked as estimates, and `--live` without
  `--max-cost-usd` exits non-zero

## Non-functional

- Retrieval adds at most 300 ms median over today on the offline fixture (measured in T4).
- The keyword lane stops scanning the whole store per query: it reads a cached
  in-process index of primary objects, refreshed every 10 minutes.

## Out of scope

Public Ask, topic pages, third-party commentary, model tuning, user accounts, retiring
`ChangesFeed.jsx`.

## Open questions

- Q1 (Dilip): may third-party commentary appear on the public site at all? None is shown
  until answered.
- Q2 (Dilip): write the first registry entries, then run `official_sources.py fetch`.
- Q3 (Dilip): approve the 100 benchmark questions before they are frozen.
- Q4 (Dilip): which models enter the bake-off; local downloads need his yes.

## Decisions taken in revision 3 (approved by Dilip, 2026-12-22)

- D1: AC4 measures expected-in-retrieved, not provision recall: the offline mock cites one
  URN, so provision recall cannot pass 91% offline whatever retrieval does.
- D2: The 511 answers are not law lane (two-lanes rule); retrieval returns primary law only.
  Revised 2026-12-23 (Dilip, "Approve both"): an answer may point to the provisions it
  cites (signpost). Measured on the 64 golden cases, top 10: 0.73 to 0.75 without signposts,
  0.88 to 0.89 with them. The golden cases come from the same answers, so this flatters
  signposts; the 100-case benchmark is the fairer test.
- D3: `/v1/ask` uses one API key per consumer with a quota, not CORS alone.
- D4: Empty `/updates` and `/sources` stay noindex and unlisted until the registry has an entry.
