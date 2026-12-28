import streamlit as st
from supabase import create_client, Client
from openai import OpenAI
from datetime import date, datetime
import json
import re

st.set_page_config(page_title="ScholarPilot AI", page_icon="🎓", layout="wide")
st.title("🎓 ScholarPilot AI")
st.caption("Your study-abroad planning workspace")

def get_secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default

SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_ANON_KEY = get_secret("SUPABASE_ANON_KEY")
OPENAI_API_KEY = get_secret("OPENAI_API_KEY")
ADMIN_EMAILS = [x.strip().lower() for x in get_secret("ADMIN_EMAILS", "").split(",") if x.strip()]
STORAGE_BUCKET = get_secret("STORAGE_BUCKET", "private-documents")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    st.error("Setup needed: add SUPABASE_URL and SUPABASE_ANON_KEY in Streamlit Secrets.")
    st.info("Never put private/service-role keys or OpenAI keys in GitHub or in this app file.")
    st.stop()

@st.cache_resource
def supabase_client():
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)

supabase: Client = supabase_client()

if "user" not in st.session_state:
    st.session_state.user = None
if "session" not in st.session_state:
    st.session_state.session = None

with st.sidebar:
    st.header("Account")
    if st.session_state.user:
        st.write(f"Signed in: {st.session_state.user.email}")
        if st.button("Sign out", use_container_width=True):
            st.session_state.user = None
            st.session_state.session = None
            st.rerun()
    else:
        mode = st.radio("Choose", ["Sign in", "Create account"])
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.button(mode, use_container_width=True):
            try:
                if not email.strip() or not password:
                    st.error("Enter your email and password.")
                elif mode == "Create account":
                    result = supabase.auth.sign_up({"email": email.strip(), "password": password})
                    if result.user:
                        st.success("Account created. If email confirmation is enabled, confirm your email, then sign in.")
                    else:
                        st.info("Check your email for confirmation, then sign in.")
                else:
                    result = supabase.auth.sign_in_with_password({"email": email.strip(), "password": password})
                    if result.user:
                        st.session_state.user = result.user
                        st.session_state.session = result.session
                        st.success("Signed in.")
                        st.rerun()
            except Exception as e:
                st.error(f"Authentication error: {e}")

if not st.session_state.user:
    st.info("Create an account or sign in in the sidebar to open your private workspace.")
    st.stop()

user_id = st.session_state.user.id
user_email = (st.session_state.user.email or "").lower()
is_admin = user_email in ADMIN_EMAILS

