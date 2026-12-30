# ScholarPilot AI — Project Passport / AI Handoff
**Last updated:** 31 December 2026  
**Purpose:** Give a new AI assistant enough technical and product context to continue this project safely.

> Start here. Read this file, then inspect the live repository before changing anything. This passport is a handoff summary, not a substitute for checking current code, database state, deployment logs, or provider documentation.

## 1. Project identity
- Product: **ScholarPilot AI**
- Goal: a mobile-friendly study-abroad workspace for student profiles, scholarships/universities, eligibility screening, private documents, AI drafting, and application tracking.
- GitHub repository: https://github.com/ScholarPilotAI2026/ScholarPilot-AI
- Main branch: `main`
- Live Streamlit app: https://scholarpilot-ai-pbepw7zei9hxlazvz6r3xb.streamlit.app/
- Supabase project ref: `uikooufggwimriivirrx`
- Supabase project URL: `https://uikooufggwimriivirrx.supabase.co`
- Current app type: Streamlit web app (responsive/mobile browser); **not** a native Android/iOS app.

## 2. Architecture and services used
1. **GitHub** — source code and version history.
2. **Streamlit Community Cloud** — hosts the Python/Streamlit web application.
3. **Supabase** — authentication, Postgres database, Row Level Security, private Storage, Edge Functions, Vault, and scheduled Cron.
4. **OpenAI API** — AI assistant, drafting, and scholarship eligibility assessment (the current background agent calls `gpt-4.1-mini`).
5. **Tavily API** — live web search and official-page extraction for scholarships/universities.
6. **ChatGPT / AI coding assistant** — implementation, debugging, SQL, deployment troubleshooting, and project planning.
7. **Supabase SQL Editor / Dashboard** — schema changes, grants, Auth settings, Storage, Edge Function secrets, Vault and Cron.
8. **Android phone/browser** — user-facing testing and access.

Useful official dashboards:
- GitHub repo: https://github.com/ScholarPilotAI2026/ScholarPilot-AI
- Streamlit Cloud: https://share.streamlit.io/
- Supabase dashboard: https://supabase.com/dashboard/project/uikooufggwimriivirrx
- OpenAI API keys page: https://platform.openai.com/api-keys
- Tavily: https://tavily.com/

## 3. Repository map
- `app.py` — main Streamlit application, authentication, profile, documents, search, drafting, tracker, eligibility labels, and UI.
- `requirements.txt` — Python dependencies.
- `supabase_setup.sql` — database tables, profile fields, RLS policies, private Storage bucket/policies, notifications, and grants.
- `README.md` — project overview and deployment notes.
- `DEPLOYMENT.md` — setup, secrets, Edge Function, Vault, and Cron instructions.
- `.streamlit/secrets.toml.example` — example only; actual credentials must stay in hosting secrets.
- Supabase Edge Function: `scholarpilot-background-agent` (TypeScript/Deno).

## 4. Main product behavior
- Student signs up/signs in through Supabase Auth.
- Student completes a profile (country/nationality, residence, current education, target degree, grades, graduation year, field, destinations, budget/funding, language test/scores, experience, goals, constraints).
- Student uploads documents into a private Supabase Storage bucket.
- App can search scholarship/university opportunities, prepare AI-assisted drafts, and track applications.
- Background scholarship agent searches saved profiles and writes opportunity records plus in-app notifications.
- Eligibility labels displayed above scholarship names:
  - `Likely eligible`
  - `Needs verification`
  - `Likely not eligible`
  - `Not assessed yet`
- The label helper in `app.py` reads the exact marker `AUTOMATIC ELIGIBILITY REVIEW: <status>` from opportunity details.
- **Important:** these are AI screening labels, not an official eligibility decision, admission offer, or guarantee.
- **Important:** the app does not automatically submit university/scholarship applications. Users must review and submit through official portals themselves unless a specifically supported and tested integration is later built.

## 5. Background agent — current known deployment
- Function slug: `scholarpilot-background-agent`
- Supabase project: `uikooufggwimriivirrx`
- Last checked deployment status: **ACTIVE, version 7**.
- Function uses Supabase REST API with a server-side service credential, Tavily search/extract, and OpenAI Responses API.
- It validates a signed-in user (or configured shared agent secret), reads saved profiles, searches for leads, searches for official provider pages, extracts page text, asks OpenAI to assess each result, and inserts/updates `public.opportunities`.
- v7 specifically added a second-stage search for official scholarship/university/provider pages and Tavily page extraction. It prioritizes official evidence and records reasons, missing facts, and next steps.
- If the OpenAI assessment fails or cannot establish requirements, the fallback status is `Needs verification`.
- Agent search starts from the saved profile's degree level, field, country/residence, destination and funding preference. It skips profiles without a saved target degree or field.
- Agent may update existing rows instead of inserting new rows; therefore `New opportunities: 0` does not automatically mean the run failed.

