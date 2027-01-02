import os, json, uuid, hashlib, mimetypes
from datetime import date, datetime
from pathlib import Path

import streamlit as st
from supabase import create_client, Client

st.set_page_config(page_title="ScholarPilot AI | 2027", page_icon="assets/scholarpilot_app_icon.png", layout="wide")
st.markdown("""<style>
:root{color-scheme:dark;--sp-text:#f8fafc;--sp-muted:#d0d8e5;--sp-accent:#4d9cff}
.stApp{background:radial-gradient(ellipse at 10% 0%,#172033 0%,#090b10 50%,#050609 100%);color:var(--sp-text)}
.stApp,.stApp p,.stApp li,.stApp label,.stApp span,.stApp div{color:inherit}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#10141d,#080a0f);border-right:1px solid #252b39}
[data-testid="stSidebar"] *{color:#f1f5f9!important}
.block-container{max-width:1440px;padding-top:2rem}
h1,h2,h3,h4{font-weight:800!important;letter-spacing:-.035em;color:#fff!important}
p,li,.stMarkdown,.stCaption,.sp-muted{color:#d0d8e5!important}
small,[data-testid="stCaptionContainer"]{color:#c0cad9!important}
[data-testid="stMetric"],[data-testid="stVerticalBlockBorderWrapper"]{background:#111722;border:1px solid #293345;border-radius:16px;padding:1rem}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:#f8fafc!important}
input,textarea,[data-baseweb="select"] *{color:#f8fafc!important}
input::placeholder,textarea::placeholder{color:#aab7ca!important;opacity:1}
.stButton>button,.stFormSubmitButton>button{border-radius:12px;min-height:2.7rem;font-weight:700;transition:all .16s ease;background:#1b2637;color:#fff;border:1px solid #4b5d77}
.stButton>button:hover,.stFormSubmitButton>button:hover{transform:translateY(-1px);border-color:var(--sp-accent);box-shadow:0 5px 20px #0005;color:#fff}
[data-testid="stAlert"]{color:#fff}
/* Keep Streamlit alerts dark and high contrast */
[data-testid="stAlert"],[data-testid="stAlert"]>div{background:#111827!important;border:1px solid #35445a!important;border-radius:14px!important;color:#f8fafc!important}
[data-testid="stAlert"] p,[data-testid="stAlert"] span,[data-testid="stAlert"] div{color:#f8fafc!important}
[data-testid="stNotification"],[data-testid="stToast"]{background:#111827!important;color:#f8fafc!important}
[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stMultiSelect"] [data-baseweb="select"]>div{background:#101827!important;color:#f8fafc!important}
[data-testid="stSelectbox"] [data-baseweb="select"] input,[data-testid="stMultiSelect"] [data-baseweb="select"] input{background:#101827!important;color:#f8fafc!important}
[data-testid="stSelectbox"] [data-baseweb="select"] svg,[data-testid="stMultiSelect"] [data-baseweb="select"] svg{fill:#f8fafc!important}
[data-testid="stProgress"] label{color:#f1f5f9!important}
.sp-hero{padding:1.7rem;border:1px solid #293345;border-radius:20px;background:linear-gradient(120deg,#141c2b,#0d1119);margin-bottom:1.2rem}
.sp-kicker{color:var(--sp-accent);font-weight:750;text-transform:uppercase;letter-spacing:.12em;font-size:.75rem}
.sp-muted{color:#d0d8e5!important}

/* Force readable contrast in every form field, including login and file labels */
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,[data-testid="stTimeInput"] input{background:#101827!important;color:#f8fafc!important;border:1px solid #53627a!important;caret-color:#fff!important}
[data-testid="stTextInput"] input:focus,[data-testid="stTextArea"] textarea:focus{border-color:var(--sp-accent)!important;box-shadow:0 0 0 1px var(--sp-accent)!important}
[data-testid="stTextInput"] input:-webkit-autofill,[data-testid="stTextInput"] input:-webkit-autofill:hover,[data-testid="stTextInput"] input:-webkit-autofill:focus{-webkit-text-fill-color:#f8fafc!important;box-shadow:0 0 0 1000px #101827 inset!important}
[data-baseweb="select"]>div{background:#101827!important;border-color:#53627a!important;color:#f8fafc!important}
[data-baseweb="select"] input,[data-baseweb="select"] span,[data-baseweb="select"] div{color:#f8fafc!important}
[data-baseweb="popover"],[role="listbox"],[role="option"]{background:#101827!important;color:#f8fafc!important}
[data-testid="stFileUploader"] section,[data-testid="stFileUploader"] section>div{background:#101827!important;color:#f8fafc!important;border-color:#53627a!important}
[data-testid="stFileUploader"] small,[data-testid="stFileUploader"] span,[data-testid="stFileUploader"] button{color:#f8fafc!important}
[data-testid="stWidgetLabel"] p,[data-testid="stWidgetLabel"] label{color:#f1f5f9!important;font-weight:650!important}

/* Extra high-contrast coverage for Streamlit profile form wrappers */
[data-testid="stTextInput"]>div,[data-testid="stTextArea"]>div,[data-testid="stNumberInput"]>div,[data-testid="stDateInput"]>div{background:#101827!important;border-color:#53627a!important}
[data-testid="stWidget"] [data-baseweb="select"]>div,[data-testid="stWidget"] [data-baseweb="input"]>div,[data-testid="stWidget"] [data-baseweb="textarea"]>div{background:#101827!important;color:#f8fafc!important}
[data-testid="stWidget"] [data-baseweb="tag"]{background:#26364b!important;color:#fff!important}
/* Unified dark theme for profile widgets and upload controls */
[data-testid="stWidget"] input,[data-testid="stWidget"] textarea{background-color:#101827!important;color:#f8fafc!important;border:1px solid #53627a!important;-webkit-text-fill-color:#f8fafc!important}
[data-testid="stWidget"] [data-baseweb="select"]>div,[data-testid="stWidget"] [data-baseweb="input"]>div,[data-testid="stWidget"] [data-baseweb="textarea"]>div,[data-testid="stWidget"] [data-baseweb="datepicker"]>div{background:#101827!important;color:#f8fafc!important;border:1px solid #53627a!important}
[data-testid="stWidget"] [data-baseweb="select"] div,[data-testid="stWidget"] [data-baseweb="select"] span{color:#f8fafc!important}
[data-testid="stWidget"] [data-baseweb="checkbox"] label,[data-testid="stWidget"] [data-baseweb="radio"] label{color:#f1f5f9!important}
[data-testid="stWidget"] [data-baseweb="slider"] [role="slider"]{background:var(--sp-accent)!important}
[data-testid="stFileUploader"] button{background:#1b2637!important;color:#f8fafc!important;border:1px solid #53627a!important;border-radius:10px!important;font-weight:700!important}
[data-testid="stFileUploader"] button:hover{background:#26364b!important;border-color:var(--sp-accent)!important}
[data-testid="stFileUploader"] [data-testid="stFileUploaderDropzone"]{background:#101827!important;border:1px dashed #53627a!important;color:#f8fafc!important}
[data-testid="stFileUploader"] [data-testid="stFileUploaderDropzone"] *{color:#f1f5f9!important}
[data-testid="stDateInput"] button,[data-testid="stTimeInput"] button{background:#1b2637!important;color:#f8fafc!important}
[data-testid="stWidget"] [data-baseweb="select"] svg{fill:#f8fafc!important}

/* Mobile dark mode: force native controls, select menus, date calendars, and popovers dark. */
.stApp{color-scheme:dark!important}
.stApp input,.stApp textarea,.stApp select,.stApp option{background-color:#101827!important;color:#f8fafc!important;-webkit-text-fill-color:#f8fafc!important;border-color:#53627a!important;color-scheme:dark!important}
.stApp [data-testid^="st"] [data-baseweb="select"]>div,
.stApp [data-testid^="st"] [data-baseweb="input"]>div,
.stApp [data-testid^="st"] [data-baseweb="textarea"]>div,
.stApp [data-testid^="st"] [data-baseweb="datepicker"]>div,
.stApp [data-testid^="st"] [data-baseweb="calendar"]{background:#101827!important;color:#f8fafc!important;border-color:#53627a!important}
.stApp [data-baseweb="popover"]>div,.stApp [data-baseweb="menu"]>div,
.stApp [role="listbox"],.stApp [role="option"],.stApp [role="dialog"],
.stApp [data-baseweb="calendar"] [role="grid"]{background:#101827!important;color:#f8fafc!important}
.stApp [role="option"]:hover,.stApp [role="option"][aria-selected="true"],
.stApp [data-baseweb="calendar"] button:hover{background:#26364b!important;color:#fff!important}
.stApp [data-testid="stDateInput"] button,.stApp [data-testid="stTimeInput"] button,
.stApp [data-baseweb="datepicker"] button{background:#1b2637!important;color:#f8fafc!important;border-color:#53627a!important}
.stApp [data-testid="stWidget"] label,.stApp [data-testid="stWidgetLabel"] *{color:#f1f5f9!important}
</style>""",unsafe_allow_html=True)
theme=st.sidebar.selectbox("Accent theme",["Black + Electric Blue","Black + Crimson Red","Black + Gold Yellow"],key="sp_theme")
accent={"Black + Electric Blue":"#4d9cff","Black + Crimson Red":"#ff465e","Black + Gold Yellow":"#f4c542"}[theme]
st.markdown(f"<style>:root{{--sp-accent:{accent};}} .sp-kicker{{color:{accent}!important;}}</style>",unsafe_allow_html=True)