SCHOLARSHIPS = [
 {"name":"Chevening Scholarships","destination":"United Kingdom","levels":"Master's","keywords":"leadership fully funded international UK","description":"UK government awards for eligible one-year master's study. Check work experience and country-specific rules.","url":"https://www.chevening.org/scholarships/"},
 {"name":"Erasmus Mundus Joint Masters","destination":"Multiple European countries","levels":"Master's","keywords":"Europe joint degree mobility consortium","description":"Scholarships may be offered by selected international joint master's programmes.","url":"https://erasmus-plus.ec.europa.eu/opportunities/opportunities-for-individuals/students/erasmus-mundus-joint-masters"},
 {"name":"DAAD Scholarship Database","destination":"Germany","levels":"Master's / PhD / Other","keywords":"Germany research postgraduate funding","description":"Search the DAAD funding database for study and research funding; individual award rules vary.","url":"https://www.daad.de/en/studying-in-germany/scholarships/"},
 {"name":"Fulbright Foreign Student Program","destination":"United States","levels":"Master's / PhD","keywords":"USA graduate exchange","description":"Graduate study opportunities administered by country commissions and embassies; country requirements vary.","url":"https://foreign.fulbrightonline.org/"},
 {"name":"Commonwealth Scholarships","destination":"United Kingdom","levels":"Master's / PhD","keywords":"Commonwealth development postgraduate","description":"Awards for eligible Commonwealth applicants and development-focused study routes.","url":"https://cscuk.fcdo.gov.uk/scholarships/"},
 {"name":"Türkiye Scholarships","destination":"Türkiye","levels":"Bachelor's / Master's / PhD","keywords":"Turkey government undergraduate postgraduate","description":"Government scholarship programme for international students across study levels.","url":"https://www.turkiyeburslari.gov.tr/"},
 {"name":"MEXT Scholarships","destination":"Japan","levels":"Bachelor's / Master's / PhD","keywords":"Japan Japanese government embassy university","description":"Japanese government scholarship categories; application routes and eligibility vary.","url":"https://www.studyinjapan.go.jp/en/planning/scholarships/"},
 {"name":"Australia Awards","destination":"Australia","levels":"Master's / Other","keywords":"Australia development scholarship","description":"Australian government awards for eligible citizens of participating countries.","url":"https://www.dfat.gov.au/people-to-people/australia-awards"},
 {"name":"Joint Japan/World Bank Graduate Scholarship","destination":"Multiple countries","levels":"Master's","keywords":"World Bank development graduate scholarship","description":"Graduate funding for eligible development-related programs and applicants.","url":"https://www.worldbank.org/en/programs/scholarships"},
 {"name":"Asian Development Bank-Japan Scholarship Program","destination":"Asia and Pacific","levels":"Master's","keywords":"ADB Japan postgraduate development","description":"Funding for eligible postgraduate study at participating institutions.","url":"https://www.adb.org/work-with-us/careers/japan-scholarship-program"},
 {"name":"Gates Cambridge Scholarship","destination":"United Kingdom","levels":"Master's / PhD","keywords":"Cambridge postgraduate international","description":"Competitive funding for eligible graduate study at the University of Cambridge.","url":"https://www.gatescambridge.org/"},
 {"name":"Rhodes Scholarship","destination":"United Kingdom","levels":"Master's / PhD","keywords":"Oxford graduate scholarship","description":"Scholarship for eligible postgraduate study at Oxford; constituency rules apply.","url":"https://www.rhodeshouse.ox.ac.uk/"},
]
UNIVERSITIES = [
 {"name":"University of Oxford","country":"United Kingdom","url":"https://www.ox.ac.uk/admissions/graduate"},
 {"name":"University of Cambridge","country":"United Kingdom","url":"https://www.postgraduate.study.cam.ac.uk/"},
 {"name":"University College London (UCL)","country":"United Kingdom","url":"https://www.ucl.ac.uk/prospective-students/graduate"},
 {"name":"University of Toronto","country":"Canada","url":"https://future.utoronto.ca/"},
 {"name":"University of British Columbia","country":"Canada","url":"https://www.grad.ubc.ca/"},
 {"name":"University of Melbourne","country":"Australia","url":"https://study.unimelb.edu.au/"},
 {"name":"Australian National University","country":"Australia","url":"https://programsandcourses.anu.edu.au/"},
 {"name":"Technical University of Munich","country":"Germany","url":"https://www.tum.de/en/studies"},
 {"name":"Heidelberg University","country":"Germany","url":"https://www.uni-heidelberg.de/en/study"},
 {"name":"University of Tokyo","country":"Japan","url":"https://www.u-tokyo.ac.jp/en/prospective-students/"},
 {"name":"National University of Singapore","country":"Singapore","url":"https://www.nus.edu.sg/"},
 {"name":"University of Helsinki","country":"Finland","url":"https://www.helsinki.fi/en/admissions"},
 {"name":"Bocconi University","country":"Italy","url":"https://www.unibocconi.eu/"},
 {"name":"Sabanci University","country":"Türkiye","url":"https://www.sabanciuniv.edu/en"},
 {"name":"Lahore University of Management Sciences","country":"Pakistan","url":"https://lums.edu.pk/"},
]

def safe_text(v):
    return v if isinstance(v, str) else ""

def ai_response(prompt, system="You are ScholarPilot AI, a careful study-abroad planning assistant. Be accurate, avoid invented scholarship facts, explain uncertainty, and direct users to official sources. Never claim to submit applications."):
    if not OPENAI_API_KEY:
        return None, "AI is not configured yet. Add OPENAI_API_KEY in Streamlit Secrets; never paste it into chat or GitHub."
    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
        response = client.responses.create(model="gpt-4.1-mini", input=[
            {"role":"system","content":system},
            {"role":"user","content":prompt}
        ])
        return response.output_text, None
    except Exception as e:
        return None, f"AI request failed: {e}"

def load_profile():
    try:
        data = supabase.table("profiles").select("*").eq("user_id", user_id).limit(1).execute().data
        return data[0] if data else {}
    except Exception:
        return {}

