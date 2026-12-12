"""Shared by the CLI and web UI: persistent preferences and Markdown rendering."""
import json, sqlite3
from langgraph.store.sqlite import SqliteStore

def open_store(path="memory.db"):
    store = SqliteStore(sqlite3.connect(path, check_same_thread=False, isolation_level=None))
    store.setup()
    return store

def questions_text(b):
    """The questions the agent asked, saved next to each sample brief."""
    turns = (b.get("run_notes") or {}).get("questions_and_answers") or []
    if not turns:
        return "No clarifying questions. The request was treated as clear.\n"
    blocks = []
    for turn in turns:
        asked = "\n".join(f"- {q}" for q in turn.get("questions", []))
        blocks.append(f"Questions:\n{asked}\n\nAnswer:\n{turn.get('reply', '')}")
    return "\n\n".join(blocks) + "\n"

def to_markdown(b):
    rec = b.get("recommendations") or {}
    outlook = b.get("hiring_outlook") or {"label": b["outlook"], "reason": b["outlook_reason"]}
    pay = b["salary"]
    band = rec.get("salary_band") or (f"{b['currency']} {pay['p25']:,} to {pay['p75']:,} per year" if pay["median"] else "not enough employer-stated salary data")
    title = rec.get("job_title") or b["job_title"]
    skills = ", ".join(rec.get("top_skills") or b["top_skills"]) or "not enough data"
    lines = [f"# Market brief: {title}", b["summary"], f"**Hiring outlook: {outlook['label']}.** {outlook['reason']}", "## Insights"]
    for i in b["insights"]:
        why = f" ({i['justification']})" if i.get("justification") else ""
        dim = f"{i['dimension']} · " if i.get("dimension") else ""
        lines.append(f"- {dim}{i['confidence']} · n={i['postings']} — {i['finding']}{why}")
    lines += ["## Recommendations", f"- Suggested title: {title}", f"- Salary band: {band}", f"- Lead the job description with: {skills}"]
    if rec.get("hiring_company"):
        lines.append(f"- Hiring company on file: {rec['hiring_company']}. This brief is the open market, not that company's own ads.")
    lines += ["## Run notes", "```json\n" + json.dumps({**b["run_notes"], "checks": b["checks"]}, indent=2) + "\n```"]
    return "\n\n".join(lines)
