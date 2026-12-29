import os, json, uuid, hashlib, mimetypes
from datetime import date, datetime
from pathlib import Path

import streamlit as st
from supabase import create_client, Client

st.set_page_config(page_title="ScholarPilot AI", page_icon="🎓", layout="wide")

# ---------- Configuration ----------
def get_secret(name, default=""):
    try:
        return st.secrets.get(name, os.getenv(name, default))
    except Exception:
        return os.getenv(name, default)

SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_KEY = get_secret("SUPABASE_ANON_KEY")
OPENAI_API_KEY = get_secret("OPENAI_API_KEY")
TAVILY_API_KEY = get_secret("TAVILY_API_KEY")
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
        return None
    try:
        import requests
        r=requests.post("https://api.tavily.com/search", json={"api_key":TAVILY_API_KEY,"query":query,"search_depth":"advanced","max_results":8,"include_answer":True}, timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error":str(e)}

def official_search_prompt(query, profile):
    return f"""Find study-abroad scholarships/universities matching this student.
Student profile: {json.dumps(profile, ensure_ascii=False)}
Search request: {query}
Return structured concise results: opportunity/university name, country, degree level, field, funding, eligibility, deadline (say unknown if unverified), official application/source URL, documents needed, match rationale, and verification notes.
Prioritize official university, government, and scholarship-provider sources. Never invent deadlines or eligibility. If search results are provided, base facts on them and flag anything not confirmed."""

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
        if st.button("Sign in", type="primary"):
            try:
                res=sb.auth.sign_in_with_password({"email":email,"password":password})
                st.session_state.user=res.user.model_dump() if hasattr(res.user,"model_dump") else {"id":res.user.id,"email":res.user.email}
                st.rerun()
            except Exception as e: st.error(f"Sign-in failed: {e}")
    with tab2:
        email2=st.text_input("Email address", key="signup_email")
        password2=st.text_input("Create password (8+ characters)", type="password", key="signup_password")
        if st.button("Create account"):
            try:
                res=sb.auth.sign_up({"email":email2,"password":password2})
                st.success("Account created. Check your email if confirmation is enabled, then sign in.")
            except Exception as e: st.error(f"Sign-up failed: {e}")

if not current_user():
    auth_page()
    st.stop()

# ---------- Navigation ----------
st.sidebar.title("🎓 ScholarPilot AI")
st.sidebar.caption(f"Signed in: {user_email()}")
pages=["Overview","My Student Profile","Document Vault","Find Scholarships & Universities","Eligibility & Matching","Application Workbench","Application Tracker","AI Study-Abroad Agent","Settings / Admin"]
page=st.sidebar.radio("Workspace", pages)
if st.sidebar.button("Sign out"):
    try: sb.auth.sign_out()
    except: pass
    st.session_state.user=None
    st.session_state["_scholarpilot_sb"] = sb_client()
    st.rerun()

profile_rows=table_get("profiles", {"user_id":user_id()})
profile=profile_rows[0] if profile_rows else {}

# ---------- Pages ----------
if page=="Overview":
    st.title("Your study-abroad command center")
    st.write("ScholarPilot researches opportunities, organizes your documents, prepares application materials, and keeps you in control.")
    c1,c2,c3=st.columns(3)
    c1.metric("Saved opportunities",len(table_get("opportunities")))
    c2.metric("Applications",len(table_get("applications")))
    c3.metric("Documents",len(table_get("documents")))
    st.info("Start by completing your student profile and uploading documents. AI matching improves as your profile becomes more complete.")
    st.markdown("**Workflow:** Profile → Secure document vault → Search & match → Prepare paperwork → Review → Your approval → Submit through provider portal.")

elif page=="My Student Profile":
    st.title("Student profile — enter once, reuse everywhere")
    with st.form("profile_form"):
        full_name=st.text_input("Full name",profile.get("full_name",""))
        email=st.text_input("Contact email",user_email())
        nationality=st.text_input("Nationality",profile.get("country","Pakistan"))
        residence=st.text_input("Current country of residence",profile.get("residence","Pakistan"))
        study_level=st.selectbox("Target degree",["Bachelor's","Master's","PhD","Postdoctoral","Diploma/Certificate","Other"],index=["Bachelor's","Master's","PhD","Postdoctoral","Diploma/Certificate","Other"].index(profile.get("study_level","Master's")) if profile.get("study_level","Master's") in ["Bachelor's","Master's","PhD","Postdoctoral","Diploma/Certificate","Other"] else 1)
        current_education=st.text_input("Current/last qualification",profile.get("current_education",""))
        grades=st.text_input("Grades / GPA / percentage",profile.get("grades",""))
        graduation_year=st.text_input("Graduation year",profile.get("graduation_year",""))
        field=st.text_input("Intended field / major",profile.get("field_of_study",""))
        destinations=st.text_input("Preferred destination countries (comma separated)",profile.get("destinations","Germany, UK, USA"))
        budget=st.text_input("Annual budget / financial need",profile.get("budget",""))
        language=st.text_input("Language scores (IELTS/TOEFL/etc.)",profile.get("language_scores",""))
        experience=st.text_area("Work, research, volunteering, awards, achievements",profile.get("experience",""))
        goals=st.text_area("Study goals and career plan",profile.get("goals",""))
        constraints=st.text_area("Other constraints/preferences (family, timing, online/offline, etc.)",profile.get("constraints",""))
        submitted=st.form_submit_button("Save my profile",type="primary")
    if submitted:
        row={"user_id":user_id(),"full_name":full_name,"country":nationality,"study_level":study_level,"field_of_study":field,"destinations":destinations,
             "residence":residence,"current_education":current_education,"grades":grades,"graduation_year":graduation_year,"budget":budget,
             "language_scores":language,"experience":experience,"goals":goals,"constraints":constraints,"contact_email":email,"updated_at":datetime.utcnow().isoformat()}
        ok=table_upsert("profiles",row)
        if ok: st.success("Profile saved. New fields require the included SQL schema to be installed.")
        else: st.warning("Profile save did not complete. Run the project SQL setup and verify Supabase policies.")

elif page=="Document Vault":
    st.title("🔐 Secure document vault")
    st.info("Documents are stored in a private Supabase bucket. Database policies restrict document records and file paths to your account.")
    st.write("Upload PDFs, images, and office files. ScholarPilot stores them in a user-specific path; it does not automatically submit them to universities.")
    up=st.file_uploader("Choose a document", type=["pdf","png","jpg","jpeg","doc","docx","txt"])
    category=st.selectbox("Document type",["Passport / ID","Transcript","Degree certificate","CV / Resume","Language test","Recommendation letter","Statement of Purpose","Financial proof","Other"])
    label=st.text_input("Display name (optional)")
    if up and st.button("Upload securely",type="primary"):
        if not sb: st.error("Supabase unavailable.")
        else:
            path=f"{user_id()}/{uuid.uuid4().hex}_{Path(up.name).name}"
            try:
                sb.storage.from_(DOC_BUCKET).upload(path,up.getvalue(),{"content-type":up.type or "application/octet-stream","upsert":"false"})
                saved = table_insert("documents",{"filename":up.name,"file_name":up.name,"display_name":label or up.name,"category":category,"storage_path":path,"mime_type":up.type,"created_at":datetime.utcnow().isoformat()})
                if saved:
                    st.success("Uploaded. File is stored privately under your account.")
                else:
                    sb.storage.from_(DOC_BUCKET).remove([path])
                    st.error("The file upload was cancelled because its database record could not be saved. Please try again.")
            except Exception as e: st.error(f"Upload failed. Check bucket and storage policies: {e}")
    docs=table_get("documents")
    st.subheader("My documents")
    for d in docs:
        with st.container(border=True):
            st.write(f"**{d.get('display_name') or d.get('file_name')}** · {d.get('category','Other')}")
            st.caption(f"Added: {d.get('created_at','')} | {d.get('file_name','')}")
            if st.button("Create temporary download link",key=f"dl_{d.get('id')}"):
                try:
                    signed=sb.storage.from_(DOC_BUCKET).create_signed_url(d["storage_path"],60)
                    url=signed.get("signedURL") or signed.get("signedUrl")
                    if url: st.link_button("Download (expires in 60 seconds)",url)
                    else: st.error("Could not create signed link.")
                except Exception as e: st.error(f"Download link failed: {e}")

elif page=="Find Scholarships & Universities":
    st.title("🌍 Global opportunity search")
    st.caption("Live search requires TAVILY_API_KEY. Without it, the AI can help with known information but results are not live or exhaustive.")
    query=st.text_input("What should I find?",placeholder="Fully funded Master's scholarships in Germany for computer science, Pakistani applicants")
    kind=st.radio("Search type",["Scholarships","Universities","Both"],horizontal=True)
    if st.button("Search global opportunities",type="primary") and query:
        p=profile or {}
        searchq=f"{kind}: {query}. Find official current sources, scholarship or admission pages, deadlines, eligibility, funding and required documents."
        results=web_search(searchq)
        if results and "error" not in results:
            st.session_state.search_results=results
            st.session_state.search_query=query
        elif results and "error" in results: st.warning("Live search error: "+results["error"])
        else:
            st.info("Live web search key is not configured. Add TAVILY_API_KEY in Streamlit Secrets to enable sourced search.")
        source_text=json.dumps(results,ensure_ascii=False) if results and "error" not in results else "No live results available."
        answer=ai_response(official_search_prompt(query,p)+"\n\nWeb search results:\n"+source_text)
        st.session_state.search_answer=answer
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
            table_insert("applications",{"application_name":st.session_state.get("draft_name","Application"),"status":"Draft prepared — user review","material_type":st.session_state.get("draft_type",""),"draft_text":st.session_state.get("editable_draft",st.session_state.draft),"updated_at":datetime.utcnow().isoformat()})
            st.success("Draft saved to tracker. This does not submit an application.")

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
        table_insert("applications",{"application_name":name,"country":country,"deadline":deadline.isoformat(),"status":status,"notes":notes,"updated_at":datetime.utcnow().isoformat()})
        st.success("Application added.")
    apps=table_get("applications")
    for a in apps:
        with st.container(border=True):
            st.write(f"**{a.get('application_name','Application')}** — {a.get('status','')}")
            st.caption(f"Deadline: {a.get('deadline','')} | Country: {a.get('country','')}")
            st.write(a.get("notes",""))
            if a.get("id"):
                newstatus=st.selectbox("Update status",["Researching","Shortlisted","Documents needed","Drafting","Ready for my approval","Submitted by me","Interview","Offer received","Rejected","Withdrawn"],key=f"status_{a['id']}",index=["Researching","Shortlisted","Documents needed","Drafting","Ready for my approval","Submitted by me","Interview","Offer received","Rejected","Withdrawn"].index(a.get("status","Researching")) if a.get("status","Researching") in ["Researching","Shortlisted","Documents needed","Drafting","Ready for my approval","Submitted by me","Interview","Offer received","Rejected","Withdrawn"] else 0)
                if st.button("Save status",key=f"save_{a['id']}"): table_update("applications",a["id"],{"status":newstatus,"updated_at":datetime.utcnow().isoformat()}); st.rerun()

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

elif page=="Settings / Admin":
    st.title("Settings & admin")
    st.write("Account:",user_email())
    st.write("AI configured:",bool(OPENAI_API_KEY))
    st.write("Live web search configured:",bool(TAVILY_API_KEY))
    st.write("Storage bucket:",DOC_BUCKET)
    if user_email().lower() in ADMIN_EMAILS:
        st.success("Admin account recognized. This starter admin panel shows configuration; it does not expose other users' private data.")
    else:
        st.info("Admin tools are restricted. Set ADMIN_EMAILS in Streamlit Secrets to recognize an administrator.")
    st.subheader("Privacy & safety")
    st.write("Never put API secrets in GitHub or chat. Use Streamlit Secrets. Review every generated application. Check official provider pages for eligibility, deadlines, and final submission.")
