# ScholarPilot AI — Full Project Package

A mobile-friendly Streamlit study-abroad planning workspace with Supabase authentication, student profile, private document vault, AI research and drafting, scholarship/university live search integration, eligibility analysis, and application tracking.

## Important truth about automation
This project researches, matches, organizes and prepares application materials. It **does not automatically submit applications to every university portal**. Portal automation varies by provider and often requires user login, CAPTCHA, identity checks, fees or a final declaration. The app requires the student's review and approval; always submit through the official provider unless a specifically supported and tested integration exists.

## Files
- `app.py` — main app
- `requirements.txt` — Python dependencies
- `supabase_setup.sql` — tables, row-level security and private storage policies
- `.streamlit/secrets.toml.example` — example secrets (do not commit actual secrets)
- `DEPLOYMENT.md` — setup and deployment guide

## Deploy
1. Keep your existing GitHub repo and Streamlit Cloud app.
2. Replace the repo's `app.py` with this one and commit.
3. Add/update dependencies in `requirements.txt` (the upgraded profile uses `pycountry` for a full country list).
4. In Supabase SQL Editor, run `supabase_setup.sql`. It uses `ADD COLUMN IF NOT EXISTS` for profile expansion.
5. Confirm the `user-documents` storage bucket is private and policies are installed. The app defaults to this bucket; if your Streamlit Secrets sets `SUPABASE_DOC_BUCKET`, use that exact bucket name and make sure matching private Storage policies exist.
6. In Streamlit Cloud → App → Settings → Secrets, set:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY` (publishable/anon client key only)
   - `OPENAI_API_KEY` (optional but required for AI drafting/matching)
   - `TAVILY_API_KEY` (optional but required for live web search)
   - `SUPABASE_DOC_BUCKET = "private-documents"`
   - `ADMIN_EMAILS = "your-admin-email@example.com"` (optional)
7. Reboot app.

## API key safety
Never commit API keys to GitHub, paste them into public code, or share them in chat. Use Streamlit Secrets. Use only Supabase publishable/anon key in client app; never use service-role key in this app.

## Live search
Tavily API provides search results; AI summarizes them and must distinguish sourced facts from unknowns. Verify deadlines and eligibility on official provider sites. Live search is not a complete scholarship database or guarantee of accuracy.

## Document privacy
The Storage bucket must remain private. Files are stored under `{auth.uid()}/...`; signed links expire quickly. Upload only documents you are comfortable storing in the configured service and review the service privacy/security terms.

## Current Supabase profile fields
The app supports guided profile selections for nationality, residence, education, target degree, field, destinations, funding preference, grade format, graduation year, and language test, plus existing free-text details. Run the updated `supabase_setup.sql` to add the `grades_type` and `language_test` fields.

## Troubleshooting
- `Profile save failed`: run SQL setup and ensure RLS policies are active.
- `Storage upload failed`: confirm private bucket exists and storage policies allow authenticated users only in their own folder.
- AI disabled: add OpenAI key in Streamlit Secrets.
- Search not live: add Tavily key in Streamlit Secrets.
- Login email confirmation: verify email or adjust Supabase Auth email-confirmation settings as desired.
