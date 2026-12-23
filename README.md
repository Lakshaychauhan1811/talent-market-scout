# Talent Market Scout

I built this agent to answer three questions a hiring team asks about a role: how much demand there is, what it pays and which skills employers want. You give it a role and a location, it asks if something is unclear, reads live job ads from Adzuna and writes a short market brief.

It uses Python, LangGraph, LangChain, Groq and FastAPI.

## Setup

    python -m venv .venv
    .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env          # macOS/Linux: cp

Add your Groq and Adzuna keys to `.env`.

## Run

    uvicorn server:app --reload
    python run.py "Data Analyst, Bangalore" --name my-run
    python run.py "Engineer, Texas" --review-plan
    python -m pytest -q

The first command starts the web UI at `http://127.0.0.1:8000`. To test the UI with sample data (`samples/ambiguous/brief.json`) without calling Groq or Adzuna, run `MOCK=1 uvicorn server:app --reload` (in PowerShell: `$env:MOCK="1"; uvicorn server:app --reload`).

`check.py` makes one Adzuna request to test your keys. The CLI saves each run under `samples/`. The two there are a clear request (`clear`) and a vague one (`ambiguous`).

## How it works

`assess -> ask -> assess -> plan -> approve -> fetch -> analyse -> check -> write`

- A vague request pauses with `interrupt()` and resumes with `Command(resume=...)`. I allow two rounds of questions.
- The model searches through a LangChain tool. Postings are analysed in batches with `Send`.
- If fewer than 30 postings are relevant, the search is broadened, at most twice.
- Python calculates pay, counts and confidence. The model handles relevance, skills and wording.
- `approve` is an optional pause to edit the search plan.
- Currency, work mode and company preferences are stored per user name.

## Limitations

- Adzuna returns only 500 characters of each description, so skills are undercounted.
- Pay uses only salaries employers state, which can be very few. Currency is not converted.
- Free-tier limits make a run take a few minutes.
- Paused runs are lost on restart, and the user name is not a login.