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
