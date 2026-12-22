# Spec: dpdpa.wiki connected hub and shared grounded answer engine

**Status:** scope approved (Dilip, 2026-12-22); evals pending
**Intent:** ./intent.md
**Date:** 2026-12-22

## Behavior

1. **Public updates and sources.** Two prerendered public pages read `sources/official.yaml`:
   `/updates` (official developments, newest first) and `/sources` (every official
   document, with its issuer, date and hash). An empty registry renders an honest empty
   state, never sample data.
2. **Hybrid retrieval.** `retrieve_context()` resolves the Pinecone host once per process,
   runs vector, keyword and exact Section/Rule matching, fuses them with Reciprocal Rank
   Fusion (RRF) and keeps only law-lane objects (layers 1–3).
3. **Start dates in every context block.** Each retrieved provision tells the model its
   start date and whether it is in force on the question's `as_of_date`.
4. **One store contract.** The factory's publishing step emits objects that pass
   `corpus_contract.py` without patching.
5. **`POST /v1/ask`.** A versioned endpoint for allowed consumers, returning the existing
   query result plus `as_of_date`, start-date status per citation and a `trace_id`.
6. **Benchmark and bake-off.** A frozen 100-case benchmark and a runner that scores
   several models on the same retrieved context, offline in CI and live only when Dilip
   runs it.

## UX flow

Current: a reader has no public page for what has changed; official documents are visible
only through provision pages' source lines.

Desired:
- Reader opens `/updates` → sees each development with date, issuer and a link to the
  official copy → opens the provision pages it affects.
- Reader opens `/sources` → sees every official document the site rests on, filterable by
  issuer → follows the official URL.

## Contracts

### `sources/official.yaml` (exists; owned by specs/official-sources)
Read only. This chain adds no fields. Entries are written by
`official_sources.py fetch` alone.

### Retrieval context block (internal)

```json
{
  "urn": "urn:ki:in:dpdp:act:2023:s8",
  "label": "S8",
  "text": "<verbatim>",
  "in_force_from": null,
  "status_on_as_of": "start date not yet verified",
  "layer": 1,
  "match": ["vector", "exact"]
}
```

`status_on_as_of` is one of "in force", "applies from <date>", "start date not yet
verified". The last is used for every Act section until official start dates are in the
registry; it never guesses.

### `POST /v1/ask`

Request:

```json
{
  "query": "What must we do after a personal data breach?",
  "language": "en",
  "as_of_date": "2026-12-22",
  "consumer": "wiki-workspace"
}
```

`consumer` is one of `wiki-workspace`, `shiksha`, `saralprivacy`. The CORS allow-list
matches it. `as_of_date` defaults to today in India.

Response: the existing `QueryResponse` of `/knowledge/query`, plus

```json
{
  "api_version": "1",
  "as_of_date": "2026-12-22",
  "citations": [{ "urn": "…", "label": "R7", "in_force_from": "2027-05-13", "status_on_as_of": "applies from 13 May 2027" }],
  "trace_id": "…"
}
```

Errors: model outage → HTTP 503 with `{"error": "model_unavailable"}`; too little
evidence → HTTP 200 with `grounded: false` and the refusal text; unknown consumer → 403.

### `evals/slm_benchmark.jsonl`

One case per line: `id`, `category` (`core` 30, `start_date` 20, `refusal` 20, `hindi` 20,
`synthesis` 10), `question`, `as_of_date`, `expected_provisions` (labels),
`expected_status` (for start-date cases), `should_refuse` (bool). Frozen: a change needs a
new file version and Dilip's yes.

## System context

The wiki is a static site prerendered from `provisions.json` and committed data; it calls
no API at runtime. The backend (FastAPI, `deployments/dpdpa-backend/`) holds the store
(Supabase), the vector index (Pinecone) and the reasoning engine, and serves the workspace's
Ask. This chain adds two static pages to the wiki and changes only the backend's retrieval,
publishing contract and API surface. The law lane alone feeds retrieval; the market lane
stays gitignored and is never indexed.

## Alternatives considered

- **Public Ask now.** Rejected for this cycle (intent NG2): the reader model is not yet
  chosen and offline recall is 44.7%.
- **Topic pages with written plain-English answers.** Deferred (NG4): v2's situations
  cover the question-first need with no new legal prose.
- **Third-party commentary lane with our own abstracts.** Deferred to Q1: summarising
  other people's legal views puts words in their mouths and needs the legal gate and the
  two-lanes decision first.
- **LoRA on reviewed law Q&A.** Rejected (NG1, 25 Nov decision).
- **Pure keyword search instead of hybrid.** Rejected: the existing fallback alone reached
  44.7%; exact Section/Rule matching and fusion address the misses it shows.

## Risks & mitigations

- **A wrong start date shown as fact.** Mitigation: `status_on_as_of` comes only from
  `in_force_from` in the law file; Act sections say "not yet verified" until the registry
  holds their notification.
- **Exact matching pulls the wrong provision ("Section 8" of another Act).** Mitigation:
  exact match applies only to labels in `provisions.json` and only when the query names
  this Act or Rules, or no other statute.
