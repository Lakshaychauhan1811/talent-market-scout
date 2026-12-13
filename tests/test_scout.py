import json
from langgraph.types import Command
import agent, brief, jobs
from common import questions_text, to_markdown

def job(i, **kw):
    return {"id": str(i), "title": f"Data Analyst {i}", "company": "Acme", "location": "Bengaluru", "created": "2026-12-01",
            "description": "SQL and Postgres", "salary_min": 600000, "salary_max": 800000, "predicted": False, **kw}

def test_invented_skill_dropped_and_variants_merged():
    assert brief.verify_skills(job(1), ["Postgres", "PostgreSQL", "Spark"]) == ({"PostgreSQL"}, 1)

def test_predicted_and_missing_salary_excluded():
    s = brief.salary_stats([job(1), job(2, predicted=True), job(3, salary_min=None, salary_max=None)], "in")
    assert (s["n"], s["disclosure_pct"], s["median"]) == (1, 33, None)

def test_hallucinated_statistic_flagged():
    assert brief.unsupported_numbers("Demand rose 45% across 30 postings", {"n": 30}) == ["45"]

def test_predicted_flag_accepts_api_shapes():
    assert jobs.is_predicted(1) and jobs.is_predicted("1") and jobs.is_predicted(True)
    assert not jobs.is_predicted(0) and not jobs.is_predicted("0") and not jobs.is_predicted(False)

def test_salary_band_states_the_confidence():
    facts = {"currency": "INR", "salary": {"n": 5, "p25": 1100000, "median": 1100000, "p75": 1450000, "disclosure_pct": 12, "predicted_excluded": 0}}
    assert brief.salary_band(facts) == "INR 1,100,000 to 1,450,000 per year (Low confidence, 5 stated salaries, 12% disclose)"

def test_adzuna_queries_drop_words_that_return_nothing():
    assert jobs.clean_what("Software Engineer (Mid-Level, Hybrid)") == "Software Engineer"
    assert jobs.where_ladder("Austin, TX, US") == ["Austin", "Texas", ""]
    assert jobs.where_ladder("Bangalore, India") == ["Bangalore", ""]

def test_senior_title_counts_and_literal_skills_are_kept():
    assert brief.title_matches("Sr. Data Analyst", "Data Analyst")
    assert not brief.title_matches("Data Modeller", "Data Analyst")
    found = brief.lexicon_skills(job(1, description="SQL, Excel and Power BI"))
    assert {"SQL", "Excel", "Power BI"} <= found

def test_country_names_map_to_adzuna_codes():
    assert agent.country_code("India", "Bangalore") == "in"
    assert agent.country_code("United States", "Austin") == "us"
    assert agent.country_code("UK", "London") == "gb"
    assert agent.country_code("in", "Pune") == "in"

def test_each_insight_names_its_dimension_and_threshold():
    facts = brief.build_facts([job(i) for i in range(20)], {str(i): ["SQL"] for i in range(20)}, "in")
    assert {"Demand & volume", "Compensation", "Skills"} <= {i["dimension"] for i in facts["insights"]}
    assert all(i["justification"] and i["confidence"] in {"High", "Medium", "Low"} for i in facts["insights"])
    assert any("14 days" in i["finding"] for i in facts["insights"])

def test_pause_resume_and_two_broadening_retries(monkeypatch):
    class Msg: tool_calls = []
    monkeypatch.setattr(agent, "search_jobs", type("T", (), {"invoke": lambda self, c: type("R", (), {"artifact": [], "content": "0"})()})())
    class LLM:
        def bind_tools(self, *a, **k): return self
        def invoke(self, p): return Msg()
    def fake(schema, prompt):
        if schema is agent.SearchPlan:
            return agent.SearchPlan(titles=["Engineer"], location="Texas", max_days_old=30, target_postings=100)
        answered = "Software" in prompt
        return agent.Clarity(clear=answered, questions=[] if answered else ["Which kind?"], role="Engineer", location="Texas", country="us")
    monkeypatch.setattr(agent, "structured", fake)
    monkeypatch.setattr(agent, "models", lambda: [LLM()])
    g, cfg = agent.build(), {"configurable": {"thread_id": "t"}}
    assert "__interrupt__" in g.invoke({"request": "Engineer, Texas"}, cfg)
    out = g.invoke(Command(resume="Software, statewide"), cfg)
    assert out["attempt"] == 3 and out["brief"]["salary"]["n"] == 0

