# Restarting Ask: evals

**Draft, 27 December 2026. Not yet approved by Dilip.** Branch: `fix/ask-restart-prep`.

**Risk tier: High.** The change covers personal data, a privacy notice and the hosted answer service.

## Why

The Railway back end has been off since September 2026. Before it returns, four things had to change:

- Ask showed prepared answers marked "grounded" while the back end was off.
- The privacy notice did not mention Ask, which logs questions and sends them to an AI provider.
- The question log had no time limit.
- The container ran Python 3.9, while the tests run on 3.12.

## Decisions your approval covers

1. The notice wording in `deployments/dpdpa-wiki/src/data/privacyNotice.js`, version 1.1.
2. Questions are kept for up to 30 days, then deleted by a daily job in the back end.
3. The basis stated for Ask is consent, given by sending a question after reading the note at the box.
4. OpenAI is the only AI provider, and Pinecone stays off. Turning on either another provider or Pinecone means a new notice version first.

## Legal claims ledger

The new text cites no section and states no date or penalty.

| Claim | Source | Verdict |
|---|---|---|
| Consent is given by sending a question after reading the note | Same basis and form as version 1.0, Act s.5(1) and s.6(1) | hedge: Dilip decides |
| Questions are deleted within 30 days | Our own promise, held by `test_question_log.py` | pass |
| The IP address is not saved with the question | `log_search_query` in `api_service.py` | pass |
| OpenAI and Railway may process the data outside India | Neither region is confirmed, so the notice says "may" | hedge |

## Evals

| # | Check | How it is run |
|---|---|---|
| E1 | With the back end off, every reply is marked as a sample and never as grounded | `tests/ask.test.js`, and a browser check |
| E2 | A question arriving in the address waits for the health check, then gets a live answer | browser check against a local stand-in for the back end |
| E3 | The notice names the question, IP address, Railway, OpenAI, "outside India", 30 days and consent; the note sits at the Ask box | `tests/ask.test.js` |
| E4 | Logged questions are gone before 30 days, including on a server nobody is using | `src/tests/test_question_log.py` |
| E5 | The back end starts and passes its tests on Python 3.12 | pytest and uvicorn |
| E6 | Site build, citation gate and all existing tests stay green | `npm run build && npx vitest run` |
| E7 | On a new Railway address, `/health/ready` says `READY` and `live` | after deploy |
| E8 | Ten known questions each cite the right section, and an off-topic question is refused | after deploy |
| E9 | The 11th question in a minute is blocked, even with a faked `X-Forwarded-For` header | after deploy |
| E10 | Admin pages refuse a missing or wrong key | after deploy |
| E11 | The live answer test meets the pass mark Dilip sets, at a cost of $1 or less | `python evals/runner.py --corpus real --live --max-cost-usd 1` |
| E12 | `subscribers` still holds 0 rows, or everyone on it has been emailed about version 1.1 | read-only count before merge |

Revert: `git revert <merge sha>`. The site goes back to notice 1.0, so switch Ask off first.