# ---------- Configuration ----------
def get_secret(name, default=""):
    """Read a Streamlit secret first, then environment; trim accidental spaces/newlines."""
    try:
        value = st.secrets.get(name, None)
    except Exception:
        value = None
    if value is None or str(value).strip() == "":
        value = os.getenv(name, default)
    return str(value or default).strip()

SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_KEY = get_secret("SUPABASE_ANON_KEY")
OPENAI_API_KEY = get_secret("OPENAI_API_KEY")
TAVILY_API_KEY = get_secret("TAVILY_API_KEY")
SCHOLARPILOT_AGENT_SECRET = get_secret("SCHOLARPILOT_AGENT_SECRET")
DOC_BUCKET = get_secret("SUPABASE_DOC_BUCKET", "user-documents")
ADMIN_EMAILS = [x.strip().lower() for x in get_secret("ADMIN_EMAILS", "").split(",") if x.strip()]

def sb_client():
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None
    try:
        return create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        st.error(f"Supabase configuration error: {e}")
        return None

# Keep a client per browser session so the user's JWT survives Streamlit reruns.
# Do not cache one global authenticated client shared by different users.
if "_scholarpilot_sb" not in st.session_state:
    st.session_state["_scholarpilot_sb"] = sb_client()
sb = st.session_state["_scholarpilot_sb"]

def current_user():
    return st.session_state.get("user")

def user_id():
    u = current_user()
    return (u or {}).get("id")

def user_email():
    u = current_user()
    return (u or {}).get("email", "")

def safe_call(fn, fallback=None):
    try:
        return fn()
    except Exception as e:
        st.error(f"Operation failed: {e}")
        return fallback

def table_get(table, filters=None):
    if not sb or not user_id(): return []
    def run():
        q = sb.table(table).select("*")
        for col, val in (filters or {}).items(): q = q.eq(col, val)
        return q.execute().data or []
    return safe_call(run, [])

def table_upsert(table, row):
    if not sb or not user_id(): return False
    row["user_id"] = user_id()
    return safe_call(lambda: (sb.table(table).upsert(row, on_conflict="user_id").execute(), True)[1], False)

def table_insert(table, row):
    if not sb or not user_id(): return False
    row["user_id"] = user_id()
    return safe_call(lambda: (sb.table(table).insert(row).execute(), True)[1], False)

def table_update(table, row_id, changes):
    if not sb or not user_id(): return False
    return safe_call(lambda: (sb.table(table).update(changes).eq("id", row_id).eq("user_id", user_id()).execute(), True)[1], False)

def eligibility_label(details):
    """Read the explicit assessment marker appended by the background agent."""
    details = str(details or "")
    for label in ("Likely eligible", "Needs verification", "Likely not eligible"):
        if f"AUTOMATIC ELIGIBILITY REVIEW: {label}" in details:
            return label
    return "Not assessed yet"

def ai_response(prompt, system="You are ScholarPilot AI, a careful study-abroad planning assistant. Be factual, cite official sources when available, distinguish verified facts from estimates, never claim an application was submitted unless a verified submission tool confirms it. Ask for user approval before external actions."):
    if not OPENAI_API_KEY:
        return "AI is not configured yet. Add OPENAI_API_KEY in Streamlit Secrets. Do not put secret keys in GitHub or share them in chat."
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        r = client.responses.create(model="gpt-4.1-mini", input=[{"role":"system","content":system},{"role":"user","content":prompt}])
        return r.output_text
    except Exception as e:
        return f"AI request failed: {e}"