## 6. Database and privacy
The SQL setup covers these main tables:
- `profiles`
- `opportunities`
- `applications`
- `documents`
- `saved_scholarships`
- `user_documents`
- `notifications`

The document bucket is intended to be private (default bucket in code/setup: `user-documents`). Storage paths are scoped to the authenticated user's UUID folder. RLS policies restrict users to their own records. Preserve these controls.

## 7. Configuration — names and where they belong (NO VALUES)
Never put real secret values in this file, QR code, GitHub, screenshots, logs, or chat.

### Streamlit Cloud → App → Settings → Secrets
- `SUPABASE_URL` — Supabase project URL.
- `SUPABASE_ANON_KEY` — Supabase publishable/anon client key only. Never use service-role/secret key here.
- `OPENAI_API_KEY` — AI features.
- `TAVILY_API_KEY` — live search.
- `SUPABASE_DOC_BUCKET` — normally `user-documents` (must match actual bucket).
- `SCHOLARPILOT_AGENT_SECRET` — shared trigger secret, if that authentication route is used.
- `ADMIN_EMAILS` — optional comma-separated admin emails.

### Supabase → Edge Functions → Secrets
- `TAVILY_API_KEY` — required by background search.
- `OPENAI_API_KEY` — required for automatic AI assessment; user previously confirmed adding this to Edge Function secrets.
- Supabase server-side service credential: use the Supabase-provided `SUPABASE_SERVICE_ROLE_KEY` or supported `SUPABASE_SECRET_KEYS.default` environment. Never expose it in the browser app, public repo, QR, or chat.
- `SCHOLARPILOT_AGENT_SECRET` — must match the value used by the Streamlit app if shared-secret triggering is enabled.

### Supabase Vault / Cron
Deployment guide documents Vault names:
- `scholarpilot_agent_url`
- `scholarpilot_agent_secret`
The secret must match the Edge Function / Streamlit shared secret. A daily Cron job named `scholarpilot-daily-global-search` was documented as created at 06:00 UTC. Verify the job and Vault values in the live project; do not create a duplicate blindly.

**Never ask the user to paste secrets into an AI chat.** Ask them to configure or rotate keys directly in the relevant dashboard. If a key was ever committed or shared, rotate it.

## 8. Problems encountered and fixes already applied
1. **Supabase 403 / SQLSTATE 42501 — permission denied for `public.opportunities`**  
   The background agent could not update opportunity rows. Fixed by granting the required table privileges to `service_role`; verified SELECT, INSERT, UPDATE permissions.
2. **Agent HTTP 401 — Unauthorized agent trigger**  
   Trigger authentication failed when the shared secret was missing/mismatched or session authorization was invalid. Check the Streamlit and Edge Function `SCHOLARPILOT_AGENT_SECRET` values match, or ensure the signed-in session route is used correctly.
3. **Agent HTTP 500 after Supabase 403**  
   This was the database permission failure surfaced through the Edge Function. The table grant was applied.
4. **Document upload SQLSTATE 23502 — null `filename` in `documents`**  
   A document insert omitted the required filename. This was reported and addressed during app fixes; re-test upload, rename, list, and delete flows.
5. **White / low-contrast form fields**  
   CSS was added in `app.py` for dark high-contrast inputs, selects, date controls, and file uploader. Re-test on Android and desktop after Streamlit updates.
6. **Scholarship notification visible but not actionable/openable**  
   User previously reported that notifications were visible but could not be opened or used to open a scholarship. Re-test the current notification and opportunity navigation; do not assume this UX issue is fully resolved.
7. **Eligibility results all showed “Needs verification”**  
   Earlier version relied heavily on search snippets. v7 was deployed to search official provider pages and extract source text before assessment. It still needs a fresh real-world test.
8. **Scholarship search returned zero new rows**  
   Existing matches may have been updated rather than inserted. Inspect the run response and database rows, not only the “new” count.

