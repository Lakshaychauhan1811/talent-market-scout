# Talent Market Scout

Turns a hiring request into an evidence-backed market brief. The agent is a LangGraph graph: it clarifies a vague request with a human, fetches live Adzuna postings through a tool the model calls, analyses them in parallel batches, and writes a structured brief whose numbers are computed in Python.

## Setup

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

macOS / Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Put `GROQ_API_KEY`, `ADZUNA_APP_ID`, and `ADZUNA_APP_KEY` in `.env`. Never commit that file.

```bash
python check.py                         # one Adzuna call, no LLM
python run.py "Data Analyst, Bangalore"
python run.py "Engineer, Texas"         # pauses; type an answer
python -m pytest -q
streamlit run app.py
```

## Sample runs to submit

Each command writes `brief.json`, `brief.md`, and `questions.md` under `samples/`.

```bash
python run.py "Data Analyst, Bangalore" --name clear
python run.py "Engineer, Texas" --name ambiguous
```

The first request should not pause. The second should ask 1–3 questions; answer them in the terminal. `questions.md` records what was asked. Commit the `samples/` folder. Do not commit `.env` or the assessment PDF.

## Graph

`assess -> ask (interrupt) -> assess -> plan -> approve (optional interrupt) -> fetch -> analyse (Send) -> check -> fetch again or write`

- **assess** decides whether the role and location are clear, and extracts a search spec.
- **ask** calls `interrupt()`. The run resumes with `Command(resume=...)` on the same `MemorySaver` thread. A clear request skips this node. At most two rounds, then the agent proceeds and records the assumption.
- **plan** drafts title variants, location, a date window, and a target count.
- **approve** is an optional second pause (`--review-plan` or the checkbox in the web UI). The user can edit the plan before any fetch.
- **fetch** binds `search_jobs` and lets the model choose the calls. If the model or the API fails, the plan is executed directly. Retries inside the tool cover rate limits, timeouts, and 5xx.
- **analyse** runs before the retry decision, because "enough" means enough *relevant* postings. Batches of 20 go out through `Send`. Only postings not yet scored are sent on a later pass.
- **check** fetches again while relevant postings are under 30, at most twice, then writes the brief with what it has.

Groq hosts the open-weight GPT-OSS models. The primary model is `openai/gpt-oss-120b`, with `openai/gpt-oss-20b` as a fallback when structured output fails.

## What the brief contains

JSON and Markdown, both with:

- **Summary** — 2–3 sentences. Any number in that prose must already appear in the computed facts.
- **Insights** — demand, pay, and skills. Each has a confidence tag, the posting count behind it, and the threshold that set the tag.
- **Recommendations** — suggested title, annual salary band, skills to lead the job description.
- **Hiring outlook** — exactly one of Favourable, Competitive, or Hard to fill, with a one-line reason. The sample is job ads, not candidate supply.
- **Run notes** — questions and answers, searches, postings fetched and analysed, and assumptions.

## Confidence thresholds

- Demand: High at 50+ relevant postings, Medium at 15+.
- Pay: High at 30+ employer-stated salaries and 40%+ disclosure, Medium at 10+. Predicted salaries are excluded. One currency, annual.
- Skills: never High. Adzuna truncates descriptions at 500 characters, so counts are undercounts. Medium at 10+.

## Web UI, plan approval, and memory

```bash
streamlit run app.py
python run.py "Data Analyst, Bangalore" --review-plan --user esha
```

Currency, work mode, and hiring company are kept per user in `memory.db` (a LangGraph `SqliteStore`) and reused on later runs. The name is not authentication. Currency is remembered, not converted. A remembered company is noted on the brief; the market search stays the open market.

## Requirements checklist

- **StateGraph.** `State` in `agent.py` is the typed state. Each field is commented.
- **Pause.** `ask` calls `interrupt()`. `run.py` and `app.py` resume with `Command(resume=...)` on the same thread.
- **Checkpointer.** `MemorySaver` is passed to `compile`.
- **Two routing decisions.** `assess` goes to `ask` or `plan`. `check` goes back to `fetch` or on to `write`.
- **Tool.** `search_jobs` is a LangChain `@tool`, and `fetch` binds it so the model chooses the calls.
- **Structured output.** The brief is a Pydantic `MarketBrief`. Counts are computed in `brief.py`, not parsed out of prose.
- **Web UI.** `streamlit run app.py` handles the question pause and the plan-approval pause.
- **Second pause.** `python run.py "Data Analyst, Bangalore" --review-plan` stops before any fetch.
- **Parallel batches.** `dispatch` uses `Send` in batches of 20.
- **Fallback.** Structured calls try `openai/gpt-oss-120b`, then `openai/gpt-oss-20b`.
- **Memory.** A LangGraph `SqliteStore` remembers currency, work mode, and company for `--user`. Pass `--currency INR` to set it. It is reused on the next run and is not converted.

## Deploy (Streamlit Community Cloud)

New app, this repo, entrypoint `app.py`. Paste the `.env` values into Secrets. The disk is temporary, so remembered preferences can disappear on restart. Visitors share your API quota.

## Limitations

Truncated descriptions. No currency conversion. Hourly pay outside India is detected when a figure is under 500 and scaled to a yearly equivalent. Skill aliases are a short list. Checkpoints live in memory and are lost when the process exits. Free-tier rate limits make large runs slow. Successful Adzuna responses are cached for one hour in `adzuna_cache.sqlite` (gitignored); the API keys are not part of the cache key.