def web_search(query):
    if not TAVILY_API_KEY:
        return {"error":"Tavily key is missing. In Streamlit Cloud → ScholarPilot AI → Settings → Secrets, add TAVILY_API_KEY = \"your_key\" (without any section header), save, then reboot."}
    try:
        import requests
        r=requests.post(
            "https://api.tavily.com/search",
            json={"api_key":TAVILY_API_KEY,"query":query,"search_depth":"advanced","max_results":8,"include_answer":True},
            timeout=30
        )
        if r.status_code in (401,403):
            return {"error":"Tavily rejected the key (401/403). Check that it is current, copied fully, and has access; replace it in Streamlit Secrets and reboot."}
        if r.status_code == 429:
            return {"error":"Tavily rate limit or quota reached (429). Check your Tavily plan/usage and try again later."}
        if not r.ok:
            return {"error":f"Tavily request failed (HTTP {r.status_code}). Check Tavily service/usage and try again."}
        return r.json()
    except requests.exceptions.Timeout:
        return {"error":"Tavily search timed out. Check your internet connection and try again."}
    except Exception as e:
        return {"error":f"Tavily connection error: {type(e).__name__}. Check app logs if this continues."}

def run_background_agent():
    """Trigger the matcher with the signed-in user's Supabase JWT; no shared secret needed."""
    if not sb or not SUPABASE_URL or not SUPABASE_KEY:
        return {"error":"Supabase connection is missing. Please sign in again and check the app's Supabase settings."}
    try:
        import requests
        session = sb.auth.get_session()
        access_token = getattr(session, "access_token", None) if session else None
        if not access_token:
            return {"error":"Your sign-in session expired. Sign out, sign in again, then retry scholarship matching."}
        response=requests.post(
            f"{SUPABASE_URL.rstrip('/')}/functions/v1/scholarpilot-background-agent",
            headers={"Content-Type":"application/json","apikey":SUPABASE_KEY,"Authorization":f"Bearer {access_token}"},
            json={"source":"user_button"},
            timeout=90,
        )
        if not response.ok:
            return {"error":f"Agent returned HTTP {response.status_code}: {response.text[:600]}. If this persists, refresh your login and retry."}
        return response.json()
    except Exception as e:
        return {"error":f"Could not contact background agent: {type(e).__name__}. Refresh your login and try again."}

def official_search_prompt(query, profile):
    return f"""Find study-abroad scholarships/universities matching this student.
Student profile: {json.dumps(profile, ensure_ascii=False)}
Search request: {query}
Return structured concise results: opportunity/university name, country, degree level, field, funding, eligibility, deadline (say unknown if unverified), official application/source URL, documents needed, match rationale, and verification notes.
Prioritize official university, government, and scholarship-provider sources. Never invent deadlines or eligibility. If search results are provided, base facts on them and flag anything not confirmed."""

# Handle a Supabase recovery link that returns token_hash/type in the app URL.
try:
    recovery_token=st.query_params.get("token_hash")
    recovery_type=st.query_params.get("type")
    if recovery_token and recovery_type=="recovery" and sb:
        verified=sb.auth.verify_otp({"token_hash":recovery_token,"type":"recovery"})
        recovery_user=verified.user
        st.session_state.user=recovery_user.model_dump() if hasattr(recovery_user,"model_dump") else {"id":recovery_user.id,"email":recovery_user.email}
        st.session_state["password_recovery_mode"]=True
        st.query_params.clear()
except Exception as recovery_error:
    st.error("This password reset link is invalid or expired. Request a fresh reset email and try again.")

# ---------- Auth ----------
def auth_page():
    st.title("🎓 ScholarPilot AI")
    st.subheader("Your AI study-abroad planning agent")
    if not sb:
        st.error("Connect Supabase first. Add SUPABASE_URL and SUPABASE_ANON_KEY in Streamlit Secrets.")
        st.code('SUPABASE_URL = "https://YOUR_PROJECT.supabase.co"\nSUPABASE_ANON_KEY = "YOUR_PUBLISHABLE_OR_ANON_KEY"')
        st.stop()
    tab1, tab2 = st.tabs(["Sign in", "Create account"])
    with tab1:
        email=st.text_input("Email", key="login_email")
        password=st.text_input("Password", type="password", key="login_password")
        if st.button("Sign in", type="primary", key="signin_btn"):
            try:
                res=sb.auth.sign_in_with_password({"email":email.strip(),"password":password})
                st.session_state.user=res.user.model_dump() if hasattr(res.user,"model_dump") else {"id":res.user.id,"email":res.user.email}
                st.rerun()
            except Exception as e: st.error(f"Sign-in failed: {e}")
        with st.expander("Forgot your password?"):
            st.write("Enter your account email and Supabase will send a secure password-reset email.")
            recovery_email=st.text_input("Account email",key="recovery_email")
            if st.button("Send password reset email",key="recovery_send"):
                if not recovery_email.strip():
                    st.warning("Enter your email address first.")
                else:
                    try:
                        sb.auth.reset_password_for_email(recovery_email.strip())
                        st.success("If this email belongs to an account, a password-reset email has been sent. Check your inbox and spam folder, then follow the secure link.")
                    except Exception as e:
                        st.error(f"Could not request password reset: {e}")
    with tab2:
        email2=st.text_input("Email address", key="signup_email")
        password2=st.text_input("Create password (8+ characters)", type="password", key="signup_password")
        password_confirm=st.text_input("Confirm password",type="password",key="signup_confirm_password")
        if st.button("Create account",key="signup_btn"):
            if len(password2)<8:
                st.warning("Use a password with at least 8 characters.")
            elif password2!=password_confirm:
                st.warning("The passwords do not match.")
            else:
                try:
                    res=sb.auth.sign_up({"email":email2.strip(),"password":password2})
                    st.success("Account created. Check your email to confirm your address if confirmation is enabled, then sign in.")
                except Exception as e: st.error(f"Sign-up failed: {e}")

if st.session_state.get("password_recovery_mode") and current_user():
    st.title("🔐 Reset your ScholarPilot password")
    st.write("Choose a new password to finish recovering your account.")
    recovery_new=st.text_input("New password (8+ characters)",type="password",key="recovery_new_password")
    recovery_confirm=st.text_input("Confirm new password",type="password",key="recovery_confirm_password")
    if st.button("Save new password",type="primary",key="recovery_save_password"):
        if len(recovery_new)<8:
            st.warning("Use a password with at least 8 characters.")
        elif recovery_new!=recovery_confirm:
            st.warning("The passwords do not match.")
        else:
            try:
                sb.auth.update_user({"password":recovery_new})
                st.session_state["password_recovery_mode"]=False
                st.success("Password reset successfully. You can now use your new password.")
                st.rerun()
            except Exception as e:
                st.error(f"Could not reset password: {e}")
    st.stop()

