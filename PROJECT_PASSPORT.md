# ScholarPilot AI — Project Passport / AI Handoff
**Last updated:** 2 January 2027  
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
- Last checked deployment status: **ACTIVE, version 8** (verified in Supabase on 1 January 2027).
- Function uses Supabase REST API with a server-side service credential, Tavily search/extract, and OpenAI Responses API.
- It validates a signed-in user (or configured shared agent secret), reads saved profiles, searches for leads, searches for official provider pages, extracts page text, asks OpenAI to assess each result, and inserts/updates `public.opportunities`.
- v8 accepts either a verified signed-in Supabase JWT (manual, user-scoped run) or the configured shared agent secret (Cron), performs a second Tavily search to locate provider pages, extracts page text, and uses OpenAI `gpt-4.1-mini` for per-result eligibility screening with reasons, missing facts, and next steps.
- The second search is not a domain-ownership verification: result domains are not independently allowlisted or validated in code. AI labels must remain screening signals; students must verify official provider pages.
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
- Background Edge Function v8 was independently checked as ACTIVE. Its exact deployed source has now been synchronized into the GitHub repository.
- User confirmed the OpenAI key was added to Supabase Edge Function Secrets. Do not assume Tavily and shared-secret/Vault configuration have also been verified.
- **Historical cleanup:** old scholarship records were intentionally cleared on 31 December 2026; current database checks now show opportunity records exist again. Do not clear or replace them during maintenance.
- No background-agent HTTP call was confirmed in this audit. Do not assume the daily Cron is working until the Vault wiring below is completed and an HTTP response/function log is visible.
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


## 16. Verified daily care review — 1 January 2027

- Maintenance commit: https://github.com/ScholarPilotAI2026/ScholarPilot-AI/commit/a07a4896f6217c8f0a5cc174cffb8feead96240c (syncs deployed Edge Function v8 and updates documentation/schema example).

### Repository and deployment state
- Read this passport first, then inspected the current `main` branch, latest commits, `app.py`, `requirements.txt`, `README.md`, `DEPLOYMENT.md`, `supabase_setup.sql`, and the deployed Edge Function.
- Repository was public, active, and writable; default branch is `main`. Latest pre-review commit was `f464f5c6b9ca3d09dd2b26c4403821c2679598f1` (app icon).
- Supabase project status was `ACTIVE_HEALTHY`; Edge Function `scholarpilot-background-agent` was ACTIVE, version 8.
- The tracked Edge Function source was version 7 while the deployed function was version 8. The deployed v8 source was synchronized into GitHub in the 1 January 2027 maintenance commit. No Edge Function redeployment was performed; the active deployment remains version 8.
- No tests directory or GitHub Actions workflow was present. No automated Python/Edge Function tests were available. The live Streamlit page could not be verified through the non-interactive public fetch in this run.

### Verified database and scheduler findings
- RLS was enabled on the public application tables and Storage policies scoped document operations to the authenticated user's UUID folder. No RLS or grant changes were made.
- `public.agent_runs` has RLS enabled and no policies; it has no SELECT/INSERT/UPDATE/DELETE grants for `anon` or `authenticated`, consistent with service-only access. The current v8 function does not write run telemetry to this table.
- Cron job `scholarpilot-daily-global-search` exists and is active at 06:00 UTC. Its command intentionally skips the HTTP call unless both Vault entries exist.
- On 1 January 2027, neither `scholarpilot_agent_url` nor `scholarpilot_agent_secret` was found in `vault.secrets`. Cron SQL runs on 30 and 31 December completed successfully, but that only confirms the guarded SQL executed. `net._http_response` contained zero responses in the preceding seven days; no background function call was confirmed.
- Required next step: add both Vault entries using the values described in section 14 and ensure `scholarpilot_agent_secret` matches the Edge Function's `SCHOLARPILOT_AGENT_SECRET`. Do not create a duplicate Cron job or share the secret in chat.

