"""Deterministic statistics and validation. No LLM calls here."""
import re, statistics
from collections import Counter
from datetime import datetime, timezone

ALIASES = {"postgres": "PostgreSQL", "postgresql": "PostgreSQL", "js": "JavaScript", "javascript": "JavaScript",
           "powerbi": "Power BI", "power bi": "Power BI", "k8s": "Kubernetes", "kubernetes": "Kubernetes",
           "ms excel": "Excel", "excel": "Excel", "sql": "SQL", "aws": "AWS", "python": "Python"}
GENERIC = {"reports", "reporting", "analytics", "analysis", "data", "communication", "ai", "search", "dashboards"}
LEXICON = [("SQL", r"\bsql\b"), ("Python", r"\bpython\b"), ("Excel", r"\bexcel\b"), ("Power BI", r"\bpower\s*bi\b"),
           ("Tableau", r"\btableau\b"), ("Spark", r"\b(?:apache\s+)?spark\b"), ("AWS", r"\baws\b"), ("Azure", r"\bazure\b"),
           ("Statistics", r"\bstatistics\b"), ("Machine Learning", r"\bmachine learning\b"), ("Pandas", r"\bpandas\b"),
           ("ETL", r"\betl\b"), ("Snowflake", r"\bsnowflake\b"), ("Java", r"\bjava\b"), ("JavaScript", r"\bjavascript\b"),
           ("TypeScript", r"\btypescript\b"), ("React", r"\breact\b"), ("Kubernetes", r"\bkubernetes\b|\bk8s\b"),
           ("Docker", r"\bdocker\b"), ("PostgreSQL", r"\bpostgres(?:ql)?\b"), ("DAX", r"\bdax\b"), ("Looker", r"\blooker\b"),
           ("Salesforce", r"\bsalesforce\b"), ("SAP", r"\bsap\b"), ("Git", r"\bgit\b"), ("Node.js", r"\bnode\.?js\b")]

CURRENCIES = {"in": "INR", "us": "USD", "gb": "GBP", "ca": "CAD", "au": "AUD", "nz": "NZD", "sg": "SGD", "za": "ZAR",
              "ch": "CHF", "br": "BRL", "mx": "MXN", "pl": "PLN", "at": "EUR", "be": "EUR", "de": "EUR", "es": "EUR",
              "fr": "EUR", "it": "EUR", "nl": "EUR"}

DEMAND_RULE = "High at 50+ relevant postings, Medium at 15+, otherwise Low."
PAY_RULE = ("High at 30+ employer-stated salaries and at least 40% disclosure, Medium at 10+, otherwise Low. "
            "Predicted salaries are excluded.")
SKILL_RULE = ("Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. "
              "Medium at 10+ postings, otherwise Low.")

def dedupe(jobs):
    seen, out = set(), []
    for j in jobs:
        keys = {j["id"], tuple(re.sub(r"\W", "", j[k].lower()) for k in ("title", "company", "location"))}
        if not keys & seen:
            seen |= keys
            out.append(j)
    return out

def title_matches(title, role):
    """'Sr. Data Analyst' is the same role; 'Data Modeller' is not."""
    skip = {"senior", "junior", "lead", "staff", "principal", "mid", "level"}
    words = [w for w in re.findall(r"[a-z0-9]+", (role or "").lower()) if w not in skip]
    text = re.sub(r"[^a-z0-9]+", " ", (title or "").lower())
    return bool(words) and re.search(r"\b" + r"\s+".join(map(re.escape, words)) + r"\b", text) is not None

def lexicon_skills(job):
    """Skills spelled out in the posting, counted once. The model often skips these."""
    text = f"{job.get('title', '')} {job.get('description', '')}".lower()
    return {name for name, pattern in LEXICON if re.search(pattern, text)}

def verify_skills(job, skills):
    """Keep a skill only if it (or a known alias) literally appears in this posting."""
    text = f"{job['title']} {job['description']}".lower()
    kept, dropped = set(), 0
    for s in skills:
        name = ALIASES.get(s.strip().lower(), s.strip())
        forms = {s.strip().lower(), name.lower()} | {a for a, c in ALIASES.items() if c == name}
        if any(re.search(rf"(?<![\w]){re.escape(f)}(?![\w+#])", text) for f in forms if f):
            kept.add(name)
        else:
            dropped += 1
    return kept, dropped