## 9. Latest known state at handoff
- Eligibility badge UI was added to `app.py`. Last recorded app commit from prior work: `a8e1d392981ff6878892484e668a57579cc7d12c`. Always inspect current GitHub main before relying on this.
- Background Edge Function v7 was deployed and independently checked as ACTIVE.
- User confirmed the OpenAI key was added to Supabase Edge Function Secrets. Do not assume Tavily and shared-secret/Vault configuration have also been verified.
- **All old scholarship records were intentionally cleared** for the active user: 10 rows in `public.opportunities` and 2 `background_match` notifications deleted. Student profile and uploaded documents were preserved.
- The next required test is a fresh **Worldwide Scholarship Matching** run, then inspect each result's eligibility label, evidence, missing-information list, official provider link, and notification navigation.
- Existing opportunity list was intentionally empty after the cleanup; do not restore old rows unless the user asks.

## 10. Known outstanding work / next actions
1. Run a fresh worldwide scholarship search after confirming the saved profile has target degree and field.
2. Verify Edge Function secrets: Tavily key present; OpenAI key present and valid; Supabase server credential available; shared agent secret consistent if used.
3. Verify Vault values and the existing Cron job. Do not create duplicate scheduled jobs.
4. Inspect actual v7 assessments. If all remain `Needs verification`, inspect extracted official-page evidence and Edge Function logs before changing the prompt or code.
5. Test whether each notification and scholarship card opens the correct details/source page.
6. Re-test file upload and the required filename field.
7. Re-test login, email recovery, profile save, private document access, and dark form fields on mobile.
8. Improve matching quality: prioritize actual open scholarships and official university/provider pages; filter out expired, postgraduate-only, irrelevant-field, and aggregator-only leads.
9. Keep eligibility transparent: show evidence and exactly which profile facts are missing. Never claim official verification.
10. If native Android/iOS apps are desired, plan a separate mobile client; current Streamlit site is not a native store-ready app.

## 11. Known historical debugging messages
- `Agent returned HTTP 500` wrapping Supabase `403` permission denied on `public.opportunities`.
- `Agent returned HTTP 401: Unauthorized agent trigger`.
- `null value in column "filename" of relation "documents" violates not-null constraint` (23502).
- `Notification storage is not ready. Run the updated supabase_setup.sql in Supabase SQL Editor.`
- White input fields / low contrast on dark theme.
Use these as search terms in GitHub code, Supabase logs, and prior issue history.

## 12. How a future AI should continue
When the user scans this passport and asks to continue:
1. Read this file completely.
2. Open the GitHub repository and inspect current `main` files/commit history before editing.
3. Check current Streamlit deployment and Supabase Edge Function status; do not trust this historical status without verification.
4. Read `README.md`, `DEPLOYMENT.md`, `supabase_setup.sql`, `app.py`, and the current Edge Function source.
5. Ask the user only for missing non-secret details. Never request API keys/passwords in chat.
6. Make one scoped change at a time, inspect current content/SHA before editing, deploy, verify deployment, and report exactly what changed.
7. Preserve RLS, private Storage, per-user scoping, and the rule that external applications are not submitted without explicit approval.
8. Keep this passport updated when important architecture, errors, fixes, deployments, or outstanding tasks change.

## 13. Quick resume prompt for another AI
"I am continuing ScholarPilot AI. First read the complete PROJECT_PASSPORT.md at this repository URL, then inspect the live GitHub main branch and current Supabase/Streamlit state before making changes. Follow the security rules in the passport: never ask me to paste API keys or passwords, never expose service-role credentials, preserve RLS/private storage, and do not claim applications were submitted. Start by checking the outstanding tasks and the latest fresh scholarship-search/eligibility results. Explain each step in simple English and make changes directly when authorized."

---
**Security reminder:** This repository is public. This passport intentionally contains architecture and non-secret configuration names only. Do not add student personal documents, account identifiers, emails, phone numbers, access tokens, API key values, service-role keys, or private database contents.


## 14. Credential inventory and exact configuration locations
This section records **credential names, non-secret project identifiers, and where each value is configured**. It intentionally does not contain secret values.

### Non-secret project identifiers
- Supabase project ref: `uikooufggwimriivirrx`
- Supabase project URL: `https://uikooufggwimriivirrx.supabase.co`
- Background Edge Function URL: `https://uikooufggwimriivirrx.supabase.co/functions/v1/scholarpilot-background-agent`
- GitHub repository: `ScholarPilotAI2026/ScholarPilot-AI`
- Streamlit app: `https://scholarpilot-ai-pbepw7zei9hxlazvz6r3xb.streamlit.app/`

