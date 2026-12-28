import streamlit as st
from supabase import create_client, Client
from openai import OpenAI
from datetime import date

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

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    st.warning("Setup needed: add SUPABASE_URL and SUPABASE_ANON_KEY in Streamlit → App settings → Secrets.")
    st.info("Do not put secret keys in this file or upload them to GitHub.")
    st.stop()


@st.cache_resource
def supabase_client():
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)


supabase: Client = supabase_client()

if "session" not in st.session_state:
    st.session_state.session = None
if "user" not in st.session_state:
    st.session_state.user = None

with st.sidebar:
    st.header("Account")
    if st.session_state.user:
        st.write(f"Signed in: {st.session_state.user.email}")
        if st.button("Sign out"):
            st.session_state.session = None
            st.session_state.user = None
            st.rerun()
    else:
        mode = st.radio("Choose", ["Sign in", "Create account"])
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.button(mode, use_container_width=True):
            try:
                if mode == "Create account":
                    result = supabase.auth.sign_up({"email": email, "password": password})
                else:
                    result = supabase.auth.sign_in_with_password({"email": email, "password": password})
                if result.user:
                    st.session_state.user = result.user
                    st.session_state.session = result.session
                    st.success("Account request completed. If email confirmation is enabled, check your inbox.")
                    st.rerun()
                else:
                    st.error("No user was returned. Check your email and password.")
            except Exception as e:
                st.error(f"Authentication error: {e}")

if not st.session_state.user:
    st.info("Create an account or sign in using the sidebar to open your private workspace.")
    st.stop()

user_id = st.session_state.user.id
tabs = st.tabs(["My profile", "Opportunities", "Applications", "AI study assistant"])

with tabs[0]:
    st.subheader("My study profile")
    try:
        existing = (
            supabase.table("profiles")
            .select("*")
            .eq("user_id", user_id)
            .limit(1)
            .execute()
            .data
        )
    except Exception:
        existing = []

    current = existing[0] if existing else {}

    with st.form("profile_form"):
        full_name = st.text_input("Full name", current.get("full_name", ""))
        country = st.text_input("Country of residence", current.get("country", ""))
        study_levels = ["Not selected", "Bachelor's", "Master's", "PhD", "Other"]
        current_level = current.get("study_level", "Not selected")
        degree = st.selectbox(
            "Study level",
            study_levels,
            index=study_levels.index(current_level) if current_level in study_levels else 0,
        )
        field = st.text_input("Preferred field of study", current.get("field_of_study", ""))
        destinations = st.text_input(
            "Preferred destinations (comma separated)",
            current.get("destinations", ""),
        )

        if st.form_submit_button("Save profile"):
            payload = {
                "user_id": user_id,
                "full_name": full_name,
                "country": country,
                "study_level": degree,
                "field_of_study": field,
                "destinations": destinations,
            }
            try:
                supabase.table("profiles").upsert(payload, on_conflict="user_id").execute()
                st.success("Profile saved.")
            except Exception as e:
                st.error(f"Could not save profile: {e}")

with tabs[1]:
    st.subheader("Scholarships and opportunities")
    st.caption("Add opportunities you find. Automated web discovery is not included in this starter version.")
    with st.form("opportunity_form"):
        title = st.text_input("Opportunity name")
        organization = st.text_input("University or organization")
        country_o = st.text_input("Country")
        deadline = st.date_input("Deadline", value=date.today())
        url = st.text_input("Official application link")
        notes = st.text_area("Eligibility notes")
        if st.form_submit_button("Save opportunity"):
            try:
                supabase.table("opportunities").insert({
                    "user_id": user_id,
                    "title": title,
                    "organization": organization,
                    "country": country_o,
                    "deadline": deadline.isoformat(),
                    "url": url,
                    "notes": notes,
                }).execute()
                st.success("Opportunity saved.")
            except Exception as e:
                st.error(f"Could not save opportunity: {e}")

    try:
        rows = (
            supabase.table("opportunities")
            .select("*")
            .eq("user_id", user_id)
            .order("deadline")
            .execute()
            .data
        )
        if rows:
            st.dataframe(rows, use_container_width=True)
        else:
            st.info("No opportunities saved yet.")
    except Exception as e:
        st.error(f"Could not load opportunities: {e}")

with tabs[2]:
    st.subheader("Application tracker")
    with st.form("application_form"):
        institution = st.text_input("University / organization")
        program = st.text_input("Program / scholarship")
        status = st.selectbox(
            "Status",
            ["Researching", "Preparing", "Ready for review", "Submitted", "Decision received"],
        )
        app_deadline = st.date_input("Application deadline", value=date.today(), key="app_deadline")
        app_notes = st.text_area("Notes", key="app_notes")
        if st.form_submit_button("Add application"):
            try:
                supabase.table("applications").insert({
                    "user_id": user_id,
                    "institution": institution,
                    "program": program,
                    "status": status,
                    "deadline": app_deadline.isoformat(),
                    "notes": app_notes,
                }).execute()
                st.success("Application added.")
            except Exception as e:
                st.error(f"Could not add application: {e}")

    try:
        apps = (
            supabase.table("applications")
            .select("*")
            .eq("user_id", user_id)
            .order("deadline")
            .execute()
            .data
        )
        if apps:
            st.dataframe(apps, use_container_width=True)
        else:
            st.info("No applications tracked yet.")
    except Exception as e:
        st.error(f"Could not load applications: {e}")

with tabs[3]:
    st.subheader("AI study assistant")
    if not OPENAI_API_KEY:
        st.info("Add OPENAI_API_KEY in Streamlit Secrets to enable AI responses. Never put it in GitHub.")
    else:
        prompt = st.text_area("Ask about scholarships, admissions, eligibility, or application planning")
        if st.button("Ask ScholarPilot"):
            if prompt.strip():
                try:
                    client = OpenAI(api_key=OPENAI_API_KEY)
                    response = client.responses.create(
                        model="gpt-4.1-mini",
                        input=[
                            {
                                "role": "system",
                                "content": (
                                    "You are ScholarPilot AI, a careful study-abroad planning assistant. "
                                    "Explain uncertainty, encourage checking official university and scholarship "
                                    "pages, never claim to submit applications, and never invent eligibility facts."
                                ),
                            },
                            {"role": "user", "content": prompt},
                        ],
                    )
                    st.write(response.output_text)
                except Exception as e:
                    st.error(f"AI request failed: {e}")

st.divider()
st.caption(
    "Starter prototype: review all information and official requirements yourself. "
    "It does not automatically search the web, fill forms, or submit applications."
)
