"""One Adzuna request, no LLM: verify keys and inspect the data."""
from dotenv import load_dotenv
from jobs import search_jobs

load_dotenv()
msg = search_jobs.invoke({"type": "tool_call", "id": "1", "name": "search_jobs",
                          "args": {"what": "data analyst", "where": "Bangalore", "pages": 1}})
jobs = msg.artifact
print(msg.content)
print("predicted salaries:", sum(j["predicted"] for j in jobs))
print("stated salaries:", sum(bool(j["salary_min"] or j["salary_max"]) and not j["predicted"] for j in jobs))
print("longest description:", max((len(j["description"]) for j in jobs), default=0))