### Credential names and storage locations

| Credential / setting name | Where to configure it | Purpose |
|---|---|---|
| `SUPABASE_URL` | Streamlit Cloud → app → Settings → Secrets | Supabase project endpoint |
| `SUPABASE_ANON_KEY` | Streamlit Cloud → app → Settings → Secrets | Publishable/anon client key; never use service-role here |
| `OPENAI_API_KEY` | Streamlit Secrets and Supabase Edge Function Secrets | AI drafting and eligibility assessment |
| `TAVILY_API_KEY` | Streamlit Secrets and Supabase Edge Function Secrets | Live web search and page extraction |
| `SUPABASE_DOC_BUCKET` | Streamlit Secrets | Storage bucket name; normally `user-documents` |
| `SCHOLARPILOT_AGENT_SECRET` | Streamlit Secrets and Supabase Edge Function Secrets | Shared-secret authorization for the background agent, if enabled |
| `SUPABASE_SERVICE_ROLE_KEY` or `SUPABASE_SECRET_KEYS.default` | Supabase-managed Edge Function environment only | Server-side database access; never put in Streamlit client settings, GitHub, QR, or chat |
| `ADMIN_EMAILS` | Streamlit Secrets | Optional admin allowlist |
| `scholarpilot_agent_url` | Supabase Vault | Cron target URL |
| `scholarpilot_agent_secret` | Supabase Vault | Cron authorization secret; must match the configured agent secret |

### Where to open the credential settings
- Streamlit secrets: https://share.streamlit.io/ → select ScholarPilot AI → Settings → Secrets.
- Supabase Edge Function secrets: https://supabase.com/dashboard/project/uikooufggwimriivirrx/functions/secrets
- Supabase Vault: https://supabase.com/dashboard/project/uikooufggwimriivirrx/integrations/vault
- Supabase Auth / project settings: https://supabase.com/dashboard/project/uikooufggwimriivirrx
- OpenAI key management: https://platform.openai.com/api-keys
- Tavily key management: https://app.tavily.com/

### Safe credential handoff
A future AI should tell the user which dashboard to open and which variable name to set, but should **not** ask the user to paste the secret into chat. The user should enter the value directly into the relevant dashboard. Never copy secrets into this public repository or QR-linked passport. If a secret is lost, retrieve/regenerate it in its provider dashboard; if exposed, rotate it. The Supabase publishable/anon key is designed for client use with RLS, but the service-role/secret key is highly privileged and must remain server-side.


## 15. Developer Assistant — first implementation milestone (31 Dec 2026)
- Added a **Developer Assistant** page to the Streamlit navigation in `app.py`.
- Added a private developer task queue table definition to `supabase_setup.sql`: `public.developer_tasks`.
- The page is restricted to accounts listed in the Streamlit `ADMIN_EMAILS` secret.
- Admin users can submit repair/improvement requests with task type, priority, and description. The page reads the task records for the signed-in owner only.
- RLS is enabled and the policy scopes rows to `auth.uid() = user_id`; no other student's tasks or documents are exposed.
- Latest implementation commits:
  - `app.py`: `cc92229c38b0c5848876195b519a61b54b8b8184`
  - `supabase_setup.sql`: `a6f06b98f22463f87a569fbbe532cde44c2e5009`
- **Not yet an autonomous code-writing worker:** this first milestone is a secure in-app task desk only. It does not yet let the app agent read/write GitHub, execute tests, deploy code, or run continuously. Do not describe it as complete autonomous repair.
- Required setup before the page can be used:
  1. In Supabase SQL Editor, run the updated `supabase_setup.sql` (it adds the table without deleting existing data).
  2. In Streamlit Cloud → ScholarPilot AI → Settings → Secrets, set `ADMIN_EMAILS` to the exact email used to sign into ScholarPilot, for example `ADMIN_EMAILS = "your-login-email@example.com"`.
  3. Wait for Streamlit to redeploy, sign in again, and open **Developer Assistant**.
- Next engineering milestone: build a server-side worker that polls queued tasks, uses a tightly scoped GitHub App installation token to create a branch/PR, runs automated tests, and reports status through private notifications. Do not put a GitHub token in browser code or public GitHub. Do not use a broad personal token if a GitHub App can provide narrower permissions. Keep destructive database operations, spending, and real external application submissions behind explicit approval.