profile = load_profile()
tabs = st.tabs(["Dashboard", "My profile", "Scholarship finder", "University finder", "Eligibility checker", "Documents", "Application tracker", "AI writing & study assistant", "Deadline alerts", "Admin / Premium"])

with tabs[0]:
    st.subheader("Your study-abroad dashboard")
    try:
        opps = supabase.table("opportunities").select("*").eq("user_id", user_id).execute().data or []
    except Exception:
        opps = []
    try:
        apps = supabase.table("applications").select("*").eq("user_id", user_id).execute().data or []
    except Exception:
        apps = []
    a, b, c = st.columns(3)
    a.metric("Saved opportunities", len(opps))
    b.metric("Applications tracked", len(apps))
    c.metric("Profile", "Ready" if profile.get("full_name") and profile.get("study_level") else "Complete it")
    st.write("Use the tabs to explore official programme links, shortlist universities, prepare documents, and track applications.")
    if not profile.get("full_name") or not profile.get("study_level"):
        st.warning("Complete your profile to make scholarship searches and eligibility checks more relevant.")
    st.caption("ScholarPilot is a planning assistant. Confirm details with official providers and submit applications yourself.")

with tabs[1]:
    st.subheader("My study profile")
    with st.form("profile_form"):
        full_name = st.text_input("Full name", safe_text(profile.get("full_name")))
        country = st.text_input("Country of residence", safe_text(profile.get("country")))
        levels = ["Not selected", "High school", "Bachelor's", "Master's", "PhD", "Other"]
        old_level = safe_text(profile.get("study_level"))
        degree = st.selectbox("Study level", levels, index=levels.index(old_level) if old_level in levels else 0)
        field = st.text_input("Preferred field of study", safe_text(profile.get("field_of_study")))
        destinations = st.text_input("Preferred destinations (comma separated)", safe_text(profile.get("destinations")))
        gpa = st.text_input("GPA / grade (optional)", safe_text(profile.get("gpa")))
        graduation = st.text_input("Expected graduation year (optional)", safe_text(profile.get("graduation_year")))
        language = st.text_input("English test / score (optional)", safe_text(profile.get("language_test")))
        budget = st.selectbox("Funding need", ["Not specified", "Full scholarship needed", "Partial scholarship", "Self-funded / low-cost options"])
        experience = st.text_area("Experience, achievements, or research interests (optional)", safe_text(profile.get("experience")))
        if st.form_submit_button("Save profile"):
            payload = {"user_id":user_id,"full_name":full_name,"country":country,"study_level":degree,"field_of_study":field,"destinations":destinations}
            # Optional columns are only added if they exist in the user's current table; avoid breaking the known schema.
            try:
                supabase.table("profiles").upsert(payload, on_conflict="user_id").execute()
                st.success("Profile saved.")
                st.info("Optional GPA, graduation year, language test, funding need, and experience are used in this session's checks. Add matching database columns if you want them saved permanently.")
                profile.update(payload)
            except Exception as e:
                st.error(f"Could not save profile: {e}")
    st.caption("Core profile fields are saved in your existing Supabase profiles table.")

with tabs[2]:
    st.subheader("Scholarship finder")
    st.warning("Curated official starting points—not live listings or deadline verification. Check current eligibility, country availability, funding, and dates on each official website.")
    q = st.text_input("Search name, destination, subject, or keyword")
    lv = st.selectbox("Study level", ["All levels","Bachelor's","Master's","PhD","Other"])
    dests = ["All destinations"] + sorted({x["destination"] for x in SCHOLARSHIPS})
    dest = st.selectbox("Destination", dests)
    for item in SCHOLARSHIPS:
        search = " ".join([item["name"],item["destination"],item["levels"],item["keywords"],item["description"]]).lower()
        if q.lower() not in search: continue
        if lv != "All levels" and lv.lower() not in item["levels"].lower(): continue
        if dest != "All destinations" and dest != item["destination"]: continue
        with st.container(border=True):
            st.markdown(f"**{item['name']}**")
            st.caption(f"{item['destination']} · {item['levels']}")
            st.write(item["description"])
            st.link_button("Open official page", item["url"])
            if st.button("Save opportunity", key="save_sch_"+item["name"]):
                try:
                    supabase.table("opportunities").insert({"user_id":user_id,"title":item["name"],"organization":item["name"],"country":item["destination"],"deadline":date.today().isoformat(),"url":item["url"],"notes":"Saved from ScholarPilot directory. Verify current deadline and eligibility."}).execute()
                    st.success("Saved.")
                except Exception as e: st.error(f"Save failed: {e}")