- **Benchmark leaks into tuning.** Mitigation: no training exporter in this chain;
  benchmark questions are tagged and excluded by id from any future dataset.
- **Live runs cost money.** Mitigation: CI runs offline; `--live` needs a cost cap flag and
  is Dilip's to run.
- **The API is called by someone it should not serve.** Mitigation: consumer allow-list,
  CORS, and the existing rate limit on `/knowledge/query`.

## Boundaries

- Always: run tests offline with fixtures; keep the law lane the only retrieval source;
  run `validate_chain.py` before finishing a task.
- Ask first: any live store write (`conform`, `quarantine`, fetch), any `--live` model run,
  any new public route beyond `/updates` and `/sources`, any change to the benchmark file.
- Never: index or display market-lane data; tune a model on law text; show a start date
  the law file or registry does not hold.

## Acceptance criteria

### AC1: Factory output passes the store contract
- traces: G3
- given: a knowledge object produced by `publishing_agent.py` from a fixture
- when: `corpus_contract.py` checks it
- then: it passes with zero violations, including item-level `chunk_sha256` and
  `source_credibility`

### AC2: The Pinecone host is resolved once per process
- traces: G2
- given: a running engine
- when: it answers two queries
- then: the control-plane host lookup is made once, and a lookup failure on the first
  query is retried on the next rather than cached

### AC3: A question that names a provision retrieves it
- traces: G2
- given: questions naming "Section 8(6)", "sec 8", "Rule 7", "R7", "rule 7(2)"
- when: `retrieve_context()` runs offline
- then: the named provision is in the top 3, with `match` including "exact"; a question
  naming another statute's section does not exact-match

### AC4: Fusion lifts offline recall
- traces: G2
- given: the 64 golden cases
- when: `python3 evals/runner.py --corpus real --offline` runs
- then: provision recall is at least 85% (baseline 44.7%) and refused-when-unsupported does
  not fall below the baseline 50%

### AC5: Only the law lane is retrieved
- traces: G2
- given: a fixture store holding a layer-4 object that matches the query best
- when: retrieval runs
- then: the layer-4 object is not returned

### AC6: Every context block states its start-date status
- traces: G2
- given: retrieved S8, R7 and R1 with `as_of_date` 2026-12-22
- when: the grounded prompt is built
- then: R7 reads "applies from 13 May 2027", R1 reads "in force", S8 reads "start date not
  yet verified"

### AC7: The answer check flags imported and conflated terms
- traces: G2
- given: model answers containing "DSAR", "legitimate interest", or a 6-hour deadline
  attributed to the DPDP Rules
- when: the output check in `guardrails.py` runs
- then: each is flagged with the offending phrase, and the answer is not marked grounded

### AC8: `/v1/ask` returns the versioned contract
- traces: G4
- given: an allowed consumer
- when: it posts a question
- then: the response carries `api_version` "1", `as_of_date`, per-citation status and
  `trace_id`; citations hold law-lane URNs only

### AC9: `/v1/ask` fails closed
- traces: G4
- given: a model outage, too little evidence, or an unknown consumer
- when: each request is made
- then: 503 `model_unavailable`, 200 with `grounded: false`, and 403, respectively

### AC10: `/updates` and `/sources` are public and honest
- traces: G1
- given: `sources/official.yaml` with entries, and separately with none
- when: `npm run build` runs
- then: both routes prerender, appear in `sitemap.xml` and the public navigation, show
  issuer, date and official link per entry, and with an empty registry show "No official
  documents fetched yet" with no sample rows; `/workspace/*` stays noindex and out of the
  sitemap

### AC11: The benchmark is complete and frozen
- traces: G5
- given: `evals/slm_benchmark.jsonl`
- when: its test runs
- then: it holds 100 valid cases in the stated category counts, every expected provision
  exists in `provisions.json`, and its hash matches the committed hash

### AC12: The bake-off scores models on identical context
- traces: G5
- given: at least three model entries
- when: `python3 evals/slm_bakeoff.py --dry-run` runs
- then: every model gets byte-identical context per case, and a Markdown and JSON
  scorecard reports recall, precision, refusal accuracy, start-date accuracy, Hindi
  recall, p95 latency and estimated cost per 1,000 queries

## Non-functional

- `/v1/ask` p95 at most 8 s with the current API model; retrieval adds at most 300 ms over
  today.
- Bake-off `--live` refuses to start without `--max-cost-usd`.

## Out of scope

Public Ask, topic pages, third-party commentary, model tuning, user accounts.

## Open questions

- Q1 (Dilip): may third-party commentary (law firms, news, video) appear on the public site
  at all, and if so as title, publisher, date and link only? Until answered, none is shown.
- Q2 (Dilip): run `official_sources.py fetch` so `/updates` and `/sources` have entries.
- Q3 (Dilip): approve the 100 benchmark questions before they are frozen.
- Q4 (Dilip): which models enter the bake-off (proposed: current API model, qwen2.5:7b,
  qwen3:8b, gpt-oss-20b). Local downloads need his yes.