def test_over_200_postings_are_batched_once():
    sends = agent.dispatch({"spec": {}, "jobs": [job(i) for i in range(230)], "results": [{"ids": ["0"]}]})
    assert sum(len(s.arg["batch"]) for s in sends) == 229 and len(sends) == 12

def test_plan_pause_edit_and_memory(monkeypatch):
    class LLM:
        def bind_tools(self, *a, **k): raise RuntimeError("use plan fallback")
    seen = []
    class Tool:
        def invoke(self, c):
            seen.append(c["args"])
            return type("R", (), {"artifact": [], "content": "0"})()
    currency, company = iter(["INR", ""]), iter(["Joveo", ""])
    def fake(schema, prompt):
        if schema is agent.SearchPlan:
            return agent.SearchPlan(titles=["Analyst"], location="Pune", max_days_old=30, target_postings=50)
        return agent.Clarity(clear=True, role="Analyst", location="Pune", country="in", currency=next(currency), company=next(company))
    monkeypatch.setattr(agent, "structured", fake)
    monkeypatch.setattr(agent, "models", lambda: [LLM()])
    monkeypatch.setattr(agent, "search_jobs", Tool())
    g = agent.build()
    one, two = {"configurable": {"thread_id": "1"}}, {"configurable": {"thread_id": "2"}}
    assert "__interrupt__" in g.invoke({"request": "x", "user": "u", "review_plan": True}, one)
    g.invoke(Command(resume={"location": "Mumbai"}), one)
    assert seen[0]["where"] == "Mumbai"
    remembered = g.invoke({"request": "y", "user": "u"}, two)
    assert remembered["spec"]["currency"] == "INR"
    assert remembered["spec"]["company"] == "Joveo"

def test_send_merges_batches_and_brief_sections(monkeypatch):
    rows = [job(i, description="Must know SQL") for i in range(25)]
    class LLM:
        def bind_tools(self, *a, **k): return self
        def invoke(self, p):
            return type("M", (), {"tool_calls": [{"name": "search_jobs", "args": {"what": "Data Analyst"}, "id": "c1"}]})()
    class Tool:
        def invoke(self, c):
            assert c["type"] == "tool_call" and c["args"]["country"] == "in"
            return type("R", (), {"artifact": rows, "content": "25 postings"})()
    def fake(schema, prompt):
        if schema is agent.SearchPlan:
            return agent.SearchPlan(titles=["Data Analyst"], location="Bangalore", max_days_old=30, target_postings=40)
        if schema is agent.Batch:
            data = json.loads(prompt[prompt.rfind("["):])
            return agent.Batch(postings=[agent.Posting(id=row["id"], relevant=True, skills=["SQL", "Spark"]) for row in data])
        if schema is agent.Narrative:
            return agent.Narrative(summary="Employers are advertising this role.", job_title="Data Analyst",
                                   outlook="Competitive", outlook_reason="Several employers are hiring this profile.")
        return agent.Clarity(clear=True, role="Data Analyst", location="Bangalore", country="India")
    monkeypatch.setattr(agent, "structured", fake)
    monkeypatch.setattr(agent, "models", lambda: [LLM()])
    monkeypatch.setattr(agent, "search_jobs", Tool())
    out = agent.build().invoke({"request": "Data Analyst, Bangalore"}, {"configurable": {"thread_id": "batch"}})
    brief_out = out["brief"]
    assert out["spec"]["country"] == "in" and out["attempt"] == 3 and len(out["results"]) == 2
    assert brief_out["run_notes"]["relevant_postings"] == 25
    assert brief_out["checks"]["unsupported_skills_dropped"] == 25
    assert brief_out["hiring_outlook"]["label"] == "Competitive"
    assert brief_out["recommendations"]["salary_band"].startswith("INR ")
    md = to_markdown(brief_out)
    assert all(part in md for part in ("## Insights", "## Recommendations", "Hiring outlook", "## Run notes"))
    assert questions_text(brief_out).startswith("No clarifying questions")

def test_unsupported_country_is_not_searched_as_the_us(monkeypatch):
    def fake(schema, prompt):
        if schema is agent.SearchPlan:
            raise RuntimeError("model down")
        return agent.Clarity(clear=True, role="Analyst", location="Tokyo", country="jp")
    class Tool:
        def invoke(self, c):
            raise AssertionError("must not search")
    monkeypatch.setattr(agent, "structured", fake)
    monkeypatch.setattr(agent, "search_jobs", Tool())
    out = agent.build().invoke({"request": "Analyst, Tokyo"}, {"configurable": {"thread_id": "jp"}})
    assert out["spec"]["country"] == "" and "does not cover" in out["brief"]["summary"]