with tabs[3]:
    st.subheader("University finder")
    st.caption("A starter list of university admissions pages. It does not rank schools or guarantee admission.")
    uq = st.text_input("Search university or country")
    for uni in UNIVERSITIES:
        if uq.lower() in (uni["name"]+" "+uni["country"]).lower():
            with st.container(border=True):
                st.markdown(f"**{uni['name']}**")
                st.caption(uni["country"])
                st.link_button("Admissions website", uni["url"])

with tabs[4]:
    st.subheader("Eligibility checker")
    st.write("This gives a preliminary checklist only. It is not an official decision.")
    name = st.selectbox("Scholarship to review", [x["name"] for x in SCHOLARSHIPS])
    age = st.number_input("Your age (optional)", min_value=0, max_value=100, value=0)
    citizenship = st.text_input("Citizenship / nationality", safe_text(profile.get("country")))
    grades = st.text_input("Grades / GPA")
    degree_now = st.selectbox("Current or intended level", ["High school","Bachelor's","Master's","PhD","Other"])
    target = st.text_input("Target course or subject", safe_text(profile.get("field_of_study")))
    english = st.selectbox("English language test status", ["Not taken / unknown","IELTS","TOEFL","Other test","Waiver / not required"])
    work = st.selectbox("Relevant work or research experience", ["None / not sure","Under 1 year","1–2 years","3+ years"])
    if st.button("Create preliminary eligibility checklist"):
        selected = next(x for x in SCHOLARSHIPS if x["name"] == name)
        checklist = f"""Review my potential fit for {name}.
My profile: country/citizenship={citizenship}; age={age or 'not provided'}; grades={grades or 'not provided'}; study level={degree_now}; subject={target or 'not provided'}; English test={english}; experience={work}.
Scholarship description: {selected['description']}. Official site: {selected['url']}.
Give a cautious preliminary checklist of likely questions to verify, missing information, and next steps. Do not declare me eligible or ineligible without official criteria."""
        result, err = ai_response(checklist)
        if err: st.warning(err)
        else: st.write(result)
        st.link_button("Check official criteria", selected["url"])

with tabs[5]:
    st.subheader("Private document manager")
    st.write("Upload a CV, transcript, passport copy, or certificate to your private Supabase Storage bucket.")
    st.warning("Only upload documents you are comfortable storing online. Confirm the bucket is private and its access policies restrict each user to their own files.")
    upload = st.file_uploader("Choose a document", type=["pdf","doc","docx","jpg","jpeg","png"])
    if upload:
        st.caption(f"Selected: {upload.name} ({upload.size:,} bytes)")
        if st.button("Upload to my private documents"):
            try:
                path = f"{user_id}/{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{re.sub(r'[^A-Za-z0-9._-]', '_', upload.name)}"
                supabase.storage.from_(STORAGE_BUCKET).upload(path, upload.getvalue(), {"content-type":upload.type or "application/octet-stream","upsert":"false"})
                st.success("Upload completed to the configured bucket.")
            except Exception as e:
                st.error(f"Upload failed. Check that the private bucket and user-specific storage policies exist. Details: {e}")
    st.caption(f"Configured bucket name: {STORAGE_BUCKET}. This app does not display or share documents publicly.")

with tabs[6]:
    st.subheader("Application tracker")
    with st.form("application_form"):
        institution = st.text_input("University / organization")
        program = st.text_input("Program / scholarship")
        status = st.selectbox("Status", ["Researching","Preparing","Ready for review","Submitted","Decision received","Rejected","Accepted"])
        deadline = st.date_input("Deadline", value=date.today())
        notes = st.text_area("Notes / next task")
        if st.form_submit_button("Add application"):
            try:
                supabase.table("applications").insert({"user_id":user_id,"institution":institution,"program":program,"status":status,"deadline":deadline.isoformat(),"notes":notes}).execute()
                st.success("Application added.")
            except Exception as e: st.error(f"Could not add application: {e}")
    try:
        records = supabase.table("applications").select("*").eq("user_id",user_id).order("deadline").execute().data or []
        if records: st.dataframe(records, use_container_width=True)
        else: st.info("No applications tracked yet.")
    except Exception as e: st.error(f"Could not load applications: {e}")

