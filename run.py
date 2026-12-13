import argparse, json, pathlib, time, uuid
from dotenv import load_dotenv
from langchain_core.callbacks import UsageMetadataCallbackHandler
from langgraph.types import Command
from agent import build
from common import open_store, questions_text, to_markdown

load_dotenv()
ap = argparse.ArgumentParser()
ap.add_argument("request")
ap.add_argument("--name", default=uuid.uuid4().hex[:8], help="folder under samples/")
ap.add_argument("--user", default="default")
ap.add_argument("--review-plan", action="store_true")
ap.add_argument("--currency", default="", help="remembered quoting currency, such as INR or USD")
args = ap.parse_args()

usage = UsageMetadataCallbackHandler()
graph = build(open_store())
cfg = {"configurable": {"thread_id": uuid.uuid4().hex}, "callbacks": [usage], "max_concurrency": 1}
inp = {"request": args.request, "user": args.user, "review_plan": args.review_plan, "currency": args.currency.upper()}
timings = []
while inp is not None:
    nxt, last = None, time.perf_counter()
    for chunk in graph.stream(inp, cfg, stream_mode="updates"):
        for node, update in chunk.items():
            if node == "__interrupt__":
                value = update[0].value
                if "plan" in value:
                    print(json.dumps(value["plan"], indent=2))
                    text = input("Enter to approve, or JSON with fields to change: ")
                    try:
                        # an empty dict would not resume, so send a marker when nothing changes
                        nxt = Command(resume=json.loads(text or "{}") or {"approved": True})
                    except ValueError:
                        print("Not valid JSON; keeping the plan.")
                        nxt = Command(resume={"approved": True})
                else:
                    print("\n".join(value["questions"]))
                    nxt = Command(resume=input("Your answer: "))
            else:
                timings.append((node, round(time.perf_counter() - last, 2)))
                print("done:", *timings[-1])
        last = time.perf_counter()
    inp = nxt

state = graph.get_state(cfg).values
b = state["brief"]
b["run_notes"]["metrics"] = {"node_seconds": timings, "tokens": usage.usage_metadata}
out = pathlib.Path("samples") / args.name
out.mkdir(parents=True, exist_ok=True)
(out / "brief.json").write_text(json.dumps(b, indent=2), encoding="utf-8")
(out / "brief.md").write_text(to_markdown(b), encoding="utf-8")
(out / "questions.md").write_text(questions_text(b), encoding="utf-8")
(out / "postings.json").write_text(json.dumps({"postings": state.get("jobs", []), "analysis": state.get("results", [])}, indent=2), encoding="utf-8")
print(to_markdown(b), f"\n\nSaved to {out}")