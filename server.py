"""Small FastAPI backend: starts a graph run, reports progress and resumes it after a pause."""
import copy
import json
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from langgraph.types import Command
from pydantic import BaseModel, Field

from agent import build
from common import open_store, to_markdown

load_dotenv()
graph = build(open_store())
BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"
MOCK_BRIEF = BASE / "samples" / "ambiguous" / "brief.json"
worker = ThreadPoolExecutor(max_workers=1)  # one run at a time, to stay within Groq limits
lock = threading.Lock()
runs = {}        # run id -> latest status; lost on restart, like the MemorySaver checkpoints
mock_state = {}  # run id -> mock progress state when MOCK=1

app = FastAPI(title="Talent Market Scout")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class NewRun(BaseModel):
    request: str = Field(max_length=500)
    user: str = "default"
    review_plan: bool = False
    currency: str = Field(default="", max_length=10)


class Resume(BaseModel):
    answer: str | None = None                  # reply to clarifying questions
    titles: list[str] | None = Field(default=None, min_length=1, max_length=3)  # plan edits
    location: str | None = None
    max_days_old: int | None = Field(default=None, ge=1, le=90)


def mock_work(run_id, payload):
    """Simulate clarifying questions, optional plan review, and final brief from sample data."""
    try:
        if not isinstance(payload, Command):
            time.sleep(0.4)
            sample = json.loads(MOCK_BRIEF.read_text(encoding="utf-8"))
            mock_state[run_id] = {"stage": 1, "review_plan": payload.get("review_plan", False), "brief": sample}
            questions = sample["run_notes"]["questions_and_answers"][0]["questions"]
            runs[run_id] = {"status": "questions", "questions": questions}
            return

        state = mock_state[run_id]
        stage = state["stage"]
        sample = copy.deepcopy(state["brief"])

        if stage in (1, 2):
            for node in ("ask", "assess"):
                runs[run_id] = {"status": "running", "node": node}
                time.sleep(0.4)
            if stage == 1 and "unsure" in str(payload.value).lower():
                state["stage"] = 2
                runs[run_id] = {"status": "questions", "questions": ["Which engineering specialization should we prioritize?"]}
                return
            if state["review_plan"]:
                state["stage"] = 3
                runs[run_id] = {"status": "plan", "plan": sample["run_notes"]["plan"]}
                return
            steps = ("plan", "fetch", "check")
        else:
            if isinstance(payload.value, dict) and not payload.value.get("approved"):
                sample["run_notes"]["plan"].update(payload.value)
            steps = ("fetch", "check")

        for node in steps:
            runs[run_id] = {"status": "running", "node": node}
            time.sleep(0.4)
        runs[run_id] = {"status": "done", "brief": sample, "markdown": to_markdown(sample)}
    except Exception as error:
        runs[run_id] = {"status": "error", "error": type(error).__name__}


def work(run_id, payload):
    """Run the graph until it pauses or finishes. The thread id is what lets it resume."""
    if os.getenv("MOCK") == "1":
        mock_work(run_id, payload)
        return
    config = {"configurable": {"thread_id": run_id}, "max_concurrency": 1}
    try:
        for chunk in graph.stream(payload, config, stream_mode="updates"):
            for node in chunk:
                if node != "__interrupt__":
                    runs[run_id] = {"status": "running", "node": node}
        snapshot = graph.get_state(config)
        pauses = [i.value for task in snapshot.tasks for i in task.interrupts]
        if pauses:
            kind = "questions" if "questions" in pauses[0] else "plan"
            runs[run_id] = {"status": kind, kind: pauses[0][kind]}
        else:
            brief = snapshot.values["brief"]
            runs[run_id] = {"status": "done", "brief": brief, "markdown": to_markdown(brief)}
    except Exception as error:  # send only the type: a message could contain a URL with a key
        runs[run_id] = {"status": "error", "error": type(error).__name__}


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.post("/api/runs")
def create_run(body: NewRun):
    if not body.request.strip():
        raise HTTPException(400, "Hiring request cannot be empty.")
    run_id = uuid.uuid4().hex
    runs[run_id] = {"status": "running", "node": None}
    worker.submit(work, run_id, {"request": body.request.strip(), "user": body.user.strip() or "default",
                                 "review_plan": body.review_plan, "currency": body.currency.strip().upper()})
    return {"id": run_id, "status": "running"}


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    if run_id not in runs:
        raise HTTPException(404, "Run not found.")
    return {"id": run_id, **runs[run_id]}


@app.post("/api/runs/{run_id}/resume")
def resume_run(run_id: str, body: Resume):
    with lock:  # stops a double click from resuming twice
        if run_id not in runs:
            raise HTTPException(404, "Run not found.")
        status = runs[run_id]["status"]
        if status not in ("questions", "plan"):
            raise HTTPException(409, "Run is not paused.")
        runs[run_id] = {"status": "running", "node": "ask" if status == "questions" else "approve"}
    if status == "questions":
        value = (body.answer or "").strip() or "no preference"
    else:
        edits = body.model_dump(exclude={"answer"}, exclude_none=True)
        value = edits or {"approved": True}  # LangGraph ignores an empty dict and would pause again
    worker.submit(work, run_id, Command(resume=value))
    return {"id": run_id, "status": "running"}