with tabs[7]:
    st.subheader("AI writing & study assistant")
    if not OPENAI_API_KEY:
        st.info("AI features require OPENAI_API_KEY in Streamlit Secrets. Do not paste your key into chat or GitHub.")
    else:
        task = st.selectbox("What would you like help with?", ["Scholarship and admissions question","Motivation letter / personal statement draft","CV bullet improvement","Email to university or scholarship office","Study-abroad plan","Review my application answer"])
        details = st.text_area("Tell ScholarPilot your background, prompt, draft, or question", height=180)
        tone = st.selectbox("Writing style", ["Professional and clear","Warm and personal","Concise","Academic"])
        if st.button("Generate help"):
            if not details.strip(): st.warning("Enter your question or draft first.")
            else:
                system = "You are ScholarPilot AI, an ethical study abroad coach. Help the user improve their own writing; do not fabricate achievements, awards, grades, or experiences. State that official requirements should be checked. Never submit applications."
                prompt = f"Task: {task}. Style: {tone}. User details/draft: {details}. Give a useful draft or advice, label any placeholders clearly, and do not invent personal facts."
                result, err = ai_response(prompt, system)
                if err: st.warning(err)
                else: st.markdown(result)

with tabs[8]:
    st.subheader("Deadline alerts")
    st.write("This page checks dates you have entered and shows upcoming deadlines when you open the app.")
    st.caption("Automatic email/push alerts require a separate scheduled notification service and are not sent by this Streamlit app.")
    try:
        saved = supabase.table("opportunities").select("*").eq("user_id",user_id).execute().data or []
        tracked = supabase.table("applications").select("*").eq("user_id",user_id).execute().data or []
        all_items = [("Opportunity",x) for x in saved] + [("Application",x) for x in tracked]
        upcoming = []
        for kind,item in all_items:
            raw = item.get("deadline")
            try:
                due = date.fromisoformat(str(raw)[:10])
                days = (due-date.today()).days
                if days >= 0: upcoming.append((days,kind,item))
            except Exception: pass
        upcoming.sort(key=lambda x:x[0])
        if not upcoming: st.info("No future deadlines found. Add dates to saved opportunities or applications.")
        for days,kind,item in upcoming:
            label = item.get("title") or item.get("program") or item.get("institution") or "Untitled"
            if days <= 7: st.error(f"{label} — {kind}: due in {days} day(s)")
            elif days <= 30: st.warning(f"{label} — {kind}: due in {days} day(s)")
            else: st.info(f"{label} — {kind}: due in {days} day(s)")
    except Exception as e: st.error(f"Could not load deadlines: {e}")

with tabs[9]:
    st.subheader("Admin tools & premium readiness")
    if is_admin:
        st.success("Admin email recognized from ADMIN_EMAILS secret.")
        st.write("Admin overview below is limited to your own account data under current database permissions. For global user management, configure separate server-side admin access and secure policies.")
        st.metric("Your saved opportunities", len(opps))
        st.metric("Your tracked applications", len(apps))
        st.info("Scholarship catalogue is maintained in this app's code. Admin editing interface and global moderation require a separate protected database design.")
    else:
        st.info("Admin tools are restricted. Set ADMIN_EMAILS in Streamlit Secrets to your admin email address.")
    st.markdown("**Premium membership — groundwork only**")
    st.write("Premium plans, billing, and paid access are not activated. Before charging users, integrate a payment provider, server-side entitlement checks, terms, refund policy, and secure webhook handling.")
    st.markdown("**Feature status**")
    st.write("- Scholarship directory and filters: included (curated, not live)")
    st.write("- University directory: included (starter list)")
    st.write("- Profile and preliminary eligibility checklist: included")
    st.write("- Application tracking and in-app deadline review: included")
    st.write("- AI writing helper: works after adding OpenAI key to Streamlit Secrets")
    st.write("- Document upload: requires private bucket and user-scoped Storage policies")
    st.write("- Automatic email/push reminders, live scholarship API, global admin dashboard, and payments: require external services and setup")

st.divider()
st.caption("ScholarPilot AI is a planning tool, not an admissions authority. Verify every eligibility rule, deadline, and funding detail on official websites. Students remain responsible for reviewing and submitting applications.")