if not current_user():
    auth_page()
    st.stop()

# ---------- Navigation & guided onboarding ----------
profile_rows=table_get("profiles", {"user_id":user_id()})
profile=profile_rows[0] if profile_rows else {}
docs_for_onboarding=table_get("documents")
pages=["Overview","My Student Profile","Document Vault","Find Scholarships & Universities","My Scholarships","Eligibility & Matching","Application Workbench","Application Tracker","AI Study-Abroad Agent","Developer Assistant","Notifications","Settings / Admin"]
default_page=1 if not profile else (2 if not docs_for_onboarding else 0)
if st.session_state.pop("_go_profile",False): default_page=1
if st.session_state.pop("_go_vault",False): default_page=2
if st.session_state.pop("_go_saved",False): default_page=4
st.sidebar.title("🎓 ScholarPilot AI")
st.sidebar.caption(f"Signed in: {user_email()}")
page=st.sidebar.radio("Workspace", pages, index=default_page)
try:
    unread_count=len([n for n in (sb.table("notifications").select("id").eq("user_id",user_id()).eq("is_read",False).execute().data or [])])
except Exception:
    unread_count=0
st.sidebar.info(f"🔔 Notifications · {unread_count} unread")
if st.sidebar.button("Sign out"):
    try: sb.auth.sign_out()
    except: pass
    st.session_state.user=None
    st.session_state["_scholarpilot_sb"] = sb_client()
    st.rerun()

# ---------- Pages ----------
if page=="Overview":
    st.title("Your study-abroad command center")
    st.write("ScholarPilot researches opportunities, organizes your documents, prepares application materials, and keeps you in control.")
    c1,c2,c3=st.columns(3)
    c1.metric("Saved opportunities",len(table_get("opportunities")))
    c2.metric("Applications",len(table_get("applications")))
    c3.metric("Documents",len(table_get("documents")))
    if not profile:
        st.warning("Welcome! Start by completing your student profile so ScholarPilot can personalize your search.")
        if st.button("Start guided student profile",type="primary"): st.session_state["_go_profile"]=True; st.rerun()
    else:
        st.success("Profile saved. Upload your documents, then run a worldwide scholarship match.")
        if not docs_for_onboarding: st.info("Next step: open Document Vault to upload the key application documents.")
    st.info("Scholarship alerts and approval prompts can appear in your in-app Notifications message center.")
    if st.button("🤖 Run worldwide scholarship matching now",type="primary"):
        if not profile:
            st.warning("Complete and save your student profile first.")
        else:
            with st.spinner("ScholarPilot is searching and matching opportunities against your saved profile…"):
                agent_result=run_background_agent()
            if agent_result.get("error"): st.error(agent_result["error"])
            else: st.success(f"Background search finished. New opportunities: {agent_result.get('new_opportunities',0)} · Alerts sent: {agent_result.get('alerts_sent',0)}")
            st.rerun()
    st.markdown("**Workflow:** Profile → Secure document vault → Search & match → Prepare paperwork → Review → Your approval → Submit through provider portal.")

elif page=="My Student Profile":
    st.markdown('<div class="sp-hero"><div class="sp-kicker">Your profile · one place, reused everywhere</div><h1>Student profile</h1><p class="sp-muted">Guided choices make scholarship matching easier. Save once and reuse your information.</p></div>',unsafe_allow_html=True)
    try:
        import pycountry
        COUNTRIES=sorted([x.name for x in pycountry.countries])
    except Exception:
        COUNTRIES=["Afghanistan","Albania","Algeria","Argentina","Australia","Austria","Azerbaijan","Bangladesh","Belgium","Brazil","Canada","China","Denmark","Egypt","Finland","France","Germany","India","Indonesia","Iran","Iraq","Ireland","Italy","Japan","Malaysia","Netherlands","New Zealand","Nigeria","Norway","Pakistan","Poland","Portugal","Qatar","Saudi Arabia","South Africa","South Korea","Spain","Sweden","Switzerland","Turkey","United Arab Emirates","United Kingdom","United States"]
    EDUCATION=["SSC / Matric","HSSC / FSc / Intermediate","Diploma / Associate degree","Bachelor's degree","Master's degree","MPhil / MS","PhD","Postdoctoral","Other"]
    DEGREES=["Bachelor's","Master's","MPhil / MS","PhD","Postdoctoral","Diploma / Certificate","Short course","Other"]
    FIELDS=["Computer Science & IT","Engineering","Medicine & Health Sciences","Business & Management","Economics & Finance","Natural Sciences","Mathematics & Statistics","Social Sciences","Arts & Humanities","Law & International Relations","Education","Agriculture & Food Sciences","Architecture & Design","Media & Communication","Environmental Studies","Other"]
    TESTS=["None yet","IELTS","TOEFL iBT","Duolingo English Test","PTE Academic","Cambridge English","Other"]
    FUNDING=["Fully funded","Full tuition scholarship","Partial tuition scholarship","Stipend / living-cost support","Any funding","Self-funded"]
    def idx(opts,val): return opts.index(val) if val in opts else 0
    with st.form("profile_form_2027"):
        st.subheader("Identity & location")
        full_name=st.text_input("Full legal name",profile.get("full_name",""))
        email=st.text_input("Contact email",profile.get("contact_email",user_email()))
        nationality=st.selectbox("Nationality",COUNTRIES,index=idx(COUNTRIES,profile.get("country","Pakistan")))
        residence=st.selectbox("Current country of residence",COUNTRIES,index=idx(COUNTRIES,profile.get("residence","Pakistan")))
        st.subheader("Education")
        current_education=st.selectbox("Current / highest qualification",EDUCATION,index=idx(EDUCATION,profile.get("current_education","HSSC / FSc / Intermediate")))
        study_level=st.selectbox("Target degree",DEGREES,index=idx(DEGREES,profile.get("study_level","Master's")))
        grades_type=st.selectbox("Grade format",["Percentage (%)","GPA (4.0 scale)","CGPA (10.0 scale)","Letter grades","Other"],index=idx(["Percentage (%)","GPA (4.0 scale)","CGPA (10.0 scale)","Letter grades","Other"],profile.get("grades_type","Percentage (%)")))
        grades=st.text_input("Grades / GPA",profile.get("grades",""))
        years=["Not sure"]+[str(y) for y in range(1990,2036)]
        graduation_year=st.selectbox("Expected / completed graduation year",years,index=idx(years,str(profile.get("graduation_year","Not sure"))))
        st.subheader("Study goals & preferences")
        field=st.selectbox("Intended field / major",FIELDS,index=idx(FIELDS,profile.get("field_of_study","Computer Science & IT")))
        destination_aliases={"UK":"United Kingdom","USA":"United States","US":"United States"}
        destination_text=profile.get("destinations") or "Germany, United Kingdom, United States"
        destination_defaults=list(dict.fromkeys(destination_aliases.get(x.strip().upper(),x.strip()) for x in destination_text.split(",") if x.strip()))
        destinations=st.multiselect("Preferred destination countries",COUNTRIES,default=[x for x in destination_defaults if x in COUNTRIES])
        budget=st.selectbox("Funding preference",FUNDING,index=idx(FUNDING,profile.get("budget","Fully funded")))
        language_test=st.selectbox("Language test",TESTS,index=idx(TESTS,profile.get("language_test","None yet")))
        language_scores=st.text_input("Score / planned test date",profile.get("language_scores",""))
        experience=st.text_area("Work, research, volunteering, awards & achievements",profile.get("experience",""))
        goals=st.text_area("Study goals and career plan",profile.get("goals",""))
        constraints=st.text_area("Other preferences or constraints",profile.get("constraints",""))
        submitted=st.form_submit_button("Save complete profile",type="primary")
    filled=sum(bool(x) for x in [full_name,email,nationality,residence,current_education,study_level,grades,field,destinations,budget,goals])
    st.progress(filled/11,text=f"Profile completeness · {filled}/11 key details")
    if submitted:
        row={"user_id":user_id(),"full_name":full_name,"country":nationality,"study_level":study_level,"field_of_study":field,"destinations":", ".join(destinations),"residence":residence,"current_education":current_education,"grades":grades,"grades_type":grades_type,"graduation_year":graduation_year,"budget":budget,"language_test":language_test,"language_scores":language_scores,"experience":experience,"goals":goals,"constraints":constraints,"contact_email":email,"updated_at":datetime.utcnow().isoformat()}
        if table_upsert("profiles",row):
            st.success("Profile saved. Next, upload your application documents in the Document Vault.")
            st.session_state["_go_vault"]=True
            st.rerun()
        else: st.error("Profile save failed. Check Supabase schema and profile policies.")

