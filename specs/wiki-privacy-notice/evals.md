# dpdpa.wiki privacy notice: evals

**Approved by Dilip on 2026-12-19** ("Approve, build"), drafted 2026-12-15. Amended 2026-12-19 after review: Section 13(3) "asks" became "requires" (Dilip's pick); the other review wording suggestions were declined. Dilip accepted the High-tier change without a second model. Branch: `fix/wiki-privacy-notice`.

**Risk tier: High.** The change covers personal data, legal claims and a database policy.

## What I found

- The home page form ("Get the DPDP compliance checklist") writes to `public.subscribers` in the Supabase project DPDPA-Knowledge-Infra (Mumbai).
- The page has no notice, and the site has no privacy notice at all.
- The table holds 0 rows today. Nobody's address has been collected yet, so nobody needs to be told after the fact.
- One RLS policy, "Authenticated can read subscribers", lets any signed-in user read every address. Auth has 0 users today, so nothing has leaked, but the first account created would see the whole list. Only the home page form touches the table (it inserts), so dropping this policy breaks nothing.
- Every page load sends the reader's IP address to Vercel (hosting) and to Google Fonts.
- The site sets no cookies. Self-test answers stay in the reader's own browser (`localStorage`).
- The Act section pages carry no commencement date: the notification is not in our verified sources yet. So the notice states no "applies from" date for any section.

## Decisions folded in (your yes approves them with the evals)

1. **Data Fiduciary: Saral Privacy**, with Dilip Sahu as Data Protection Officer at dpo@saralprivacy.com. This matches saralprivacy.com/privacy v2.1.
2. **Keep the form, and say plainly what it does.** It takes the email address, the page it was sent from, the time and the notice version. These are used once, to send the checklist when it is ready.
3. **Retention:** the address is deleted once the checklist is sent, and in any case 12 months after sign-up. A daily job enforces the 12-month limit, so it can be checked rather than only promised.
4. **A separate dpdpa.wiki notice at `/privacy`.** saralprivacy.com's notice doesn't cover this site's database, Google Fonts or the self-tests.
5. **Withdrawal and requests go by email for now.** There is no unsubscribe link until email delivery exists. Known gap: one-click sign-up against an email to withdraw is not "comparable ease" under Section 6(4). The fix comes with delivery.

## Copy

### At the form (replaces "We email the checklist when it is ready, and nothing else unless you ask.")

> The checklist isn't ready yet. Leave your email address and we'll send it once, when it is. Saral Privacy keeps your address, the page you signed up on and the time in our database in Mumbai, and deletes them once the checklist is sent, or after 12 months at the latest. To withdraw, see or delete your data, or raise a complaint, email dpo@saralprivacy.com. [Privacy notice](/privacy)

### `/privacy` page

**Privacy notice: DPDPA Wiki**
Version 1.0, 19 December 2026

**Who we are.** DPDPA Wiki is published by Saral Privacy. For everything on this page, Saral Privacy is the Data Fiduciary: we decide why and how your personal data is used. Our Data Protection Officer is Dilip Sahu, at dpo@saralprivacy.com.

**If you only read the site.** You don't sign in, and we set no cookies. Each time a page loads, your IP address and browser details reach Vercel, which hosts the site, and Google Fonts, which serves the typefaces. We don't keep those details ourselves. Your self-test answers stay in your own browser; clearing your browser data removes them.

**If you ask for the checklist.**

| What we keep | Why |
|---|---|
| Your email address | To send you the checklist once, when it is ready |
| The page you signed up on, the time, and the version of this notice you saw | To record when and where you agreed, and to what |

We rely on your consent, which you give by pressing "Add me to the list" after reading the notice at the form. We send nothing else unless you ask.

**Who else receives it.** Supabase stores the record, in Mumbai, India. No email service has it yet: we haven't started sending. When we do, it will be named here first. We don't sell your data or share it for anyone's marketing.

**How long we keep it.** Until the checklist is sent, and never more than 12 months after you sign up. You can ask us to delete it sooner.

**Your rights.** Email dpo@saralprivacy.com to:
- withdraw your consent at any time (Section 6(4));
- get a summary of the personal data we hold about you (Section 11);
- correct or erase it (Section 12);
- nominate someone to act for you if you die or can't act yourself (Section 14);
- raise a grievance (Section 13).

We reply within 30 days. If we don't resolve your grievance, you may then complain to the Data Protection Board of India; the Act requires you to come to us first (Section 13(3)).

**Changes.** The version and date are at the top of this page. If we add a new kind of data, purpose or service provider, we'll email everyone on the list before the change takes effect.

## Legal claims ledger (saralprivacy-legal-gate)

Every claim was checked against `deployments/dpdpa-wiki/src/data/law/provisions.json`, the verified gazette text.

| Claim | Source | Verdict |
|---|---|---|
| A notice must state the data and purpose, how to use the rights under 6(4) and 13, and how to complain to the Board | Act s.5(1)(i)–(iii) | pass (the page follows it; it doesn't quote it) |
| Consent can be withdrawn at any time, as easily as it was given | Act s.6(4) | pass |
| Right to a summary of personal data processed | Act s.11(1)(a) | pass |
| Right to correction and erasure | Act s.12(1), (3) | pass |
| Right to nominate, on death or incapacity | Act s.14(1) | pass |
| Grievance redressal first, then the Board | Act s.13(1), (3) | pass |
| Itemised data, purpose, a link to withdraw, use rights and complain | Rule 3(b), (c), applies from 13 May 2027 | pass; no date stated on the page |
| "We reply within 30 days" | Our own promise, not a legal claim. Rule 14(3) allows up to 90 days | pass, worded as our promise |
| Any "applies from" date for an Act section | not in verified sources | dropped |

## Evals (all must pass before review)

| # | Check | How it is run |
|---|---|---|
| E1 | The prerendered home page has the notice text inside the form's section, with a link to `/privacy` | `tests/privacy.test.js` on `dist/index.html` |
| E2 | `/privacy` prerenders with status 200, is in `sitemap.xml`, has its own title, description and one H1, and every page's footer links to it | vitest on `dist/` (all 129 pages) |
| E3 | The `/privacy` page names: email address; page and time; purpose; Supabase in Mumbai; Vercel; Google Fonts; the 12-month limit; withdrawal; Sections 11, 12, 13 and 14; dpo@saralprivacy.com; the Data Protection Board of India | vitest string checks |
| E4 | A submit sends `metadata.notice_version = "wiki-privacy-1.0"` with the email, intent and source_path, and nothing else | unit test with a mocked Supabase client |
| E5 | The citation guard passes on `/privacy` (every section label resolves to the law data) | `npm run build` (the guard runs in the build) |
| E6 | No "in force from" or "applies from" phrase on `/privacy` | vitest regex |
| E7 | The migration drops "Authenticated can read subscribers" and adds a daily pg_cron job deleting rows older than 12 months. **Dilip applies it**; I then confirm, with a read-only query, that only the anon/authenticated insert policy remains and the job is scheduled | `deployments/dpdpa-wiki/supabase/migrations/20261219000000_subscribers_privacy.sql` + `pg_policy` / `cron.job` query |
| E8 | Notice text meets 4.5:1 contrast on its background; the link is underlined; the form still submits from the keyboard | browser check on the preview |
| E9 | Phone (375 px) and desktop screenshots of the form and `/privacy` on the Vercel preview, approved by Dilip before merge | sd-browser on the preview |
| E10 | `slop_lint.py` passes on both pieces of copy; every claim in the ledger is "pass" | lint run, ledger above |
| E11 | Existing tests and the full build stay green | `npm run build && npx vitest run` |

Review: a fresh agent runs sd-code-review plus sd-security (High tier) against the diff, these evals and REVIEW.md.

Revert: `git revert <merge sha>` on main. For the database, re-create the read policy and unschedule the job (the SQL is in the migration's comment).
