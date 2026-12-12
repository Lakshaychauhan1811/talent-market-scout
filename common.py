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
    rec, notes, checks = b["recommendations"], b["run_notes"], b["checks"]
    outlook = b["hiring_outlook"]
    lines = [f"# Market brief: {rec['job_title']}", b["summary"],
             f"**Hiring outlook: {outlook['label']}.** {outlook['reason'].rstrip('.')}.", "## Insights"]
    lines.append("\n".join(f"- **{i['confidence']}** ({i['postings']} postings): {i['finding']}" for i in b["insights"]))
    recs = [f"- Job title: {rec['job_title']}", f"- Salary band: {rec['salary_band']}",
            f"- Skills to lead with: {', '.join(rec['top_skills']) or 'not enough data'}"]
    if rec.get("hiring_company"):
        recs.append(f"- Hiring company: {rec['hiring_company']} (figures describe the open market)")
    lines += ["## Recommendations", "\n".join(recs), "## How confidence is set",
              "\n".join(f"- {name.title()}: {rule}" for name, rule in notes["confidence_rules"].items())]
    run = [f"- Asked: {' '.join(t['questions'])} Answer: {t['reply']}" for t in notes["questions_and_answers"]]
    run += [f"- Searched '{s['what']}' in '{s['where'] or 'whole country'}', last {s['max_days_old']} days" for s in notes["searches"]]
    run += [f"- Fetched {notes['postings_fetched']} postings, {notes['relevant_postings']} relevant",
            f"- Unsupported skills removed: {checks['unsupported_skills_dropped']}. Failed batches: {checks['failed_batches']}"]
    run += [f"- {a}" for a in notes["assumptions"]]
    lines += ["## Run notes", "\n".join(run)]
    return "\n\n".join(lines) + "\n"