elif page=="Document Vault":
    st.markdown('<div class="sp-hero"><div class="sp-kicker">Private document center</div><h1>Document vault</h1><p class="sp-muted">Ready-made upload slots. Upload, download, replace, and delete without choosing document categories manually.</p></div>',unsafe_allow_html=True)
    st.caption(f"Private Supabase bucket: {DOC_BUCKET} · PDF, PNG, JPG, DOC, DOCX, TXT")
    education=(profile.get("current_education") or "").lower()
    slots=[("passport","Passport / national ID","Identity document"),("ssc_marksheet","SSC / Matric marksheet","School record"),("ssc_certificate","SSC / Matric certificate","School record"),("fsc_marksheet","FSc / HSSC marksheet","Intermediate record"),("fsc_certificate","FSc / HSSC certificate","Intermediate record")]
    if any(x in education for x in ["bachelor","master","mphil","phd","postdoctoral"]): slots += [("bachelor_transcript","Bachelor's transcript / marksheets","Higher education"),("bachelor_certificate","Bachelor's degree certificate","Higher education")]
    if any(x in education for x in ["master","mphil","phd","postdoctoral"]): slots += [("master_transcript","Master's transcript","Higher education"),("master_certificate","Master's degree certificate","Higher education")]
    slots += [("cv","CV / Resume","Application material"),("language_test","IELTS / TOEFL / language certificate","Language proof"),("recommendation","Recommendation letter(s)","Application material"),("sop","Statement of Purpose / Motivation Letter","Application material"),("financial_proof","Financial proof / sponsor documents","Finance"),("photo","Passport-size photo","Identity"),("other","Other supporting documents","Additional")]
    docs=table_get("documents"); byslot={}
    for d in docs: byslot.setdefault(d.get("category","other"),[]).append(d)
    count=sum(bool(byslot.get(k)) for k,_,_ in slots)
    st.progress(count/len(slots),text=f"{count} of {len(slots)} document categories uploaded")
    for key,title,hint in slots:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(hint)
            for doc in byslot.get(key,[]):
                st.success(doc.get("display_name") or doc.get("file_name","Uploaded"))
                x,y=st.columns(2)
                if x.button("Download",key=f"dl_{doc.get('id')}"):
                    try:
                        signed=sb.storage.from_(DOC_BUCKET).create_signed_url(doc["storage_path"],60); url=signed.get("signedURL") or signed.get("signedUrl")
                        if url: st.link_button("Secure link (60 sec)",url)
                        else: st.error("Could not create link.")
                    except Exception as e: st.error(f"Download failed: {e}")
                if y.button("Delete",key=f"del_{doc.get('id')}"): st.session_state[f"confirm_{doc.get('id')}"]=True
                if st.session_state.get(f"confirm_{doc.get('id')}"):
                    st.warning("Permanently delete this file?")
                    yes,no=st.columns(2)
                    if yes.button("Confirm delete",key=f"yes_{doc.get('id')}",type="primary"):
                        try:
                            sb.storage.from_(DOC_BUCKET).remove([doc["storage_path"]])
                            sb.table("documents").delete().eq("id",doc["id"]).eq("user_id",user_id()).execute()
                            st.session_state.pop(f"confirm_{doc.get('id')}",None); st.success("Deleted."); st.rerun()
                        except Exception as e: st.error(f"Delete failed; database record was kept. {e}")
                    if no.button("Cancel",key=f"no_{doc.get('id')}"): st.session_state.pop(f"confirm_{doc.get('id')}",None); st.rerun()
            upload=st.file_uploader(f"Upload {title}",type=["pdf","png","jpg","jpeg","doc","docx","txt"],key=f"up_{key}")
            label=st.text_input("Optional file label",key=f"label_{key}")
            if upload and st.button(f"Save {title}",key=f"save_{key}",type="primary"):
                path=f"{user_id()}/{uuid.uuid4().hex}_{Path(upload.name).name}"
                try:
                    sb.storage.from_(DOC_BUCKET).upload(path,upload.getvalue(),{"content-type":upload.type or "application/octet-stream","upsert":"false"})
                    ok=table_insert("documents",{"filename":upload.name,"file_name":upload.name,"display_name":label or upload.name,"category":key,"storage_path":path,"mime_type":upload.type,"created_at":datetime.utcnow().isoformat()})
                    if ok: st.success("Uploaded securely."); st.rerun()
                    else: sb.storage.from_(DOC_BUCKET).remove([path]); st.error("Upload rolled back because metadata could not be saved.")
                except Exception as e: st.error(f"Upload failed. Check bucket and Storage policies: {e}")
    st.markdown("### Your next step")
    if docs:
        st.success(f"You have uploaded {len(docs)} document(s). You can start your scholarship matching search now.")
    else:
        st.info("Upload your documents here. When ready, use the button below to start your worldwide scholarship search.")
    if st.button("🌍 START FINDING MY SCHOLARSHIPS",type="primary",key="vault_start_match"):
        if not profile:
            st.warning("Please complete your student profile first.")
        else:
            with st.spinner("ScholarPilot is searching worldwide and matching scholarships to your profile…"):
                agent_result=run_background_agent()
            if agent_result.get("error"): st.error(agent_result["error"])
            else: st.success(f"Search finished. New opportunities: {agent_result.get('new_opportunities',0)}. Open Notifications and saved opportunities to review results.")

    with st.expander("Legacy uploads"):
        for d in docs:
            if d.get("category") not in [k for k,_,_ in slots]: st.write(f"• {d.get('display_name') or d.get('file_name')} — {d.get('category','Other')}")

