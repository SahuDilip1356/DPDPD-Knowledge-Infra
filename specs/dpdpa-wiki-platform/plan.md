# Plan: dpdpa.wiki connected hub and shared grounded answer engine

**Status:** scope approved (Dilip, 2026-12-22); revision 3 after plan review and EGM review; evals and D1–D4 approved (Dilip, "Approve both", 2026-12-22)
**Spec:** ./spec.md
**Date:** 2026-12-22

## Architecture

- Backend (`deployments/dpdpa-backend/src/`):
  - `schemas/stored_row.py` (new): `to_stored_row()` (T1).
  - `reasoning/exact_match.py` (new, T2), `reasoning/fusion.py` and
    `reasoning/keyword_index.py` (new, T4).
  - `reasoning/reasoning_engine.py`: T3 (host cache), then T4 (lanes, filter), then T5
    (dates), one after another, never in parallel.
  - `reasoning/guardrails.py` (T6); `reasoning/tracer.py`, `api/v1.py` and
    `api/api_service.py` (T8).
- Wiki (`deployments/dpdpa-wiki/`): `scripts/vite-content.mjs` reads the registry; two
  screens; routes, sitemap and navigation (T7).
- Evals: `evals/real_corpus.py` gains `--min-expected-in-retrieved` (T4);
  `slm_benchmark.draft.jsonl` (T9), frozen in T10; `slm_bakeoff.py` with
  `bakeoff_models.yaml` (T11).

Order: T1, T2, T3, T6, T7 and T9 can start on day one. T4 needs T2 and T3. T5 needs T4.
T8 needs T5 and T6. T10 needs T9 and Dilip's Q3. T11 needs T4 and T10. T1 also needs
specs/official-sources T3 (corpus contract for registered sources) merged first.

## Decisions

- No public Ask, topic pages, third-party lane or training exporter (intent NG1–NG4).
- Revision 3 decisions D1–D4 are at the end of spec.md.
- Every backend task's verify runs the full backend suite; every wiki task's runs the full
  wiki suite.

## Tasks

### T1: Factory rows pass the store contract
- status: todo
- implements: AC1
- depends_on: none
- files: deployments/dpdpa-backend/src/schemas/stored_row.py, deployments/dpdpa-backend/src/factory/factory_orchestrator.py, deployments/dpdpa-backend/src/tests/fixtures/gazette_s8.json, deployments/dpdpa-backend/src/tests/test_publishing_contract.py
- risk: tier1
- size: M
- complexity: 6
- notes: the hard part is mapping factory fields onto the stored schema without inventing
  values; anything the factory cannot supply fails loudly. Blocked until
  specs/official-sources T3 is merged.
- verify: cd deployments/dpdpa-backend && python -m pytest -q

### T2: Exact provision matching
- status: done
- implements: AC3
- depends_on: none
- files: deployments/dpdpa-backend/src/reasoning/exact_match.py, deployments/dpdpa-backend/src/tests/test_exact_match.py
- risk: tier2
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-backend && python -m pytest -q

### T3: Cache the first successful Pinecone host lookup
- status: done
- implements: AC2
- depends_on: none
- files: deployments/dpdpa-backend/src/reasoning/reasoning_engine.py, deployments/dpdpa-backend/src/tests/test_pinecone_host_cache.py
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-backend && python -m pytest -q

### T4: Fused primary-law retrieval
- status: in-progress
- implements: AC4, AC5
- depends_on: T2, T3
- files: deployments/dpdpa-backend/src/reasoning/fusion.py, deployments/dpdpa-backend/src/reasoning/keyword_index.py, deployments/dpdpa-backend/src/reasoning/reasoning_engine.py, deployments/dpdpa-backend/src/tests/test_hybrid_retrieval.py, evals/real_corpus.py, evals/embeddings.py
- risk: tier1
- size: M
- complexity: 7
- notes: the hard part is keeping refusals while adding lanes. Standard RRF (k = 60, equal
  weights), exact hits first, the keyword relevance floor kept as the refusal gate; no
  tuning on the golden set. Signposts per D2 as revised on 2026-12-23. Write the new baseline only after the gated run passes, and
  give Dilip the live before/after command.
