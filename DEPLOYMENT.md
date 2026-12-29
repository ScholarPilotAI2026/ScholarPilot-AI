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


## Autonomous background scholarship discovery (new)
The Supabase Edge Function `scholarpilot-background-agent` is deployed. It searches saved student profiles, collects Tavily web results, stores deduplicated source leads in `opportunities`, and writes in-app alert messages. It does not submit external applications or certify eligibility.

### Configure function secrets
In Supabase Dashboard → Edge Functions → `scholarpilot-background-agent` → Secrets (or project Edge Function secrets), set:
- `TAVILY_API_KEY` — your Tavily key
- `OPENAI_API_KEY` — optional; enables AI result digest
- `SCHOLARPILOT_AGENT_SECRET` — generate a long random secret and put the same value in Streamlit Cloud → app → Settings → Secrets
Supabase automatically provides `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` to Edge Functions. Never paste the service-role key into Streamlit, GitHub, or chat.

### Trigger from app
The Overview page has **Run worldwide scholarship matching now**. It calls the deployed Edge Function using the shared agent secret. If that secret is missing or mismatched, the app displays a configuration error.

### Schedule automatic daily runs (Supabase SQL Editor)
Enable the `pg_cron` and `pg_net` extensions in Supabase Database → Extensions. Store two secrets in Supabase Vault (Dashboard → Vault):
- `scholarpilot_agent_url`: `https://uikooufggwimriivirrx.supabase.co/functions/v1/scholarpilot-background-agent`
- `scholarpilot_agent_secret`: same long random value as `SCHOLARPILOT_AGENT_SECRET` in Streamlit and the Edge Function

The daily Cron job has already been created in the connected Supabase project for 06:00 UTC. It checks for both Vault secrets each run and only calls the function once they are present. For another Supabase project, run the schedule SQL below. In the current project, do not create a duplicate job.

```sql
select cron.schedule(
  'scholarpilot-daily-global-search',
  '0 6 * * *',
  $$
  select net.http_post(
    url := (select decrypted_secret from vault.decrypted_secrets where name = 'scholarpilot_agent_url'),
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'x-agent-secret', (select decrypted_secret from vault.decrypted_secrets where name = 'scholarpilot_agent_secret')
    ),
    body := jsonb_build_object('source', 'daily_cron')
  );
  $$
);
```
To stop daily runs:
```sql
select cron.unschedule('scholarpilot-daily-global-search');
```

Background discovery only runs for profiles with a saved target degree and study field. Each match is a web lead: users must verify eligibility and deadlines on the provider's official site. Application submission remains manual and requires the student's own approval/identity verification.


### Finish agent secret wiring (required once)
1. Generate a long random secret on your own device (do not send it in ChatGPT or GitHub).
2. Add the same value as `SCHOLARPILOT_AGENT_SECRET` in Streamlit Cloud → ScholarPilot AI → Settings → Secrets.
3. Add the same value in Supabase → Edge Functions → `scholarpilot-background-agent` → Secrets as `SCHOLARPILOT_AGENT_SECRET`. Add `TAVILY_API_KEY` there too, and `OPENAI_API_KEY` if you want AI summaries.
4. In Supabase Dashboard → Vault, create these two secrets:
   - Name: `scholarpilot_agent_url`, value: `https://uikooufggwimriivirrx.supabase.co/functions/v1/scholarpilot-background-agent`
   - Name: `scholarpilot_agent_secret`, value: the same long random secret from step 1
5. The scheduled daily job is enabled at 06:00 UTC. Once Vault and function secrets match, the job can call the background agent. The app's manual Run button can also trigger it.

The function has been deployed and the daily Cron job is active, but the secure shared secret and provider keys must be set in the dashboards above before it can successfully search in the background. No API keys should be committed to this repository.