elif page=="Find Scholarships & Universities":
    st.title("🌍 Global opportunity search")
    st.caption("Live search uses Tavily. If it fails, the app will show a specific configuration, key, quota, or connection hint.")
    profile_query=f"{profile.get('budget','fully funded')} {profile.get('study_level','scholarships')} scholarships in {profile.get('field_of_study','my field')} for {profile.get('country','international')} applicants; destinations {profile.get('destinations','worldwide')}"
    query=st.text_input("What should I find?",value=profile_query,placeholder="Fully funded Master's scholarships in Germany for computer science, Pakistani applicants")
    kind=st.radio("Search type",["Scholarships","Universities","Both"],horizontal=True)
    if st.button("Search global opportunities",type="primary") and query:
        p=profile or {}
        searchq=f"{kind}: {query}. Find official current sources, scholarship or admission pages, deadlines, eligibility, funding and required documents."
        results=web_search(searchq)
        if results and "error" not in results and results.get("results"):
            st.session_state.search_results=results
            st.session_state.search_query=query
            try:
                found=len(results.get("results",[]))
                table_insert("notifications",{"title":f"Scholarship search finished · {found} web results","message":f"ScholarPilot completed a live search for: {query}. Open Find Scholarships & Universities to review the AI summary and source links. Check each official source before applying.","kind":"search_result","is_read":False,"created_at":datetime.utcnow().isoformat()})
            except Exception: pass
            source_text=json.dumps(results,ensure_ascii=False)
            answer=ai_response(official_search_prompt(query,p)+"\n\nWeb search results:\n"+source_text)
            st.session_state.search_answer=answer
        elif results and "error" in results:
            st.session_state.search_results=None
            st.session_state.search_answer=""
            st.warning("Live search error: "+results["error"])
        else:
            st.session_state.search_results=None
            st.session_state.search_answer=""
            st.info("Live search returned no results. Try a more specific query.")
    if st.session_state.get("search_answer"):
        st.subheader("AI research summary")
        st.markdown(st.session_state.search_answer)
        if st.button("Save this search as an opportunity"):
            table_insert("opportunities",{"title":st.session_state.get("search_query","Search result"),"details":st.session_state.search_answer,"status":"Shortlisted","source_url":"","saved_at":datetime.utcnow().isoformat()})
            st.success("Saved to your opportunity list.")
    if st.session_state.get("search_results"):
        st.subheader("Search sources")
        for r in st.session_state.search_results.get("results",[]):
            st.markdown(f"**[{r.get('title','Source')}]({r.get('url','#')})**")
            st.write(r.get("content","")[:1200])
        if st.button("Save all search sources to My Scholarships",type="primary",key="save_search_sources"):
            saved_count=0
            for r in st.session_state.search_results.get("results",[]):
                if not r.get("url") or not r.get("title"): continue
                table_insert("opportunities",{"title":r.get("title","Scholarship source"),"details":r.get("content","")[:5000]+"\n\nSource: "+r.get("url"),"status":"New match","source_url":r.get("url"),"saved_at":datetime.utcnow().isoformat()})
                saved_count+=1
            st.success(f"Saved {saved_count} source(s). Open My Scholarships to review them.")

elif page=="My Scholarships":
    st.title("🎓 My saved scholarships & opportunities")
    st.caption("Review sourced opportunities discovered by ScholarPilot. Verify eligibility and deadlines on the official provider page.")
    saved=table_get("opportunities")
    if not saved:
        st.info("No saved opportunities yet. Complete your profile and run a worldwide search to get started.")
    else:
        st.write(f"{len(saved)} saved opportunity / opportunities")
        filter_status=st.selectbox("Filter by status",["All","New match","Shortlisted","Interested","Applying","Applied","Not eligible","Archived"])
        for o in saved:
            if filter_status!="All" and o.get("status","")!=filter_status: continue
            with st.container(border=True):
                eligibility = eligibility_label(o.get("details", ""))
                badge_colors = {
                    "Likely eligible": ("#123d2b", "#86efac", "#22c55e"),
                    "Needs verification": ("#493512", "#fde68a", "#eab308"),
                    "Likely not eligible": ("#4a1d24", "#fda4af", "#f43f5e"),
                    "Not assessed yet": ("#263244", "#dbeafe", "#64748b"),
                }
                badge_bg, badge_fg, badge_border = badge_colors[eligibility]
                st.markdown(
                    f'<div style="margin:0 0 .45rem 0"><span style="display:inline-block;padding:.32rem .7rem;border-radius:999px;background:{badge_bg};color:{badge_fg};border:1px solid {badge_border};font-size:.76rem;font-weight:800;letter-spacing:.035em">{eligibility.upper()}</span></div>',
                    unsafe_allow_html=True,
                )
                st.subheader(o.get("title","Scholarship opportunity"))
                st.caption("Status: "+o.get("status","New match"))
                st.write(o.get("details","No details saved."))
                if o.get("source_url"):
                    st.markdown(f"[Open source page]({o.get('source_url')})")
                a,b=st.columns(2)
                statuses=["New match","Shortlisted","Interested","Applying","Applied","Not eligible","Archived"]
                current=o.get("status","New match")
                new_status=a.selectbox("Update status",statuses,index=statuses.index(current) if current in statuses else 0,key=f"opp_status_{o.get('id')}")
                if a.button("Save status",key=f"opp_save_{o.get('id')}"):
                    table_update("opportunities",o.get("id"),{"status":new_status})
                    st.rerun()
                if b.button("Delete saved opportunity",key=f"opp_delete_{o.get('id')}"):
                    try:
                        sb.table("opportunities").delete().eq("id",o.get("id")).eq("user_id",user_id()).execute()
                        st.success("Opportunity deleted from your saved list.")
                        st.rerun()
                    except Exception as e: st.error(f"Delete failed: {e}")