### Security advisories requiring owner review
- Supabase Security Advisor reports `public.rls_auto_enable()` as a SECURITY DEFINER event-trigger function with EXECUTE privilege for `anon` and `authenticated`. It is not defined in this repository. The audit did not revoke privileges or alter the trigger; inspect its owner, event-trigger binding, and dependencies before changing permissions.
- Supabase Auth leaked-password protection is disabled. Enable it in the Supabase Auth security settings.
- Supabase Advisor warns that `pg_net` is installed in the `public` schema. Moving it requires a planned migration and Cron verification; it was not changed.
- The Developer Assistant's `ADMIN_EMAILS` check is a Streamlit UI gate, not a database-level admin role. The current queue is only a task desk; any future worker must independently enforce the admin allowlist before processing tasks.
- Edge Function v8's secondary search is not an allowlist/domain-ownership check. Keep AI eligibility labels explicitly provisional.
- Manual search triggers do not have a server-side cooldown/rate limit. Add one before enabling broader use or an autonomous worker to control API usage and cost.

### Safe changes made in the maintenance commit
- Synchronized the exact deployed Edge Function v8 source into the repository.
- Corrected the README's document bucket example to `user-documents`, matching the SQL-created private bucket.
- Added the legacy `documents.filename` field to the setup script so it matches the app's current upload insert; existing data is preserved.
- Updated deployment instructions for JWT-based manual runs, Vault-only Cron secret wiring, v8 eligibility screening, and the actual Cron guard behavior.
- Added `.streamlit/secrets.toml.example` with placeholders only. No real secrets, credentials, personal documents, or user data were added.
- No user data was read beyond schema/row-presence metadata; no data was deleted; no major permissions were changed; no scholarship-agent/Tavily/OpenAI search or application submission was triggered.

### Remaining work
1. Configure the two missing Vault secrets and verify an actual HTTP response and Edge Function log.
2. Run one controlled manual matching test only when API usage is acceptable; inspect result quality and notification navigation in the authenticated app.
3. Review the `rls_auto_enable()` SECURITY DEFINER warning and enable leaked-password protection.
4. Plan a safe `pg_net` schema migration if desired.
5. Add a test suite and CI before further automated code changes; add server-side rate limiting and domain validation before expanding agent access.
6. Build a real Developer Assistant worker only with server-side admin authorization, scoped GitHub permissions, isolated test execution, and PR-based review/deployment gates.


