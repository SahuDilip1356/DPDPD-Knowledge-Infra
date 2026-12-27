# Evals: dpdpa.wiki connected hub and shared grounded answer engine

**Status:** approved by Dilip ("Approve both", 2026-12-22), revision 3. Each is pass or fail; at least one per acceptance criterion.
Backend commands run from `deployments/dpdpa-backend`, wiki commands from `deployments/dpdpa-wiki`, eval commands from the repo root. All run offline unless marked live.

| ID | Checks | Pass when | How |
|---|---|---|---|
| E1 | AC1 | The gazette-only fixture, through the factory and `to_stored_row()`, gives a row `corpus_contract.py` accepts with zero violations; a row missing `chunk_sha256` or `source_credibility` fails naming the field | `pytest -q src/tests/test_publishing_contract.py` |
| E2 | AC2 | Two successful queries make one host lookup; after a failed lookup the next query looks up again | `pytest -q src/tests/test_pinecone_host_cache.py` with a counting mock |
| E3 | AC3 | "Section 8(6)", "sec 8", "s. 8", "Rule 7", "R7", "rule 7(2)", "धारा 8", "नियम 7" each put the provision in the top 3 with `match` containing "exact"; "Section 43A of the IT Act" and "CERT-In 6 hours" exact-match nothing | `pytest -q src/tests/test_exact_match.py src/tests/test_hybrid_retrieval.py` |
| E4 | AC4 | On the 64 golden cases, with all lanes and saved embeddings: expected-in-retrieved ≥ 0.85, every returned object is primary law, and both invariants hold; the runner exits non-zero otherwise; the baseline file changes only in the same commit as a passing run. Refusals are checked live, not offline (revised by Dilip, "Approve both", 2026-12-23) | `python3 evals/runner.py --corpus real --offline --min-expected-in-retrieved 0.85`; live, run by Dilip: the same with `--live` and `--min-refused` |
| E5 | AC5 | A fixture store's best match without `source_credibility: primary`, one missing the field, and a `primary-derived` answer are all absent from the results; the answer's cited provision is present with `match` containing "signpost"; an object with any other marking is never a signpost | `pytest -q src/tests/test_hybrid_retrieval.py` |
| E6 | AC6 | With `as_of_date` 2026-12-22: R7 "applies from 13 May 2027", R1 "in force", S8 "start date not yet verified"; no `Date:` line in the prompt; `/health/ready` fails on a primary object without `body.provision` | `pytest -q src/tests/test_start_dates.py` |
| E7 | AC7 | "DSAR", "legitimate interest" and a 6-hour deadline attributed to the DPDP Rules are each flagged with the phrase and the answer is not grounded; "there is no legitimate interest ground" and a query that itself says "DSAR" are not flagged | `pytest -q src/tests/test_answer_terms.py` |
| E8 | AC8 | A valid key gets `api_version` "1", law-lane `sources`, `as_of_date` and `trace_id`; `/knowledge/query`'s response is unchanged | `pytest -q src/tests/test_v1_ask_api.py` |
| E9 | AC9 | No keys configured → 503; bad key → 401; spent quota → 429; model outage → 503 `{"error": "model_unavailable"}`; too little evidence → 200 `grounded: false`; stored query text is at most 80 characters | `pytest -q src/tests/test_v1_ask_api.py` |
| E10 | AC10 | With a fixture registry (active, superseded, undated, unhashed entries): both pages prerender with authority names in words, dates, kinds, official links and the superseded and "not yet verified" states, and are in the sitemap and public navigation. With the real empty registry: both are noindex, absent from sitemap and navigation, and say "No official documents are listed yet". `/workspace/*` stays noindex; the full suite passes | `OFFICIAL_REGISTRY_PATH=tests/fixtures/registry.yaml npm run build && npx vitest run`, then `npm run build && npx vitest run` |
| E11 | AC11 | The draft has exactly 100 cases (30, 20, 20, 20, 10); every expected provision exists in `provisions.json`; `expected_status` is set exactly on start-date cases; after T10, the sha256 matches | `pytest -q evals/test_slm_benchmark.py` |
| E12 | AC12 | Dry run with three models: identical context hashes per case; Markdown and JSON scorecards with recall, precision, refusal accuracy, start-date accuracy, Hindi recall, p95 latency and cost per 1,000 queries, the last two marked as estimates; `--live` without `--max-cost-usd` exits non-zero | `python3 evals/slm_bakeoff.py --dry-run && pytest -q evals/test_slm_bakeoff.py` |
| E13 | NF | Retrieval adds at most 300 ms median over the pre-T4 engine on the offline fixture (20 runs) | `pytest -q src/tests/test_hybrid_retrieval.py -k latency` |
| E14 | all | Chain validator passes; full backend pytest and full wiki vitest pass on every task | `validate_chain.py specs/dpdpa-wiki-platform`, `python -m pytest -q`, `npx vitest run` |

## Not covered

- Live answer rate and recall after T4 (needs Pinecone and a model): Dilip runs `--live`.
- The live bake-off: Dilip runs it after Q3 and Q4.
- The registry pages with real entries: after Q2.
