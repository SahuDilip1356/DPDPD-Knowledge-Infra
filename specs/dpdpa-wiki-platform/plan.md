# Plan: dpdpa.wiki connected hub and shared grounded answer engine

**Status:** scope approved (Dilip, 2026-12-22); evals pending
**Spec:** ./spec.md
**Date:** 2026-12-22

## Architecture

- Backend (`deployments/dpdpa-backend/src/`): `factory/publishing_agent.py` (T1),
  `reasoning/reasoning_engine.py` with a new `reasoning/exact_match.py` and
  `reasoning/fusion.py` (T2–T4), `reasoning/guardrails.py` (T5), `api/api_service.py` (T7).
- Wiki (`deployments/dpdpa-wiki/`): `src/components/screens/Updates.jsx` and
  `Sources.jsx`, data read at build time from `../../sources/official.yaml` through
  `scripts/vite-content.mjs` (T6).
- Evals (`evals/`): `slm_benchmark.jsonl` and `slm_bakeoff.py` (T8, T9).

Order: T1 and T2 can start together. T3 needs T2. T4 needs T2. T5 needs T4. T7 needs T4 and
T5. T6 is independent; T6b needs T6. T8 needs T4; T9 needs T8. Live store writes, fetches and `--live`
model runs are Dilip's.

## Decisions

- No public Ask, no topic pages, no third-party lane, no training exporter (intent NG1–NG4).
- Act sections report "start date not yet verified" rather than a guessed date.

## Tasks

### T1: Factory output passes the store contract
- status: todo
- implements: AC1
- depends_on: none
- files: deployments/dpdpa-backend/src/factory/publishing_agent.py, deployments/dpdpa-backend/src/tests/test_publishing_contract.py
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-backend && python -m pytest -q src/tests/test_publishing_contract.py

### T2: Exact provision matching
- status: todo
- implements: AC3
- depends_on: none
- files: deployments/dpdpa-backend/src/reasoning/exact_match.py, deployments/dpdpa-backend/src/tests/test_exact_match.py
- risk: tier2
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-backend && python -m pytest -q src/tests/test_exact_match.py

### T3: Cache the Pinecone host
- status: todo
- implements: AC2
- depends_on: T2
- files: deployments/dpdpa-backend/src/reasoning/reasoning_engine.py, deployments/dpdpa-backend/src/tests/test_pinecone_host_cache.py
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-backend && python -m pytest -q src/tests/test_pinecone_host_cache.py

### T4: Fused law-lane retrieval
- status: todo
- implements: AC4, AC5, AC6
- depends_on: T2
- files: deployments/dpdpa-backend/src/reasoning/fusion.py, deployments/dpdpa-backend/src/reasoning/reasoning_engine.py, deployments/dpdpa-backend/src/tests/test_hybrid_retrieval.py, evals/baselines/real_corpus_offline.json
- risk: tier1
- size: M
- complexity: 7
- notes: the hard part is RRF weights that lift recall without crowding out refusals; tune
  on the 64 golden cases only and report the before/after baseline in the PR
- verify: cd deployments/dpdpa-backend && python -m pytest -q src/tests/test_hybrid_retrieval.py && cd ../.. && python3 evals/runner.py --corpus real --offline

### T5: Answer check flags terms the DPDP law does not use
- status: todo
- implements: AC7
- depends_on: T4
- files: deployments/dpdpa-backend/src/reasoning/guardrails.py, deployments/dpdpa-backend/src/tests/test_answer_terms.py
- risk: tier1
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-backend && python -m pytest -q src/tests/test_answer_terms.py

### T6: Public /updates page from the official registry
- status: todo
- implements: AC10
- depends_on: none
- files: deployments/dpdpa-wiki/src/components/screens/Updates.jsx, deployments/dpdpa-wiki/scripts/vite-content.mjs, deployments/dpdpa-wiki/src/App.jsx, deployments/dpdpa-wiki/src/lib/seo.js, deployments/dpdpa-wiki/tests/updates-page.test.js
- risk: tier2
- size: M
- complexity: 5
- notes: vite-content exposes the registry to the build; an empty registry renders the
  empty state, never sample rows
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/updates-page.test.js

### T6b: Public /sources page from the official registry
- status: todo
- implements: AC10
- depends_on: T6
- files: deployments/dpdpa-wiki/src/components/screens/Sources.jsx, deployments/dpdpa-wiki/src/App.jsx, deployments/dpdpa-wiki/src/lib/seo.js, deployments/dpdpa-wiki/tests/sources-page.test.js
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/sources-page.test.js

### T7: Versioned answer endpoint
- status: todo
- implements: AC8, AC9
- depends_on: T4, T5
- files: deployments/dpdpa-backend/src/api/api_service.py, deployments/dpdpa-backend/src/tests/test_v1_ask_api.py
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-backend && python -m pytest -q src/tests/test_v1_ask_api.py

### T8: Frozen 100-case benchmark
- status: todo
- implements: AC11
- depends_on: T4
- files: evals/slm_benchmark.jsonl, evals/slm_benchmark.sha256, evals/test_slm_benchmark.py
- risk: tier1
- size: M
- complexity: 6
- notes: the hard part is start-date and Hindi cases with unambiguous expected provisions;
  every case is checked against provisions.json, and Dilip approves the set (Q3) before
  the hash is committed
- verify: python -m pytest -q evals/test_slm_benchmark.py

### T9: Bake-off runner on identical context
- status: todo
- implements: AC12
- depends_on: T8
- files: evals/slm_bakeoff.py, evals/test_slm_bakeoff.py
- risk: tier2
- size: M
- complexity: 5
- verify: python3 evals/slm_bakeoff.py --dry-run && python -m pytest -q evals/test_slm_bakeoff.py