## 10. Verified full audit — 1 January 2027
### Repository and deployment
- `main` is the reviewed branch. Other branches observed: `scholarpilot-complete-fix` and `scholarpilot-complete-upgrade-2027`.
- This audit added commits `613e33b` (application save feedback and scope copy), `68144d3` (legacy policy cleanup in setup SQL), `02e6ac5` (audit handoff), and a README deployment clarification. Earlier maintenance commits `085eae3` and `a07a489` synchronized the deployed Edge Function and deployment docs. No GitHub push workflow runs or commit status checks were returned; the `tests`, `test`, and `.github/workflows` paths are absent from `main`.
- `app.py` and `requirements.txt` were reviewed. Requirements use bounded version ranges, not a fully locked dependency set. No automated test suite is present.
- Streamlit Community Cloud URL returned its inactivity sleep screen during the read-only check. Wake-up and authenticated UI journeys remain unverified; no paid browser automation was run.
- The live `scholarpilot-background-agent` is ACTIVE version 8. Its deployed `index.ts` is an exact byte-for-byte match for `supabase/functions/scholarpilot-background-agent/index.ts` on `main`.
### Database and storage
- Supabase project status: `ACTIVE_HEALTHY`; PostgreSQL 17.12.
- All 9 tables in `public` have RLS enabled. The app's user-owned tables have owner-scoped policies. `agent_runs` has RLS enabled but no policy; it currently has no rows and is accessible to `service_role` only, so do not add a client policy without a feature requirement.
- Both `user-documents` and legacy `private-documents` buckets are private. The current app bucket `user-documents` contains objects; `private-documents` was empty at audit time. Preserve both until all references and backups are reviewed.
- A read-only privilege audit found `TRUNCATE` granted to `anon` and `authenticated` on the public tables. RLS does not constrain `TRUNCATE`. This is a priority security finding. No privilege changes were made because this requires an explicit, reviewed permission remediation and verification plan.
- `public.rls_auto_enable()` is a `SECURITY DEFINER` event-trigger function with a pinned `pg_catalog, pg_temp` search path. Supabase Security Advisor flags it as executable by `anon` and `authenticated`. It is attached to the `ensure_rls` DDL event trigger; review API exposure and revoke RPC execution only after confirming event-trigger behavior.
- Supabase Auth leaked-password protection is disabled. Enable it in the dashboard after considering the provider setting.
- `pg_net` is installed in the `public` schema; moving it needs a planned extension migration because Cron depends on it.
### Background discovery
- `scholarpilot-daily-global-search` remains active at `0 6 * * *` UTC.
- No Vault entries were present for `scholarpilot_agent_url` and `scholarpilot_agent_secret`; no HTTP responses were recorded in the previous 7 days. Scheduled discovery is therefore not confirmed operational. Never print or expose secret values when checking Vault.
- Edge Function logs and a successful end-to-end background run remain unverified. No AI/search calls were triggered during this audit.
### Code and documentation findings
- Corrected the manual-match spinner so it no longer claims to process every user's profile; manual runs are scoped to the signed-in user's profile.
- Fixed false-success UI messages for saving application tracker entries and approved drafts. Empty application names are now rejected before insert.
- Updated the SQL setup script to remove legacy saved-scholarship/document policy names before recreating the canonical owner-only policies, preventing duplicate permissive policies on reruns.
- Five RLS policies were safely optimized from per-row `auth.uid()` evaluation to `(select auth.uid())` without changing roles, commands, or owner predicates. Supabase Advisor no longer reports the five RLS initialization-plan warnings.
- Remaining Advisor findings: exposed `SECURITY DEFINER` function, disabled leaked-password protection, `pg_net` in `public`, `agent_runs` with no policy, and five unindexed foreign keys.
- No user records, documents, buckets, secrets, authentication settings, or major security permissions were changed. Production UI testing and API-dependent feature tests remain blocked by the sleeping Streamlit app and the missing Cron Vault wiring.


## 11. Live database permission correction — 1 January 2027
- With explicit user approval, executed a transaction revoking `TRUNCATE` from `anon` and `authenticated` on all current public-schema tables.
- Revoked the same default `TRUNCATE` grant for future tables created by `postgres` in `public`.
- Post-change verification confirms all 9 existing public tables deny `TRUNCATE` to both `anon` and `authenticated`; all 9 retain RLS enabled; `service_role` retains `TRUNCATE` on all 9.
- No rows or objects were deleted. No RLS policies, ordinary CRUD grants, storage buckets, secrets, or user data were changed.
- Remaining limitation: default privileges owned by `supabase_admin` still include `TRUNCATE` for `anon` and `authenticated`. This is a separate future-table default and was not modified because it was outside the specifically approved SQL. Review and separately authorize that correction before creating future public tables under `supabase_admin`.


## 17. Daily care review — 2 January 2027

### Verified current state
- GitHub repository `ScholarPilotAI2026/ScholarPilot-AI` is public, active, and writable; default branch is `main`. Latest commit observed: `bb7bca3` on 1 January 2027 at 18:48 UTC (records the verified live TRUNCATE correction).
- No open GitHub issues were returned. The repository root has no `.github` workflow directory or test directory; no push workflow runs were returned for the latest commit. Automated CI and test coverage remain absent.
- Supabase project `uikooufggwimriivirrx` is `ACTIVE_HEALTHY`. The `scholarpilot-background-agent` Edge Function is ACTIVE, version 9. Its deployed `index.ts` matches the tracked GitHub source byte-for-byte.
- The existing `scholarpilot-daily-global-search` Cron job is active at 06:00 UTC. Both Vault secret names are now present (created 1 January 2027 at 18:56 UTC and 19:15 UTC); values were not read. The latest recorded Cron run was 1 January 06:00 UTC. No `net._http_response` rows were recorded in the previous seven days. The next scheduled run is 2 January 06:00 UTC; with both Vault entries present it may now call Tavily and OpenAI and incur provider charges. No paid API calls were manually triggered during this review.
- The public Streamlit app URL could not be fetched by the public web check in this run, so its live UI and authenticated user journeys remain unverified.

