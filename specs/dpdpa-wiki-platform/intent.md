# Intent: dpdpa.wiki as the connected DPDPA hub, with a shared grounded answer engine

**Status:** scope approved (Dilip, "Approve scope", 2026-12-22); revision 3; evals and D1–D4 approved (Dilip, "Approve both", 2026-12-22)
**Owner:** Dilip Sahu
**Date:** 2026-12-22

## Problem

dpdpa.wiki is live with 129 prerendered pages: the Act and the Rules in the gazette's
words, a 32-term glossary, a six-module course and, since v2 (PR #29, 22 Dec), a home page
that opens on five situations answered with whole sub-sections. Four gaps remain.

1. **Official developments are not public.** The site has no public page for what has
   changed: notifications, Board orders, court rulings. `sources/official.yaml` exists
   but holds no entries yet (the official-sources fetcher has not been run).
2. **Retrieval is the accuracy ceiling.** `reasoning_engine.py` asks Pinecone's control
   plane for the index host on every query and takes the top 5 vector hits. A keyword
   fallback (`keyword_ranker.py`) exists, but there is no exact match for "Section 8(6)"
   or "Rule 7". The offline real-corpus baseline is 44.7% provision recall
   (`evals/baselines/real_corpus_offline.json`, 17 of 64 cases pass); the live run on
   PR #9 reached 71%.
3. **The factory and the store disagree.** `publishing_agent.py` emits objects shaped by
   `knowledge_object_schema.json`; the store's contract is `stored_object_schema.json`,
   checked by `corpus_contract.py`. Factory output needs patching before it conforms.
4. **No benchmark to choose a small model.** `model_client.py` can call an open-weight
   model (`REASONING_PROVIDER=gpt-oss`, `GPT_OSS_BASE_URL`), and qwen2.5:3b was tried on
   the 64 golden cases (answered 70%, recall 57%), but there is no fixed benchmark that
   covers start-date traps, refusals and Hindi.

## Goals

### G1: Public updates and sources pages built from the law lane
`/updates` lists official developments and `/sources` lists the official documents the
site rests on, both prerendered and indexable, both read only from
`sources/official.yaml`. `/workspace/*` stays private.

### G2: Hybrid retrieval that finds the provision a question names
Retrieval caches the Pinecone host once per process, fuses vector, keyword and exact
Section/Rule matches, keeps to the law lane, and states each provision's start date
against the question's date.

### G3: Factory output matches the store contract
Objects the factory publishes pass `corpus_contract.py` as emitted.

### G4: A versioned answer API other SaralPrivacy sites can call
`POST /v1/ask` returns cited answers, start-date status and fail-closed refusals to
allowed consumers (dpdpa.wiki workspace, dpdpa.shiksha, saralprivacy.com).

### G5: A fixed benchmark and a bake-off to choose the reader model
A frozen 100-case benchmark compares candidate models on the same retrieved context, so
the SLM choice rests on numbers.

## Non-goals

### NG1: Fine-tuning on law text
Decided 25 Nov 2026: law comes from retrieval only; tuning is for voice and format, on
SaralPrivacy's own writing. This chain builds no training exporter. A voice-only tuning
chain may follow once the bake-off picks a model.

### NG2: A public Ask page
Model-written legal answers stay in `/workspace/ask` this cycle. Opening Ask to the public
is a separate decision for Dilip after the bake-off and the benchmark numbers.

### NG3: Publishing third-party commentary under its authors' names
The two-lanes rule (3 Oct 2026) keeps market and competitor material internal. Whether
law-firm notes, news and videos may appear on the public site, and in what form, is open
question Q1; until Dilip answers it, no third-party entry is shown.

### NG4: New topic pages that restate v2
v2's situations already answer questions with whole sub-sections. Topic pages with
plain-English answers wait for a separate chain with its own legal review.

### NG5: Reviewing all 511 staged answers
Unchanged from v2: answer titles show only once listed in `reviewed-questions.json`.

## Assumptions

### A1: The official-sources fetcher can fill `sources/official.yaml`
The registry is empty today. G1 needs at least the Act, the Rules and their notifications
fetched and hashed by `official_sources.py fetch`, run by Dilip.
- validate_by: T7: the registry pages build from a registry with entries

### A2: Fused retrieval finds the expected provisions in 85% of golden cases or more
Offline, the share of cases whose expected provisions are retrieved rises from 72.5% to
85% or more without a new model. (Offline provision recall cannot measure this: the mock
model cites one object, so it is kept only as a no-regress ratchet.)
- validate_by: T4: `python3 evals/runner.py --corpus real --offline` before and after

### A3: A 7–20B open-weight model can match the current API model on grounded answers
Given the same retrieved context and a JSON schema, a small model can match on citation
precision and refusals at lower cost.
- validate_by: T11: the bake-off scorecard across at least three models

### A4: Hindi and Hinglish questions retrieve the right provisions
The corpus is English; Hindi questions may miss in keyword and exact matching.
- validate_by: T9: the 20 Hindi and Hinglish benchmark cases, recall reported separately

## Success criterion

- Leading (within days of each task): the chain validator passes; `/updates` and
  `/sources` build; expected-in-retrieved moves from 72.5% to 85% or more; the benchmark
  runs offline on all 100 cases.
- Lagging (weeks): the bake-off scorecard names a model Dilip accepts for the reader, and
  at least one other SaralPrivacy site calls `/v1/ask` in production.
