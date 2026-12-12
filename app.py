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
        with st.spinner("Reading job ads. This usually takes a few minutes."):
            graph().invoke(inp, st.session_state.cfg)
    except Exception as e:
        st.error(f"The run failed ({type(e).__name__}). Check keys and rate limits, then retry.")
        st.stop()
    st.rerun()

st.title("Talent Market Scout")
st.caption("Enter a role and a location to get a market brief built from live Adzuna job ads.")
user = st.sidebar.text_input("Your name", "default")
currency = st.sidebar.text_input("Preferred currency", placeholder="INR, USD, or GBP")
review = st.sidebar.checkbox("Let me check the search plan first")
request = st.text_input("Hiring request", placeholder="Data Analyst, Bangalore")
if st.button("Get market brief") and request.strip():
    st.session_state.cfg = {"configurable": {"thread_id": uuid.uuid4().hex}, "max_concurrency": 1}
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
        report, notes = to_markdown(b).split("## Run notes")
        st.markdown(report)
        with st.expander("Run notes"):
            st.markdown(notes)
        st.download_button("Download JSON", json.dumps(b, indent=2), "brief.json")
        st.download_button("Download Markdown", to_markdown(b), "brief.md")