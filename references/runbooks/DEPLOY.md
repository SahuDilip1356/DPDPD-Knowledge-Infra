# Deployment Runbook

Follow top to bottom. Each phase depends on the one before it.
**No real keys appear in this file** — it tells you which line of `.env` to copy from.

Legend: 🟦 you, in a browser · ⬜ me, in code

---

## Where your values live

Open `.env` in VS Code: press `Cmd+P`, type `.env`, Enter.
*(Hidden files don't show in the sidebar; `Cmd+P` finds them.)*

| Value | File | Line |
| :--- | :--- | ---: |
| `SUPABASE_URL` | `.env` | 1 |
| `SUPABASE_SERVICE_KEY` | `.env` | 2 |
| `PINECONE_API_KEY` | `.env` | 10 |
| `PINECONE_INDEX_NAME` | `.env` | 14 |
| `OPENAI_API_KEY` | `.env` | 19 |
| `OPENROUTER_API_KEY` | `.env` | 26 |
| `VITE_SUPABASE_URL` | `deployments/dpdpa-wiki/.env` | 1 |
| `VITE_SUPABASE_ANON_KEY` | `deployments/dpdpa-wiki/.env` | 2 |

> `SUPABASE_URL` and `VITE_SUPABASE_URL` hold the same value. The **anon** key
> and the **service** key are different and must never be swapped: every `VITE_`
> value is compiled into the public browser bundle.

---

# PHASE 1 — Backend on Railway 🟦

Everything downstream needs the URL this produces. Do it first.

### 1.1 Create the service
1. Go to **https://railway.app** → **Login with GitHub**
2. **New Project** → **Deploy from GitHub repo**
3. Choose **`DPDPD-Knowledge-Infra`**
4. Railway starts building and **it will fail**. That is expected — fix it in 1.2.

### 1.2 Set the root directory ⚠️ most-missed step
1. Open the service → **Settings** tab
2. Find **Root Directory** → set to:
   ```
   deployments/dpdpa-backend
   ```
3. Save. Without this Railway looks at the repo root, finds no Dockerfile, and fails.

### 1.3 Add the variables
**Variables** tab → **Raw Editor** → paste this block, replacing each
`<paste ...>` with the real value from the table above:

```
APP_ENV=production
SUPABASE_URL=<paste .env line 1>
SUPABASE_SERVICE_KEY=<paste .env line 2>
OPENAI_API_KEY=<paste .env line 19>
ADMIN_API_KEY=<new value from: openssl rand -base64 32>
ALLOWED_ORIGINS=https://dpdpa.wiki,https://www.dpdpa.wiki,https://dpdpa.shiksha
ALLOWED_ORIGIN_REGEX=https://(www\.)?dpdpa\.wiki
TRUST_PROXY_HEADERS=1
```

- `APP_ENV=production` makes `/health/ready` fail when no AI key is set. It checks that a key is present, not that it works, so also send a test question (step 1.5).
- Without `ADMIN_API_KEY`, every admin page answers 503.
- The privacy notice names OpenAI. Before using another AI provider, or adding `PINECONE_API_KEY`, add that company to `deployments/dpdpa-wiki/src/data/privacyNotice.js` and give the notice a new version.
- Ask searches by words and by meaning without Pinecone: the law's vectors ship with the code. **Do NOT set `EMBED_MODEL`**: the vectors only work with OpenAI's `text-embedding-3-small`, the default. With another model, Ask falls back to word search and finds less of the right law (76.7% against 91.4%).
- After the law text changes, run `python3 -m evals.embeddings --build` and commit both files it updates. Until then, a changed provision is found by its words only, and the log names it. To use Pinecone instead, also set `PINECONE_INDEX_NAME=dpdpa-knowledge`.
- Without `ALLOWED_ORIGIN_REGEX`, any site hosted on Vercel can send questions from its visitors' browsers. To test from a preview, add its exact address to `ALLOWED_ORIGINS`, then remove it.
- Ask limits each visitor, not the total. In OpenAI, make a separate project and key for Ask, set its **Monthly spend limit**, and turn on **Enforce a hard limit**. Without that switch you only get an email. At the limit, Ask stops for everyone until the next month or until you raise it.
- The privacy notice says Railway keeps request logs for up to 30 days. That holds on Hobby (7 days) and Pro (30 days), not on Enterprise (up to 90 days).

**Do NOT add `PORT`** — Railway injects it and the Dockerfile reads it.
**Do NOT add `DATABASE_URL`** — blank is correct; the Supabase client is used. The image has no Postgres driver, so a Postgres address here crashes the service at start-up.
**Do NOT add `GEMINI_API_KEY`** — it takes over from OpenAI, and its vectors don't fit the Pinecone index.

### 1.4 Generate a public URL
**Settings → Networking → Generate Domain**

When restarting a stopped back end, use a **new** address. The live site still calls the old one, so reusing it puts Ask live before it is tested.

### 1.5 Verify
Open `https://<your-railway-url>/health` in a browser. Expect:
```json
{"status":"HEALTHY","timestamp":"..."}
```
Then open `/health/ready`. Expect `"status":"READY"`, `"mode":"live"` and `"meaning_search":true`.

Then send one question, and open `/health/ready` again: `law_with_vectors` should now say `75 of 75`. A lower number means the stored law and the shipped vectors differ, and those provisions are found by their words only. Expect the question to get an answer with citations; a 503 means the AI key or the Supabase values are wrong:
```bash
curl -s -X POST "https://<your-railway-url>/knowledge/query" -H "Content-Type: application/json" -d '{"query":"What must a notice to a Data Principal contain?"}'
```

✅ **Send me that URL.** I wire it into both frontends and push. ⬜

---

# PHASE 2 — Wiki on Vercel 🟦

*Do this after I confirm the API URL is pushed.*

1. **https://vercel.com** → **Add New → Project**
2. Import **`DPDPD-Knowledge-Infra`**
3. Settings:

| Field | Value |
| :--- | :--- |
| Framework Preset | **Vite** |
| **Root Directory** | **`deployments/dpdpa-wiki`** |
| Build Command | `npm run build` |
| Output Directory | `dist` |

4. **Environment Variables** — add these four:

```
VITE_SUPABASE_URL=<paste wiki .env line 1>
VITE_SUPABASE_ANON_KEY=<paste wiki .env line 2>
VITE_API_URL=<your Railway URL from 1.4>
VITE_SHIKSHA_URL=https://dpdpa.shiksha
```

5. **Deploy** → you get a `xxx.vercel.app` preview URL. **Don't add the domain yet.**

---

# PHASE 3 — Shiksha on Vercel 🟦

1. **Add New → Project** → import **`dpdpa-shiksha`**
2. Settings:

| Field | Value |
| :--- | :--- |
| Framework Preset | **Vite** |
| **Root Directory** | **leave empty** ← differs from wiki |
| Build Command | `npm run build` |
| Output Directory | `dist` |

3. **Environment Variables**:

```
VITE_SUPABASE_URL=<same as wiki>
VITE_SUPABASE_ANON_KEY=<same as wiki>
VITE_API_URL=<your Railway URL>
VITE_WIKI_URL=https://dpdpa.wiki
```

> Shiksha needs **no** Pinecone, LLM or service key. Retrieval and generation
> happen in the backend, which only the wiki calls.

4. **Deploy**

---

# PHASE 4 — Verify on preview 🟦 ⚠️ do not skip

Your own standing rule: nothing reaches production unverified.
Open both `.vercel.app` URLs and check. For Ask to answer on the wiki preview, first add that preview's exact address to `ALLOWED_ORIGINS` in Railway, and remove it when you finish.

**Wiki**
- [ ] Today / Command Center renders
- [ ] Knowledge Explorer lists objects (live Supabase data)
- [ ] **Ask Intelligence returns a cited answer** ← proves the whole RAG chain
- [ ] Top bar shows "Live API Online", not "Sandbox Mode"
- [ ] "DPDPA Certification" in the sidebar jumps to the shiksha URL

**Shiksha**
- [ ] Course loads at `/`
- [ ] Left rail shows the module list with a progress bar
- [ ] Clicking a module in the rail switches the content
- [ ] "Knowledge Base ↗" jumps to the wiki URL

Anything broken → tell me, I fix and push, Vercel redeploys automatically. ⬜

---

# PHASE 5 — Point the domains 🟦

*Only after Phase 4 passes.*

1. In each Vercel project: **Settings → Domains → Add**
   - wiki project → `dpdpa.wiki`
   - shiksha project → `dpdpa.shiksha`
2. Vercel shows the exact DNS records needed. **Copy them from Vercel** — don't
   use values from memory or a blog post; they change.
3. In **Hostinger → Domains → DNS Zone**, add those records.
   **Keep Hostinger as your DNS host** — do not switch nameservers. Adding
   records is lower-risk and reversible.
4. Wait for SSL to issue (usually minutes, up to an hour).

### Confirm it's really live
Both domains currently return `server: hcdn` — that's Hostinger's parking page.
When the cutover has worked you will see `server: Vercel` instead.

---

## Cost

| Service | Cost |
| :--- | :--- |
| Vercel | Free (Hobby) for both frontends |
| Railway | **No free tier** — usage-based, ~$5/month minimum |
| Supabase | Free tier |
| Pinecone | Free (Starter) |
| OpenAI | Pay per use — pennies at this volume |

Railway is the only guaranteed monthly cost. Render has a free tier if you'd
rather trade cold starts for $5/month.

---

## If someone asks to see or delete an Ask question

The privacy notice promises this. Questions are logged by time in UTC, which is 5 hours 30 minutes behind India.

1. In Terminal, load the admin key. Copy `ADMIN_API_KEY` from Railway's **Variables** tab, run this, paste it and press Enter. Nothing shows as you paste:
   ```bash
   read -rs ADMIN_API_KEY
   ```
2. In the same window, list that day's questions. For a question sent before 5:30 am in India, use the day before:
   ```bash
   curl -s "https://<your-railway-url>/admin/search-audit?day=YYYY-MM-DD" -H "X-Admin-Key: $ADMIN_API_KEY"
   ```
3. Find the one they described and copy its `timestamp`. If more than one could match, ask them for more detail.
4. Delete it. Expect `{"deleted":1}`:
   ```bash
   curl -s -X DELETE "https://<your-railway-url>/admin/search-audit/<timestamp>" -H "X-Admin-Key: $ADMIN_API_KEY"
   ```

The log sits on the container's disk, so a redeploy also erases it. OpenAI's copy can't be deleted from here.

---

## If something fails

| Symptom | Cause |
| :--- | :--- |
| Railway build: "no Dockerfile" | Root Directory not set (step 1.2) |
| Railway deploys but healthcheck fails | Check logs; a missing env var raises on import |
| Wiki shows "Sandbox Mode" | `VITE_API_URL` wrong/missing, `ALLOWED_ORIGINS` doesn't include the domain, or `/health/ready` is failing |
| Ask says it couldn't answer | Backend can't reach Supabase or OpenAI, or the OpenAI spending limit is reached: check the Railway logs |
| Vercel build fails on shiksha | Root Directory must be **empty**, not `deployments/dpdpa-shiksha` |
| Browser console CORS error | Add the exact origin to `ALLOWED_ORIGINS` in Railway |

Send me the error text and I'll diagnose it.
