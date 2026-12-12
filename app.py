"""Streamlit UI that handles both pauses."""
import json, os, uuid
import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command
from agent import build
from common import open_store, to_markdown

load_dotenv()
try:  # Streamlit Cloud secrets -> environment variables
    os.environ.update({k: str(v) for k, v in st.secrets.items()})
except FileNotFoundError:
    pass

@st.cache_resource
def graph():
    return build(open_store())

def run(inp):
    try:
        with st.spinner("Working... large searches can take minutes on the free tier"):
            graph().invoke(inp, st.session_state.cfg)
    except Exception as e:
        st.error(f"The run failed ({type(e).__name__}). Check keys and rate limits, then retry.")
        st.stop()
    st.rerun()

st.title("Talent Market Scout")
user = st.sidebar.text_input("Your name (preferences are remembered)", "default")
currency = st.sidebar.text_input("Currency to remember", placeholder="INR, USD, or GBP")
review = st.sidebar.checkbox("Review the search plan before fetching")
request = st.text_input("Hiring request", placeholder="Data Analyst, Bangalore")
if st.button("Start") and request.strip():
    st.session_state.cfg = {"configurable": {"thread_id": uuid.uuid4().hex}, "max_concurrency": 2}
    run({"request": request, "user": user, "review_plan": review, "currency": currency.strip().upper()})

if "cfg" in st.session_state:
    snap = graph().get_state(st.session_state.cfg)
    pauses = [i.value for t in snap.tasks for i in t.interrupts]
    if pauses and "questions" in pauses[0]:
        for q in pauses[0]["questions"]:
            st.write(f"**{q}**")
        answer = st.text_input("Your answer")
        if st.button("Send answer"):
            run(Command(resume=answer or "no preference"))
    elif pauses:
        p = pauses[0]["plan"]
        titles = st.text_input("Titles (comma separated)", ", ".join(p["titles"]))
        location = st.text_input("Location", p["location"])
        days = st.number_input("Max days old", 1, 90, p["max_days_old"])
        if st.button("Approve plan"):
            run(Command(resume={"titles": [t.strip() for t in titles.split(",") if t.strip()] or p["titles"],
                                "location": location, "max_days_old": int(days)}))
    elif "brief" in snap.values:
        b = snap.values["brief"]
        st.markdown(to_markdown(b))
        st.download_button("Download JSON", json.dumps(b, indent=2), "brief.json")
        st.download_button("Download Markdown", to_markdown(b), "brief.md")