### Current Supabase Advisor findings
- Security warning: `public.rls_auto_enable()` is a `SECURITY DEFINER` function executable by `anon` and `authenticated`. Do not change its grants or definition without a reviewed security plan and explicit approval.
- Security warning: Supabase Auth leaked-password protection is disabled. Enabling it is a security-setting change and requires owner approval.
- Security warning: `pg_net` is installed in the `public` schema. Moving it requires a planned migration and Cron verification.
- Informational warning: `public.agent_runs` has RLS enabled but no policies. Do not add client policies without a product requirement.
- Performance findings: five foreign keys lack covering indexes (applications, developer_tasks, documents, saved_scholarships, and user_documents). Review an index migration separately; no database schema or data was changed in this check.

### Work performed
- Updated README and deployment documentation to record the verified live Edge Function version 9 and the current Vault/Cron state.
- No production data, secrets, permissions, Auth settings, Edge Functions, or Cron schedules were changed. No Tavily/OpenAI calls or application submissions were triggered.

### Next actions
1. Before the next scheduled Cron execution, confirm whether the owner authorizes possible Tavily/OpenAI API charges; otherwise pause the existing Cron through the Supabase dashboard until spending is approved.
2. After an approved scheduled run, verify `net._http_response` and Edge Function logs before treating background discovery as operational.
3. Review the three security warnings with the project owner; do not change security-sensitive settings without explicit approval.
4. Add free offline tests and GitHub Actions CI before further automated code changes.
5. Recheck the Streamlit app from a browser and complete authenticated mobile journeys when the app is reachable.


## 18. Daily care follow-up — 2 January 2027

This section supersedes the earlier statement in section 17 that the daily Cron job was active. The existing job is now paused to prevent unapproved provider charges.