def salary_stats(jobs, country):
    values = []
    for j in jobs:
        pay = [v for v in (j["salary_min"], j["salary_max"]) if v and v > 0]
        if j["predicted"] or not pay:
            continue
        mid = sum(pay) / len(pay)
        if country != "in" and mid < 500:
            mid *= 2080          # looks hourly
        if mid >= (50_000 if country == "in" else 10_000):
            values.append(mid)
    q = statistics.quantiles(values, n=4, method="inclusive") if len(values) >= 3 else None
    return {"n": len(values), "p25": q and round(q[0]), "median": q and round(q[1]), "p75": q and round(q[2]),
            "disclosure_pct": round(100 * len(values) / len(jobs)) if jobs else 0,
            "predicted_excluded": sum(j["predicted"] for j in jobs)}

def confidence(n, high, medium):
    return "High" if n >= high else "Medium" if n >= medium else "Low"

def recent_count(jobs, days=14):
    now = datetime.now(timezone.utc)
    n = 0
    for j in jobs:
        try:
            created = datetime.strptime((j.get("created") or "")[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if (now - created).days <= days:
            n += 1
    return n

def build_facts(jobs, skills_by_id, country):
    names = {}  # one spelling per skill, ignoring case
    counts = Counter(s for j in jobs for s in {names.setdefault(x.lower(), x) for x in skills_by_id.get(j["id"], ())})
    dates = sorted(j["created"][:10] for j in jobs if j["created"])
    pay = salary_stats(jobs, country)
    currency = CURRENCIES.get(country, "local currency")
    demand = confidence(len(jobs), 50, 15)
    demand_why = f"{DEMAND_RULE} This sample has {len(jobs)}."
    start, end = (dates[0] if dates else "n/a"), (dates[-1] if dates else "n/a")
    recent = recent_count(jobs)
    insights = [
        {"dimension": "Demand & volume",
         "finding": f"{len(jobs)} relevant postings in the sample, dated {start} to {end}",
         "confidence": demand, "postings": len(jobs), "justification": demand_why},
        {"dimension": "Demand & volume",
         "finding": f"{recent} of {len(jobs)} relevant postings were created in the last 14 days",
         "confidence": demand, "postings": recent,
         "justification": demand_why + " Recency uses the sample-size rule, not the size of the recent subset."},
    ]
    employers = Counter(j["company"] for j in jobs if j["company"]).most_common(5)
    if employers:
        insights.append({"dimension": "Demand & volume",
                         "finding": "Top employers: " + ", ".join(f"{e} ({c})" for e, c in employers),
                         "confidence": demand, "postings": sum(c for _, c in employers),
                         "justification": demand_why + " Counts are the top employers inside this sample."})
    if pay["median"]:
        level = pay_confidence(pay)
        text = (f"Median annual pay {currency} {pay['median']:,}, middle 50% {pay['p25']:,} to {pay['p75']:,}; "
                f"{pay['disclosure_pct']}% disclose pay")
    else:
        level, text = "Low", "Too few employer-stated salaries to give a range"
    insights.append({"dimension": "Compensation", "finding": text, "confidence": level, "postings": pay["n"],
                     "justification": f"{PAY_RULE} Stated salaries: {pay['n']}; disclosure: {pay['disclosure_pct']}%."})
    top = counts.most_common(8)
    for skill, c in top[:5]:     # capped at Medium: descriptions are truncated snippets
        insights.append({"dimension": "Skills",
                         "finding": f"{skill} appears in at least {c} of {len(jobs)} postings",
                         "confidence": "Medium" if c >= 10 else "Low", "postings": c,
                         "justification": f"{SKILL_RULE} Counted in {c} postings."})
    return {"insights": insights, "salary": pay, "currency": currency, "top_skills": [s for s, _ in top[:5]]}

def pay_confidence(pay):
    level = confidence(pay["n"], 30, 10)
    if level == "High" and pay["disclosure_pct"] < 40:
        level = "Medium"
    return level

def salary_band(facts):
    pay = facts["salary"]
    if not pay["median"]:
        return "not enough employer-stated salary data"
    level = pay_confidence(pay)
    return (f"{facts['currency']} {pay['p25']:,} to {pay['p75']:,} per year "
            f"({level} confidence, {pay['n']} stated salaries, {pay['disclosure_pct']}% disclose)")

def unsupported_numbers(text, facts):
    """Numbers in LLM prose that do not occur in the computed facts."""
    def nums(s): return {n.replace(",", "").rstrip(".") for n in re.findall(r"\d[\d,.]*", s)}
    return sorted(nums(text) - nums(str(facts)))