elif page=="Eligibility & Matching":
    st.title("Eligibility analysis & opportunity matching")
    opps=table_get("opportunities")
    text=st.text_area("Paste a scholarship/university eligibility description or select saved opportunity details",height=180)
    if opps:
        chosen=st.selectbox("Saved opportunity",["None"]+[o.get("title","Opportunity") for o in opps])
        if chosen!="None":
            o=next(x for x in opps if x.get("title")==chosen)
            text=text or o.get("details","")
    if st.button("Analyze my eligibility",type="primary"):
        result=ai_response(f"Compare the following student profile against this opportunity. Create a checklist: likely eligible, uncertain, likely ineligible; evidence; missing info; documents; next verification steps. Do not make official decisions.\nPROFILE:\n{json.dumps(profile,ensure_ascii=False)}\nOPPORTUNITY:\n{text}")
        st.markdown(result)

elif page=="Application Workbench":
    st.title("📝 Application preparation workbench")
    st.write("Prepare materials and review them before you submit. The system does not claim to submit to portals automatically.")
    target=st.text_input("Scholarship / university / application name")
    material=st.selectbox("What should I prepare?",["Personal statement / SOP","Motivation letter","CV / resume","Application email","Research proposal outline","Application form answer drafts","Document checklist","Recommendation request email","Other"])
    prompt=st.text_area("Requirements, prompt, word limit, or instructions",height=160)
    if st.button("Prepare draft",type="primary"):
        st.session_state.draft=ai_response(f"Prepare a high-quality draft for {target}. Material: {material}. Instructions: {prompt}. Use this profile: {json.dumps(profile,ensure_ascii=False)}. Do not invent experiences, awards, grades, or facts. Use [NEED USER INPUT] placeholders where facts are missing. Include a short verification checklist.")
        st.session_state.draft_name=target
        st.session_state.draft_type=material
    if st.session_state.get("draft"):
        st.subheader("Draft for your review")
        st.text_area("Editable draft",st.session_state.draft,height=400,key="editable_draft")
        approved=st.checkbox("I reviewed this draft and approve saving it as a working document.")
        if approved and st.button("Save approved draft"):
            saved = table_insert("applications",{"application_name":st.session_state.get("draft_name","Application"),"status":"Draft prepared — user review","material_type":st.session_state.get("draft_type",""),"draft_text":st.session_state.get("editable_draft",st.session_state.draft),"updated_at":datetime.utcnow().isoformat()})
            if saved:
                st.success("Draft saved to tracker. This does not submit an application.")
            else:
                st.error("The draft could not be saved. Please retry after checking the database connection.")

elif page=="Application Tracker":
    st.title("Application tracker")
    with st.form("new_app"):
        name=st.text_input("University / scholarship")
        country=st.text_input("Country")
        deadline=st.date_input("Deadline",value=date.today())
        status=st.selectbox("Status",["Researching","Shortlisted","Documents needed","Drafting","Ready for my approval","Submitted by me","Interview","Offer received","Rejected","Withdrawn"])
        notes=st.text_area("Notes / portal link / missing items")
        save=st.form_submit_button("Add application")
    if save:
        if not name.strip():
            st.warning("Enter a university or scholarship name before saving.")
        elif table_insert("applications",{"application_name":name.strip(),"country":country,"deadline":deadline.isoformat(),"status":status,"notes":notes,"updated_at":datetime.utcnow().isoformat()}):
            st.success("Application added.")
        else:
            st.error("The application could not be saved. Please retry after checking the database connection.")
    apps=table_get("applications")
    for a in apps:
        with st.container(border=True):
            st.write(f"**{a.get('application_name','Application')}** — {a.get('status','')}")
            st.caption(f"Deadline: {a.get('deadline','')} | Country: {a.get('country','')}")
            st.write(a.get("notes",""))
            if a.get("id"):
                newstatus=st.selectbox("Update status",["Researching","Shortlisted","Documents needed","Drafting","Ready for my approval","Submitted by me","Interview","Offer received","Rejected","Withdrawn"],key=f"status_{a['id']}",index=["Researching","Shortlisted","Documents needed","Drafting","Ready for my approval","Submitted by me","Interview","Offer received","Rejected","Withdrawn"].index(a.get("status","Researching")) if a.get("status","Researching") in ["Researching","Shortlisted","Documents needed","Drafting","Ready for my approval","Submitted by me","Interview","Offer received","Rejected","Withdrawn"] else 0)
                if st.button("Save status",key=f"save_{a['id']}"): table_update("applications",a["id"],{"status":newstatus,"updated_at":datetime.utcnow().isoformat()}); st.rerun()

elif page=="Notifications":
    st.title("🔔 Notifications & messages")
    st.caption("Open scholarship links directly from alerts, or view the saved opportunity in your scholarship list.")
    try:
        notices=sb.table("notifications").select("*").eq("user_id",user_id()).order("created_at",desc=True).limit(100).execute().data or []
    except Exception:
        notices=[]
        st.warning("Notification storage is not ready. Run the updated supabase_setup.sql in Supabase SQL Editor.")
    saved_opportunities=table_get("opportunities")
    if not notices:
        st.info("No messages yet. Complete your profile and run a scholarship search to start.")
    for n in notices:
        with st.container(border=True):
            st.subheader(n.get("title","ScholarPilot message"))
            st.write(n.get("message",""))
            created_text=str(n.get("created_at") or "")
            st.caption(created_text)
            # A notification may carry a direct URL. Only render safe web links.
            action_url=str(n.get("action_url") or "").strip()
            if action_url.startswith(("https://","http://")):
                st.markdown(f"[Open related page]({action_url})")
            # Background match alerts are batch notifications. Associate opportunities
            # saved at or just before the alert time and expose each official source link.
            related=[]
            if n.get("kind")=="background_match" and created_text:
                try:
                    alert_time=datetime.fromisoformat(created_text.replace("Z","+00:00"))
                    for opportunity in saved_opportunities:
                        saved_text=str(opportunity.get("saved_at") or opportunity.get("created_at") or "")
                        if not saved_text: continue
                        saved_time=datetime.fromisoformat(saved_text.replace("Z","+00:00"))
                        if 0 <= (alert_time-saved_time).total_seconds() <= 1800:
                            related.append(opportunity)
                except (TypeError,ValueError):
                    related=[]
            if related:
                st.markdown("**Scholarships found in this alert**")
                for opportunity in related:
                    st.markdown(f"**{opportunity.get('title','Scholarship opportunity')}**")
                    source_url=str(opportunity.get("source_url") or "").strip()
                    if source_url.startswith(("https://","http://")):
                        st.markdown(f"[Open official scholarship page]({source_url})")
                    st.caption("Open My Scholarships to review the full details and eligibility assessment.")
            elif n.get("kind")=="background_match":
                st.caption("This is a general scholarship alert. Open My Scholarships to see the opportunities saved from your searches.")
            if not n.get("is_read") and n.get("id") and st.button("Mark as read",key="read_notice_"+n["id"]):
                try:
                    sb.table("notifications").update({"is_read":True}).eq("id",n["id"]).eq("user_id",user_id()).execute()
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not update message: {e}")
    if notices and st.button("Mark all as read"):
        try:
            sb.table("notifications").update({"is_read":True}).eq("user_id",user_id()).execute()
            st.rerun()
        except Exception as e:
            st.error(f"Could not update messages: {e}")
    if saved_opportunities and st.button("🎓 Open My Scholarships",type="primary",key="open_saved_from_notifications"):
        st.session_state["_go_saved"]=True
        st.rerun()

