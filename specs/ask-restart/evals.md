# Restarting Ask: evals

**Notice 1.1 approved by Dilip on 27 December 2026, with one added sentence naming Railway and OpenAI under "Who else receives it". Dilip approved the evals, the other decisions below and the E11 pass mark on 28 December 2026.** This does not cover pushing, merging, deploying or starting the paid live test. Branch: `fix/ask-restart-prep`.

**Risk tier: High.** The change covers personal data, a privacy notice and the hosted answer service.

## Why

The Railway back end has been off since September 2026. Before it returns, four things had to change:

- Ask showed prepared answers marked "grounded" while the back end was off.
- The privacy notice did not mention Ask, which logs questions and sends them to an AI provider.
- The question log had no time limit.
- The container ran Python 3.9, while the tests run on 3.12.

## Decisions the approval covers

1. The notice wording in `deployments/dpdpa-wiki/src/data/privacyNotice.js`, version 1.1. **Approved 27 December 2026.**
2. Questions are kept for up to 30 days, then deleted by an hourly job in the back end.
3. The basis stated for Ask is consent, given by sending a question after reading the note at the box. So a question from the Today screen or a link now fills the box and waits; before, it was sent on arrival.
4. OpenAI is the only AI provider, and Pinecone stays off. Turning on either another provider or Pinecone means a new notice version first.
5. The notice says what Railway and OpenAI keep, and that we can't delete OpenAI's copy.
6. Ask searches by meaning inside our own server. The law's 75 vectors ship with the code, and each question is turned into a vector by OpenAI, which already receives it. Offline, on the 60 questions with a known answer, this finds 91.4% of the expected law; word search alone finds 76.7%, under the 85% floor. Dilip chose this over Pinecone on 27 December 2026.
7. The unused text comparison page (`/api/v1/diff`) is deleted: it had no limit, and one request could hold up the server for seconds.

## Legal claims ledger

The new text cites no section and states no date or penalty.

| Claim | Source | Verdict |
|---|---|---|
| Consent is given by sending a question after reading the note | Same basis and form as version 1.0, Act s.5(1) and s.6(1) | hedge: Dilip decides |
| Our copy of a question is deleted within 30 days | Our own promise, held by `test_question_log.py` | pass |
| Railway keeps the IP address in request logs for up to 30 days | Railway docs, Logs, read 27 December 2026: Hobby 7 days, Pro 30, Enterprise up to 90 | hedge: true unless the plan is Enterprise |
| OpenAI keeps a copy for up to 30 days, or longer if the law or safety requires it | OpenAI docs, Your data, read 27 December 2026 | pass |
| Our server holds the IP address for about a day | `forget_idle` in `api_service.py`, run hourly | pass |
| The IP address is not saved with the question | `log_search_query` in `api_service.py` | pass |
| OpenAI and Railway may process the data outside India | Neither region is confirmed, so the notice says "may" | hedge |

## Evals

| # | Check | How it is run |
|---|---|---|
| E1 | With the back end off, every reply is marked as a sample and never as grounded | `tests/ask.test.js`, and a browser check |
| E2 | A question from the Today screen or a link fills the box and sends nothing until the reader sends it; it then gets a live answer | `tests/ask.test.js`, and a browser check that counts requests to a local stand-in |
| E3 | The notice names the question, IP address, Railway, OpenAI, "outside India", 30 days and consent; the note sits at the Ask box | `tests/ask.test.js` |
| E4 | Logged questions are gone before 30 days, at start-up and while the server stays up; one can be found by day and deleted on request | `src/tests/test_question_log.py` |
| E5 | The back end starts and passes its tests on Python 3.12 | pytest and uvicorn |
| E6 | Site build, citation gate and all existing tests stay green | `npm run build && npx vitest run` |
| E7 | On a new Railway address, `/health/ready` says `READY`, `live` and `meaning_search: true`; after one question it also says `law_with_vectors: 75 of 75` | after deploy |
| E8 | Ten known questions each cite the right section, and an off-topic question is refused | after deploy |
| E9 | The 11th question in a minute is blocked, even with a faked `X-Forwarded-For` header. **Must pass before the site points at the new address** | after deploy |
| E10 | Admin pages refuse a missing or wrong key | after deploy |
| E11 | The live answer test, at a cost of $1 or less, meets the pass mark: every citation is real, at least 85% of the expected law is found, and all 4 unsupported questions are declined. Report how many of the other 60 it answers; that number has no pass mark | `python evals/runner.py --corpus real --live --max-cost-usd 1 --min-expected-in-retrieved 0.85 --min-refused 1.0` |
| E12 | `subscribers` still holds 0 rows, or everyone on it has been emailed about version 1.1 | read-only count before merge |
| E13 | An oversized body gets 413, an idle address is forgotten after a day, and a non-ASCII admin key gets 401 | `src/tests/test_hardening.py` |
| E14 | The OpenAI project for Ask has a hard spending limit switched on | Dilip checks in OpenAI before the switch |
| E15 | Ask finds at least 85% of the expected law with the search it runs live, and fails that floor if search by meaning is lost | `python evals/runner.py --corpus real --offline --runs 1 --min-expected-in-retrieved 0.85` and `evals/test_real_corpus.py` |
| E16 | A vector is never used for changed law text or with another model | `src/tests/test_law_vectors.py` |

Revert: `git revert <merge sha>`. The site goes back to notice 1.0, so switch Ask off first.