- verify: cd deployments/dpdpa-backend && python -m pytest -q && cd ../.. && python3 evals/runner.py --corpus real --offline --min-expected-in-retrieved 0.85

### T5: Start-date status in every context block
- status: todo
- implements: AC6
- depends_on: T4
- files: deployments/dpdpa-backend/src/reasoning/reasoning_engine.py, deployments/dpdpa-backend/src/api/api_service.py, deployments/dpdpa-backend/src/tests/test_start_dates.py
- risk: tier1
- size: S
- complexity: 5
- notes: thread `as_of_date` through `query()` and `retrieve_context()`; remove the `Date:`
  prompt line; `/health/ready` fails when a primary object lacks `body.provision`
- verify: cd deployments/dpdpa-backend && python -m pytest -q

### T6: Answer check flags terms the DPDP law does not use
- status: done
- implements: AC7
- depends_on: none
- files: deployments/dpdpa-backend/src/reasoning/guardrails.py, deployments/dpdpa-backend/src/tests/test_answer_terms.py
- risk: tier1
- size: S
- complexity: 4
- notes: reuse the asker's-own-words allowance from build_knowledge_objects.py and add a
  negation exception
- verify: cd deployments/dpdpa-backend && python -m pytest -q

### T7: Public registry pages (/updates, /sources)
- status: todo
- implements: AC10
- depends_on: none
- files: deployments/dpdpa-wiki/src/components/screens/Updates.jsx, deployments/dpdpa-wiki/src/components/screens/Sources.jsx, deployments/dpdpa-wiki/scripts/vite-content.mjs, deployments/dpdpa-wiki/src/components/marketing/PublicShell.jsx, deployments/dpdpa-wiki/tests/registry-pages.test.js
- risk: tier2
- size: M
- complexity: 6
- notes: the hard part is the switch from noindex and unlisted to listed when the first
  entry lands. `src/lib/seo.js`, `src/App.jsx` and `package.json` (pinned `yaml`) change by
  a line each within this task. A design pass (sd-design, read mode) runs before the PR;
  the states come from the spec's UX flow.
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run

### T8: Keyed /v1/ask endpoint
- status: todo
- implements: AC8, AC9
- depends_on: T5, T6
- files: deployments/dpdpa-backend/src/api/api_service.py, deployments/dpdpa-backend/src/api/v1.py, deployments/dpdpa-backend/src/reasoning/tracer.py, deployments/dpdpa-backend/src/tests/test_v1_ask_api.py
- risk: tier1
- size: M
- complexity: 6
- notes: the hard part is keys, quotas and the 503 body without changing
  `/knowledge/query`; sd-security reviews this task
- verify: cd deployments/dpdpa-backend && python -m pytest -q

### T9: Draft the 100-case benchmark
- status: todo
- implements: AC11
- depends_on: none
- files: evals/slm_benchmark.draft.jsonl, evals/test_slm_benchmark.py, .github/workflows/release-gate.yml
- risk: tier1
- size: M
- complexity: 6
- notes: the hard part is start-date and Hindi cases with unambiguous expected provisions;
  every case is checked against provisions.json; Dilip reviews the draft (Q3)
- verify: python -m pytest -q evals/test_slm_benchmark.py

### T10: Freeze the approved benchmark
- status: todo
- implements: AC11
- depends_on: T9
- files: evals/slm_benchmark.jsonl, evals/slm_benchmark.sha256
- risk: tier1
- size: S
- complexity: 2
- notes: only after Dilip approves the draft (Q3)
- verify: python -m pytest -q evals/test_slm_benchmark.py

### T11: Bake-off runner on identical context
- status: todo
- implements: AC12
- depends_on: T4, T10
- files: evals/slm_bakeoff.py, evals/bakeoff_models.yaml, deployments/dpdpa-backend/src/reasoning/model_client.py, evals/test_slm_bakeoff.py, .github/workflows/release-gate.yml
- risk: tier2
- size: M
- complexity: 6
- notes: the hard part is a `ModelSpec` argument for `ModelClient` that leaves today's
  default path unchanged; live runs go through `MeteredModelClient`
- verify: python3 evals/slm_bakeoff.py --dry-run && python -m pytest -q evals/test_slm_bakeoff.py && cd deployments/dpdpa-backend && python -m pytest -q
