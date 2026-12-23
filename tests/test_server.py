import json
import time
import pytest
from fastapi.testclient import TestClient

import common

# Replace common.open_store with an in-memory SQLite store BEFORE importing server,
# because server.py calls build(open_store()) at import time.
_real_open_store = common.open_store
common.open_store = lambda path=":memory:": _real_open_store(":memory:")

import agent
import server


def make_job(i, **kw):
    return {
        "id": str(i),
        "title": f"Data Analyst {i}",
        "company": "Acme",
        "location": "Bengaluru",
        "created": "2026-12-01",
        "description": "SQL and Postgres",
        "salary_min": 600000,
        "salary_max": 800000,
        "predicted": False,
        **kw,
    }


@pytest.fixture
def fake_agent(monkeypatch):
    rows = [make_job(i) for i in range(15)]

    class LLM:
        def bind_tools(self, *args, **kwargs):
            return self

        def invoke(self, prompt):
            return type(
                "Msg",
                (),
                {"tool_calls": [{"name": "search_jobs", "args": {"what": "Data Analyst"}, "id": "c1"}]},
            )()

    class FakeSearchTool:
        def invoke(self, call):
            return type("Res", (), {"artifact": rows, "content": f"{len(rows)} postings"})()

    def fake_structured(schema, prompt):
        if schema is agent.SearchPlan:
            return agent.SearchPlan(
                titles=["Data Analyst"],
                location="Bangalore",
                max_days_old=30,
                target_postings=40,
            )
        if schema is agent.Batch:
            data = json.loads(prompt[prompt.rfind("[") :])
            return agent.Batch(
                postings=[agent.Posting(id=r["id"], relevant=True, skills=["SQL"]) for r in data]
            )
        if schema is agent.Narrative:
            return agent.Narrative(
                summary="Employers are actively hiring Data Analysts in Bangalore.",
                job_title="Data Analyst",
                outlook="Competitive",
                outlook_reason="Steady hiring across multiple employers.",
            )
        # Clarity: treat "Vague" without an answer as unclear
        is_vague = "Vague" in prompt and "Analytics" not in prompt
        return agent.Clarity(
            clear=not is_vague,
            questions=["Which role or specialization?"] if is_vague else [],
            role="Data Analyst",
            location="Bangalore",
            country="in",
        )

    monkeypatch.setattr(agent, "structured", fake_structured)
    monkeypatch.setattr(agent, "models", lambda: [LLM()])
    monkeypatch.setattr(agent, "search_jobs", FakeSearchTool())
    return TestClient(server.app)


def wait_until_settled(client, run_id, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        res = client.get(f"/api/runs/{run_id}")
        assert res.status_code == 200
        body = res.json()
        if body["status"] != "running":
            return body
        time.sleep(0.02)
    raise AssertionError(f"Run {run_id} did not settle within {timeout}s")


def test_clear_request_reaches_done(fake_agent):
    res = fake_agent.post("/api/runs", json={"request": "Data Analyst, Bangalore"})
    assert res.status_code == 200
    run_id = res.json()["id"]

    data = wait_until_settled(fake_agent, run_id)
    assert data["status"] == "done"
    assert data["brief"]["hiring_outlook"]["label"] == "Competitive"
    assert "## Insights" in data["markdown"]


def test_vague_request_pauses_with_questions_then_resumes_to_done(fake_agent):
    res = fake_agent.post("/api/runs", json={"request": "Vague, Bangalore"})
    assert res.status_code == 200
    run_id = res.json()["id"]

    paused = wait_until_settled(fake_agent, run_id)
    assert paused["status"] == "questions"
    assert paused["questions"] == ["Which role or specialization?"]

    resumed = fake_agent.post(f"/api/runs/{run_id}/resume", json={"answer": "Analytics"})
    assert resumed.status_code == 200

    done = wait_until_settled(fake_agent, run_id)
    assert done["status"] == "done"
    assert done["brief"]["run_notes"]["relevant_postings"] == 15


def test_plan_approval_with_empty_body_reaches_done(fake_agent):
    res = fake_agent.post(
        "/api/runs",
        json={"request": "Data Analyst, Bangalore", "review_plan": True},
    )
    assert res.status_code == 200
    run_id = res.json()["id"]

    paused = wait_until_settled(fake_agent, run_id)
    assert paused["status"] == "plan"
    assert paused["plan"]["titles"] == ["Data Analyst"]

    resumed = fake_agent.post(f"/api/runs/{run_id}/resume", json={})
    assert resumed.status_code == 200

    done = wait_until_settled(fake_agent, run_id)
    assert done["status"] == "done"


def test_empty_request_gives_400(fake_agent):
    res = fake_agent.post("/api/runs", json={"request": "   "})
    assert res.status_code == 400


def test_unknown_run_gives_404(fake_agent):
    assert fake_agent.get("/api/runs/missing-id").status_code == 404
    assert fake_agent.post("/api/runs/missing-id/resume", json={}).status_code == 404


def test_resuming_non_paused_run_gives_409(fake_agent):
    res = fake_agent.post("/api/runs", json={"request": "Data Analyst, Bangalore"})
    run_id = res.json()["id"]
    done = wait_until_settled(fake_agent, run_id)
    assert done["status"] == "done"

    resumed = fake_agent.post(f"/api/runs/{run_id}/resume", json={})
    assert resumed.status_code == 409
