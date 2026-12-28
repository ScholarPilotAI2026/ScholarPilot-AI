# Deployment guide

## Streamlit Cloud
1. Upload/commit `app.py` and `requirements.txt` to your repository.
2. Add `supabase_setup.sql` to repo for reference, then run its contents in Supabase SQL Editor.
3. Open Streamlit Cloud app settings → Secrets and add (TOML):
```toml
SUPABASE_URL = "https://YOUR_PROJECT.supabase.co"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
TAVILY_API_KEY = "YOUR_TAVILY_API_KEY"
SUPABASE_DOC_BUCKET = "private-documents"
ADMIN_EMAILS = "admin@example.com"
```
4. Save secrets, reboot app.

## Get optional API keys
- OpenAI: https://platform.openai.com/api-keys (AI drafting, matching, and assistant)
- Tavily: https://tavily.com/ (live web search)

## Supabase
- Project URL and publishable/anon key: Supabase Project Settings → API.
- Run `supabase_setup.sql` in SQL Editor.
- Storage bucket `private-documents` must be private.
- Do not use service_role key in Streamlit.

## Use the app
1. Sign up/sign in.
2. Complete My Student Profile.
3. Upload docs in Document Vault.
4. Search globally and save opportunities.
5. Analyze eligibility.
6. Prepare materials in Application Workbench.
7. Review and approve drafts; track applications.
8. Submit on official portal yourself unless a verified provider integration explicitly supports submission.
