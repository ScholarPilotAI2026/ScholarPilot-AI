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
2. Connect your existing Streamlit Cloud app to this repository and set `app.py` as the app entrypoint.
3. Add/update dependencies in `requirements.txt` (the upgraded profile uses `pycountry` for a full country list).
4. In Supabase SQL Editor, run `supabase_setup.sql`. It uses `ADD COLUMN IF NOT EXISTS` for profile expansion.
5. Confirm the `user-documents` storage bucket is private and policies are installed. The app defaults to this bucket; if your Streamlit Secrets sets `SUPABASE_DOC_BUCKET`, use that exact bucket name and make sure matching private Storage policies exist.
6. In Streamlit Cloud → App → Settings → Secrets, set:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY` (publishable/anon client key only)
   - `OPENAI_API_KEY` (optional but required for AI drafting/matching)
   - `TAVILY_API_KEY` (optional but required for live web search)
   - `SUPABASE_DOC_BUCKET = "user-documents"`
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


## Account recovery and credential changes
The app includes a **Forgot your password?** email recovery request on the sign-in screen and signed-in Settings controls to change password or request an email-address change. Supabase sends email-change confirmations; the new address is not active until its confirmation step completes.

For the password-reset email to return users to the app's secure reset screen:
1. In Supabase Dashboard → Authentication → URL Configuration, set **Site URL** to the deployed Streamlit app URL: \`https://scholarpilot-ai-pbepw7zei9hxlazvz6r3xb.streamlit.app/\` and allow that URL as a redirect.
2. In Authentication → Email Templates → **Reset Password**, use a link that passes the recovery token hash back to Streamlit, e.g.:
   \`<a href="{{ .SiteURL }}/?token_hash={{ .TokenHash }}&type=recovery">Reset password</a>\`
3. Save the template and ensure Supabase Auth email delivery is configured. Users request a reset, open the email link, then set a new password in ScholarPilot.



## Autonomous background scholarship discovery
- Supabase Edge Function: `scholarpilot-background-agent` (deployed version 9 in the connected project (verified 2 January 2027; deployed source matches the tracked source byte-for-byte); source is tracked at `supabase/functions/scholarpilot-background-agent/index.ts`).
- Manual runs from the signed-in app use the user's Supabase JWT and are scoped to that user's profile. The scheduled Cron route uses a separate shared secret stored in Supabase Edge Function Secrets and Vault.
- The agent searches with Tavily, performs a second search to locate provider pages, extracts page text, and uses OpenAI to produce cautious eligibility-screening labels and reasons.
- Eligibility labels are AI screening only, not official decisions. The code does not independently prove that every secondary search result belongs to the scholarship provider; students must open and verify the official provider page.
- If OpenAI is not configured or assessment fails, results fall back to `Needs verification`; the search may still save leads.
- The connected project's daily Cron job is configured for 06:00 UTC but is currently paused to avoid unapproved Tavily/OpenAI API usage. Resume it only after explicit budget approval; see [DEPLOYMENT.md](DEPLOYMENT.md) for the verified state.