elif page=="AI Study-Abroad Agent":
    st.title("🤖 Your study-abroad AI agent")
    st.caption("Research, planning, drafting, and checklists. You approve external actions.")
    if "chat" not in st.session_state: st.session_state.chat=[]
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])
    user_prompt=st.chat_input("Ask ScholarPilot to research, plan, compare, or prepare something…")
    if user_prompt:
        st.session_state.chat.append({"role":"user","content":user_prompt})
        context=f"Student profile: {json.dumps(profile,ensure_ascii=False)}\nSaved opportunities: {json.dumps(table_get('opportunities'),ensure_ascii=False)}\nApplications: {json.dumps(table_get('applications'),ensure_ascii=False)}"
        answer=ai_response(context+"\nUser request: "+user_prompt)
        st.session_state.chat.append({"role":"assistant","content":answer})
        st.rerun()

elif page=="Developer Assistant":
    st.title("🛠️ ScholarPilot Developer Assistant")
    st.caption("A private task desk for maintaining ScholarPilot AI. Requests are stored securely for the project maintainer.")
    if user_email().lower() not in ADMIN_EMAILS:
        st.warning("Developer tools are restricted. Add your own signed-in email to ADMIN_EMAILS in Streamlit Cloud → App → Settings → Secrets, then reboot.")
        st.info("This page does not expose repository credentials or other students' data.")
    else:
        st.success("Developer account recognized.")
        st.markdown("### Request a repair or improvement")
        with st.form("developer_task_form", clear_on_submit=True):
            task_title=st.text_input("Task title",placeholder="Fix scholarship notification links")
            task_type=st.selectbox("Work type",["Bug fix","Feature improvement","UI / mobile","Security review","Performance","Testing","Other"])
            task_priority=st.selectbox("Priority",["Normal","High","Urgent"])
            task_description=st.text_area("Describe the problem or improvement",height=140,placeholder="What happens now? What should happen instead?")
            task_submit=st.form_submit_button("Add to developer work queue",type="primary")
        if task_submit:
            if not task_title.strip() or not task_description.strip():
                st.warning("Enter a title and describe the task.")
            else:
                try:
                    sb.table("developer_tasks").insert({"user_id":user_id(),"title":task_title.strip(),"task_type":task_type,"priority":task_priority,"description":task_description.strip(),"status":"Queued","created_at":datetime.utcnow().isoformat(),"updated_at":datetime.utcnow().isoformat()}).execute()
                    st.success("Task saved to your private developer queue.")
                    st.rerun()
                except Exception as e:
                    st.error("Could not save task. Run the updated developer_tasks section in supabase_setup.sql first.")
        st.markdown("### Work queue")
        try:
            tasks=sb.table("developer_tasks").select("*").eq("user_id",user_id()).order("created_at",desc=True).limit(50).execute().data or []
            if not tasks:
                st.info("No developer tasks yet.")
            for task in tasks:
                with st.container(border=True):
                    st.write(f"**{task.get('title','Untitled task')}**")
                    st.caption(f"{task.get('task_type','Other')} · {task.get('priority','Normal')} priority · {task.get('status','Queued')} · {task.get('created_at','')}")
                    st.write(task.get("description",""))
                    if task.get("result"):
                        st.markdown("**Work report**")
                        st.write(task["result"])
        except Exception:
            st.warning("Developer task storage is not ready. Run the updated supabase_setup.sql in Supabase SQL Editor.")

elif page=="Settings / Admin":
    st.title("Settings & admin")
    st.write("Account:",user_email())
    st.subheader("Account security")
    st.caption("Update your credentials securely. Supabase may ask you to confirm email changes from your inbox.")
    with st.expander("Change password"):
        new_password=st.text_input("New password (8+ characters)",type="password",key="account_new_password")
        confirm_password=st.text_input("Confirm new password",type="password",key="account_confirm_password")
        if st.button("Update password",key="account_update_password"):
            if len(new_password)<8:
                st.warning("Use a password with at least 8 characters.")
            elif new_password!=confirm_password:
                st.warning("The passwords do not match.")
            else:
                try:
                    sb.auth.update_user({"password":new_password})
                    st.success("Password updated successfully. Use your new password next time you sign in.")
                    st.session_state.account_new_password=""
                    st.session_state.account_confirm_password=""
                except Exception as e: st.error(f"Password update failed: {e}")
    with st.expander("Change account email"):
        new_email=st.text_input("New email address",key="account_new_email")
        if st.button("Request email change",key="account_update_email"):
            if not new_email.strip():
                st.warning("Enter the new email address.")
            elif new_email.strip().lower()==user_email().lower():
                st.info("That is already your current email address.")
            else:
                try:
                    sb.auth.update_user({"email":new_email.strip()})
                    st.success("Email change requested. Follow the confirmation email(s) Supabase sends before the new address becomes active.")
                except Exception as e: st.error(f"Email change failed: {e}")
    st.write("AI configured:",bool(OPENAI_API_KEY))
    st.write("Live web search configured:",bool(TAVILY_API_KEY))
    st.write("Storage bucket:",DOC_BUCKET)
    if user_email().lower() in ADMIN_EMAILS:
        st.success("Admin account recognized. This starter admin panel shows configuration; it does not expose other users' private data.")
    else:
        st.info("Admin tools are restricted. Set ADMIN_EMAILS in Streamlit Secrets to recognize an administrator.")
    st.subheader("Privacy & safety")
    st.write("Never put API secrets in GitHub or chat. Use Streamlit Secrets. Review every generated application. Check official provider pages for eligibility, deadlines, and final submission.")