### Verified current state
- GitHub repository is public, writable, and uses \`main\` as its default branch. \`main\` is the only branch returned by the connected branch search.
- No open GitHub issues were returned. The repository root has no \`tests\` directory or \`.github/workflows\` directory. The latest reviewed commit had no GitHub Actions push workflow run or commit status checks.
- Supabase project \`uikooufggwimriivirrx\` is \`ACTIVE_HEALTHY\`, PostgreSQL 17.12.
- Edge Function \`scholarpilot-background-agent\` is ACTIVE, version 9. Its deployed \`index.ts\` matches the current \`main\` source byte-for-byte. No Edge Function deployment was made in this follow-up.
- Both Vault secret names \`scholarpilot_agent_url\` and \`scholarpilot_agent_secret\` are present. Their values were not read. The available connected tools cannot inspect Edge Function secret values/presence, so the match between Vault's shared secret and \`SCHOLARPILOT_AGENT_SECRET\` remains unverified.
- Cron job ID 1, \`scholarpilot-daily-global-search\`, remains configured for \`0 6 * * *\` UTC. It was paused with \`cron.alter_job(1, active := false)\`; a follow-up query verified \`active = false\`. The latest recorded run was 1 January 2027 at 06:00 UTC. There were zero \`net._http_response\` rows in the previous seven days and no Edge Function request logs for this function. No Tavily/OpenAI call was manually triggered.
- Current-table privilege check: all 9 public tables still have RLS enabled; \`anon\` and \`authenticated\` cannot \`TRUNCATE\` any of them; \`service_role\` retains \`TRUNCATE\`. The earlier residual default-privilege warning remains: \`supabase_admin\` defaults still include \`TRUNCATE\` for \`anon\` and \`authenticated\` on future public tables. Do not change it without separate review/approval.
- Both \`user-documents\` and legacy \`private-documents\` remain private. No Storage bucket, row, document, or secret was modified.
- Supabase Security Advisor still reports the public SECURITY DEFINER function \`public.rls_auto_enable()\` executable by \`anon\` and \`authenticated\`, leaked-password protection disabled, and \`pg_net\` installed in \`public\`. The informational \`agent_runs\` no-policy finding remains. Performance Advisor still reports five unindexed foreign keys: \`applications\`, \`developer_tasks\`, \`documents\`, \`saved_scholarships\`, and \`user_documents\`.

### Safe app and documentation changes
- \`app.py\` now safely handles null/empty destination preferences and normalizes legacy \`UK\`, \`USA\`, and \`US\` values to the canonical country names used by \`pycountry\`. This prevents a profile form crash and preserves legacy selections.
- \`app.py\` now calls OpenAI only when Tavily returned a non-empty result list. Tavily errors and empty results no longer trigger an unnecessary AI request or a source-free summary.
- Focused Python assertions passed for null/empty destination defaults, legacy aliases, duplicate removal, and the search-call gate. No full Streamlit runtime test or full-file compile was completed because the repository has no automated test suite.
- Updated \`README.md\` and \`DEPLOYMENT.md\` to state that the existing daily Cron job is paused and to document the safe resume command.
- Commits:
  - [App fixes](https://github.com/ScholarPilotAI2026/ScholarPilot-AI/commit/92fc8c6b4f9ca1bd5ef94aaf66c8c15ebea44024)
  - [README status](https://github.com/ScholarPilotAI2026/ScholarPilot-AI/commit/bf5ea8cdabb3f3ef7238d0d06b9d3f80301cea15)
  - [Deployment guide and Cron status](https://github.com/ScholarPilotAI2026/ScholarPilot-AI/commit/7504ef0b10d083e779109f3435f662b9084f1133)

### Deployment and testing status
- GitHub updates were committed directly to \`main\`. Streamlit Community Cloud auto-deployment was not confirmed.
- The public Streamlit URL could not be fetched by the public web check, so the live UI, login, profile, document upload/download/delete, notification navigation, and authenticated mobile journeys remain unverified.
- The Edge Function was not redeployed because its deployed version 9 already exactly matches the tracked source.
- No paid API calls, destructive data operations, external application submissions, or changes to RLS/private Storage/secrets were made. The Cron pause is reversible and remains in place until explicit approval for possible Tavily/OpenAI charges.

### Remaining issues and next actions
1. Keep Cron paused until the owner explicitly approves possible provider charges. After approval, verify the Edge Function shared secret is configured consistently, then resume the existing job with \`select cron.alter_job(1, active := true);\`. Do not create a duplicate.
2. Add a free offline test suite and GitHub Actions CI; run a syntax check and authenticated Streamlit journeys after the app is reachable.
3. Add server-side rate limiting/cooldowns before enabling frequent manual or scheduled agent runs; each profile can trigger multiple Tavily searches/extractions plus OpenAI assessment.
4. Improve notification association: the UI links background alerts to opportunities whose \`saved_at\` falls within 30 minutes before the alert, but the Edge Function does not refresh \`saved_at\` when updating an existing opportunity. Existing refreshed matches can therefore be missing from the alert's link list. Review and test a semantics-preserving fix.
5. Treat search result URLs as untrusted: the Edge Function does not independently validate provider domain ownership. Continue to warn users to verify official provider domains before opening links or acting on eligibility labels.
6. Review the non-atomic document delete flow (Storage object removal precedes metadata deletion) and design a recoverable cleanup path before changing it.
7. Review the SECURITY DEFINER function and Auth leaked-password setting with the project owner; plan the \`pg_net\` schema move and five FK indexes separately. Do not change sensitive permissions or Auth settings without explicit approval.
8. Keep the \`supabase_admin\` default-privilege TRUNCATE residual visible and separately reviewed before creating new public tables under that owner.
