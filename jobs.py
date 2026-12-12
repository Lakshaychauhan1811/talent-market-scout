"""Adzuna exposed as a LangChain tool. Descriptions from this API are capped at 500 characters."""
import os, re, time
import requests
import requests_cache
from langchain_core.tools import tool

# Adzuna matches the words it is given, so "(Mid-Level, Hybrid)" or "Austin, TX" can return nothing.
STATES = {"al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California", "co": "Colorado",
          "ct": "Connecticut", "de": "Delaware", "fl": "Florida", "ga": "Georgia", "hi": "Hawaii", "id": "Idaho",
          "il": "Illinois", "in": "Indiana", "ia": "Iowa", "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana",
          "me": "Maine", "md": "Maryland", "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota", "ms": "Mississippi",
          "mo": "Missouri", "mt": "Montana", "ne": "Nebraska", "nv": "Nevada", "nh": "New Hampshire", "nj": "New Jersey",
          "nm": "New Mexico", "ny": "New York", "nc": "North Carolina", "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma",
          "or": "Oregon", "pa": "Pennsylvania", "ri": "Rhode Island", "sc": "South Carolina", "sd": "South Dakota",
          "tn": "Tennessee", "tx": "Texas", "ut": "Utah", "vt": "Vermont", "va": "Virginia", "wa": "Washington",
          "wv": "West Virginia", "wi": "Wisconsin", "wy": "Wyoming", "dc": "District of Columbia"}
COUNTRY_WORDS = {"us", "usa", "uk", "gb", "in", "india", "united states", "united kingdom", "united states of america"}

def clean_what(text):
    """Short keyword title. Parentheses and seniority words make Adzuna return no ads."""
    text = re.sub(r"\([^)]*\)", " ", text or "")
    text = re.sub(r"(?i)\b(mid[-\s]?level|senior|junior|entry[-\s]?level|remote|hybrid|on[-\s]?site|onsite)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip(" -,/")

def where_ladder(location):
    """City, then state, then the whole country. Each step is a place Adzuna can geocode."""
    parts = [p.strip() for p in re.split(r"[,/]", location or "") if p.strip()]
    parts = [p for p in parts if p.lower() not in COUNTRY_WORDS]
    city, state = "", ""
    if parts and parts[-1].lower() in STATES and len(parts) > 1:
        city, state = parts[0], STATES[parts[-1].lower()]
    elif parts:
        city = parts[0]
    ladder = []
    for place in (city, state, ""):
        if place not in ladder:
            ladder.append(place)
    return ladder or [""]

# Cache successful searches for one hour. Keys are not part of the cache identity.
session = requests_cache.CachedSession("adzuna_cache", expire_after=3600, ignored_parameters=["app_id", "app_key"])

def is_predicted(value) -> bool:
    """Adzuna sends 0/1, sometimes as an int and sometimes as a string."""
    return str(value).strip().lower() in {"1", "true"}

@tool(response_format="content_and_artifact")
def search_jobs(what: str, where: str = "", country: str = "in", max_days_old: int = 30, pages: int = 2):
    """Search job postings. what=job title; where=city or state ('' = whole country);
    country=Adzuna 2-letter code; pages=1-5 (50 results each)."""
    found, error = [], ""
    for page in range(1, min(max(pages, 1), 5) + 1):
        params = {"app_id": os.getenv("ADZUNA_APP_ID"), "app_key": os.getenv("ADZUNA_APP_KEY"),
                  "what": what, "where": where, "max_days_old": max_days_old, "results_per_page": 50}
        for attempt in range(3):
            try:
                r = session.get(f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}", params=params, timeout=15)
                if r.status_code == 429 or r.status_code >= 500:
                    error = f"HTTP {r.status_code}"
                    time.sleep(2 ** attempt * 2)
                    continue
                if r.status_code >= 400:
                    error, results = f"HTTP {r.status_code}", []
                    break
                results, error = r.json().get("results", []), ""
                break
            except (requests.RequestException, ValueError) as e:
                error, results = type(e).__name__, []  # never echo the URL: it holds the key
                time.sleep(2 ** attempt)
        else:
            results = []
        found += [{"id": str(j.get("id")), "title": j.get("title", ""),
                   "company": (j.get("company") or {}).get("display_name", ""),
                   "location": (j.get("location") or {}).get("display_name", ""),
                   "created": j.get("created", ""), "description": j.get("description", ""),
                   "url": re.sub(r"utm_source=[^&]+", "utm_source=removed", j.get("redirect_url") or ""),
                   "salary_min": j.get("salary_min"),
                   "salary_max": j.get("salary_max"),
                   "predicted": is_predicted(j.get("salary_is_predicted", "0"))} for j in results]
        if len(results) < 50:
            break
    return f"{len(found)} postings for '{what}' in '{where or country}'. {error}", found
