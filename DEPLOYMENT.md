# ScholarPilot AI deployment guide

## Streamlit Community Cloud
1. Deploy this repository with `app.py` as the main file.
2. Open app settings -> Secrets and add the TOML below.
3. Save and reboot the app.

```toml
SUPABASE_URL = "https://YOUR_PROJECT_REF.supabase.co"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_PUBLISHABLE_OR_LEGACY_ANON_KEY"
SUPABASE_DOC_BUCKET = "user-documents"
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
TAVILY_API_KEY = "YOUR_TAVILY_API_KEY"
ADMIN_EMAILS = ""
```

## Supabase database setup
1. Open your Supabase project -> SQL Editor -> New query.
2. Paste the complete contents of `supabase_setup.sql` and run it.
3. The script creates/updates the tables used by the app and a private `user-documents` bucket.
4. In Supabase Authentication settings, check whether email confirmation is enabled. If enabled, confirm your email before signing in.

Use only the Supabase publishable key (or legacy anon key). Never put a service_role/secret key in this app or GitHub.

## Optional API services
- OpenAI API key: https://platform.openai.com/api-keys
- Tavily API key: https://tavily.com/

OpenAI enables AI drafting and the study-abroad assistant. Tavily enables live scholarship and university web search. Both are optional; Supabase sign-in, profile, document vault and tracker do not require them.

## Use the app
Sign up/sign in -> complete your student profile -> upload private documents -> search opportunities -> review eligibility -> prepare drafts -> track applications. The app does not submit applications to external university portals.

## Privacy
Database Row Level Security restricts records to their owner. The Storage bucket is private and file access is restricted to each authenticated user's UUID folder. Never commit API secrets or share passwords/verification codes.


## Background scholarship discovery and eligibility screening

The connected Supabase project currently has an active `scholarpilot-background-agent` Edge Function (version 9, verified 2 January 2027). Its deployed source matches `supabase/functions/scholarpilot-background-agent/index.ts` byte-for-byte.

Version 9 (verified 2 January 2027; deployed source matches the tracked repository source byte-for-byte):
- accepts a verified signed-in Supabase JWT for a manual run and limits that run to the signed-in user's profile;
- accepts a separate shared secret for scheduled server-side Cron runs;
- searches with Tavily, searches again for likely provider pages, and extracts page text;
- uses OpenAI `gpt-4.1-mini` to assess each lead against the saved profile and writes `Likely eligible`, `Needs verification`, or `Likely not eligible` with reasons and missing facts.

The second search is a discovery step, not a cryptographic or domain-ownership check. Treat every label as an AI screening result and confirm current requirements and deadlines on the provider's official site. If OpenAI is missing or its assessment fails, the agent falls back to `Needs verification`.

### Edge Function secrets

In Supabase Dashboard → Edge Functions → `scholarpilot-background-agent` → Secrets, configure:
- `TAVILY_API_KEY` — required for live search and page extraction.
- `OPENAI_API_KEY` — required for AI eligibility assessment. Without a working key, the search may still save leads, but they will be marked `Needs verification`.
- `SCHOLARPILOT_AGENT_SECRET` — required for the scheduled Cron route only. Generate a long random value locally; do not send it in chat or commit it to GitHub.
- Supabase automatically provides `SUPABASE_URL`. The function accepts the Supabase-provided `SUPABASE_SERVICE_ROLE_KEY` or `SUPABASE_SECRET_KEYS.default` for server-side REST access. Never copy either privileged key into Streamlit or GitHub.

The current Streamlit app's manual matching button sends the signed-in user's Supabase JWT. It does **not** need the shared agent secret. The shared secret is used by Cron.

### Daily Cron schedule

The connected project already has the job `scholarpilot-daily-global-search` at `0 6 * * *` (06:00 UTC). It is currently **paused** (`active = false`) to prevent unapproved Tavily/OpenAI API usage. Do not create a duplicate.

The job reads these two names from Supabase Vault:
- `scholarpilot_agent_url` — `https://uikooufggwimriivirrx.supabase.co/functions/v1/scholarpilot-background-agent`
- `scholarpilot_agent_secret` — the exact same value as Edge Function secret `SCHOLARPILOT_AGENT_SECRET`

If either Vault entry is missing or empty, the job intentionally skips the HTTP call. A Cron run can still be marked `succeeded` because the SQL command completed; that does not prove the Edge Function ran.

**Connected-project check on 1 January 2027:** the Cron job exists and is active, but neither required Vault secret name was present. The `net._http_response` table had zero responses in the previous seven days. The daily job therefore is not yet wired to call the Edge Function. Add both Vault entries above and confirm a later HTTP response/function log before treating background discovery as active.

**Follow-up check on 2 January 2027:** both required Vault secret names are present (created on 1 January at 18:56 UTC and 19:15 UTC; secret values were not read). The latest recorded Cron run was 1 January at 06:00 UTC. The job was paused before the 2 January scheduled execution with `cron.alter_job(1, active := false)`; a fresh query verified `active = false`. There were zero `net._http_response` rows in the previous seven days and no Edge Function request logs for this function. The Vault values were not read, and the connected tools could not verify that the Vault shared secret matches the Edge Function's `SCHOLARPILOT_AGENT_SECRET`. No Tavily/OpenAI request was manually triggered. Keep the job paused until the owner explicitly approves possible provider charges. After approval, resume the existing job (do not create a duplicate) with `select cron.alter_job(1, active := true);`, then verify a new HTTP response and Edge Function log before claiming scheduled discovery works.

For a different Supabase project only, enable `pg_cron` and `pg_net`, then schedule:

```sql
select cron.schedule(
  'scholarpilot-daily-global-search',
  '0 6 * * *',
  $$
  select case
    when exists (
      select 1 from vault.decrypted_secrets
      where name = 'scholarpilot_agent_url' and decrypted_secret <> ''
    )
    and exists (
      select 1 from vault.decrypted_secrets
      where name = 'scholarpilot_agent_secret' and decrypted_secret <> ''
    )
    then net.http_post(
      url := (select decrypted_secret from vault.decrypted_secrets where name = 'scholarpilot_agent_url'),
      headers := jsonb_build_object(
        'Content-Type', 'application/json',
        'x-agent-secret', (select decrypted_secret from vault.decrypted_secrets where name = 'scholarpilot_agent_secret')
      ),
      body := jsonb_build_object('source', 'daily_cron')
    )
    else null
  end;
  $$
);
```

To stop daily runs:
```sql
select cron.unschedule('scholarpilot-daily-global-search');
```

After configuring Vault, verify the request in `net._http_response` and the Edge Function logs. Do not share secret values in screenshots or chat.

### Developer Assistant status

The in-app Developer Assistant is currently a private task desk backed by `public.developer_tasks`; it is **not** a GitHub coding worker. It does not run tests, write code, create pull requests, or deploy. `ADMIN_EMAILS` currently hides/restricts the page in the Streamlit UI only; the database policy lets each authenticated user manage their own task rows. Any future worker must enforce the admin allowlist server-side before processing tasks and must use narrowly scoped GitHub permissions.