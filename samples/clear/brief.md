# Market brief: Data Analyst

The sample shows 38 relevant Data Analyst postings in Bangalore, of which 24 were created in the past two weeks, and top employers include Eurofins GSC IT DC (3), Smiths Detection (2), Euromonitor (2), HyrHub (2) and India’s first online school (1). Median annual pay is INR 1,100,000 with the middle 50% ranging from INR 1,100,000 to INR 1,450,000, and only 13% of postings disclose salary. Skills such as SQL, Power BI, Business Intelligence, Data Analytics and Statistics appear in at least 2‑3 of the 38 postings.

**Hiring outlook: Competitive.** 38 relevant postings were identified, with 24 posted in the last 14 days, indicating strong employer demand in Bangalore

## Insights

- Demand & volume · Medium · n=38 — 38 relevant postings in the sample, dated 2026-11-12 to 2026-12-12 (High at 50+ relevant postings, Medium at 15+, otherwise Low. This sample has 38.)

- Demand & volume · Medium · n=24 — 24 of 38 relevant postings were created in the last 14 days (High at 50+ relevant postings, Medium at 15+, otherwise Low. This sample has 38. Recency uses the sample-size rule, not the size of the recent subset.)

- Demand & volume · Medium · n=10 — Top employers: Eurofins GSC IT DC (3), Smiths Detection (2), Euromonitor (2), HyrHub (2), India’s first online school (1) (High at 50+ relevant postings, Medium at 15+, otherwise Low. This sample has 38. Counts are the top employers inside this sample.)

- Compensation · Low · n=5 — Median annual pay INR 1,100,000, middle 50% 1,100,000 to 1,450,000; 13% disclose pay (High at 30+ employer-stated salaries and at least 40% disclosure, Medium at 10+, otherwise Low. Predicted salaries are excluded. Stated salaries: 5; disclosure: 13%.)

- Skills · Low · n=3 — SQL appears in at least 3 of 38 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 3 postings.)

- Skills · Low · n=2 — Power BI appears in at least 2 of 38 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 2 postings.)

- Skills · Low · n=2 — Business Intelligence appears in at least 2 of 38 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 2 postings.)

- Skills · Low · n=2 — Data Analytics appears in at least 2 of 38 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 2 postings.)

- Skills · Low · n=2 — Statistics appears in at least 2 of 38 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 2 postings.)

## Recommendations

- Suggested title: Data Analyst

- Salary band: INR 1,100,000 to 1,450,000 per year (Low confidence, 5 stated salaries, 13% disclose)

- Lead the job description with: SQL, Power BI, Business Intelligence, Data Analytics, Statistics

## Run notes

```json
{
  "questions_and_answers": [],
  "plan": {
    "titles": [
      "Data Analyst",
      "Data Analyst Engineer",
      "Data Analyst Specialist"
    ],
    "location": "Bangalore",
    "max_days_old": 30,
    "target_postings": 100
  },
  "searches": [
    {
      "what": "Data Analyst",
      "where": "Bangalore",
      "max_days_old": 30,
      "pages": 2,
      "country": "in",
      "result": "100 postings for 'Data Analyst' in 'Bangalore'. "
    }
  ],
  "postings_fetched": 99,
  "postings_analysed": 38,
  "relevant_postings": 38,
  "confidence_rules": {
    "demand": "High at 50+ relevant postings, Medium at 15+, otherwise Low.",
    "compensation": "High at 30+ employer-stated salaries and at least 40% disclosure, Medium at 10+, otherwise Low. Predicted salaries are excluded.",
    "skills": "Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low."
  },
  "assumptions": [
    "Skills come from truncated Adzuna snippets, so counts are undercounts.",
    "Adzuna-predicted salaries excluded: 0.",
    "No currency conversion; pay is annual, in the country's currency."
  ],
  "metrics": {
    "node_seconds": [
      [
        "assess",
        3.42
      ],
      [
        "plan",
        6.61
      ],
      [
        "approve",
        0.0
      ],
      [
        "fetch",
        2.28
      ],
      [
        "analyse",
        5.33
      ],
      [
        "analyse",
        8.18
      ],
      [
        "analyse",
        36.54
      ],
      [
        "analyse",
        26.22
      ],
      [
        "analyse",
        18.33
      ],
      [
        "check",
        0.0
      ],
      [
        "write",
        9.01
      ]
    ],
    "tokens": {
      "openai/gpt-oss-120b": {
        "output_token_details": {
          "reasoning": 6207
        },
        "output_tokens": 7872,
        "input_tokens": 15387,
        "input_token_details": {
          "cache_read": 768
        },
        "total_tokens": 23259
      },
      "openai/gpt-oss-20b": {
        "input_tokens": 318,
        "output_tokens": 572,
        "total_tokens": 890,
        "output_token_details": {
          "reasoning": 527
        }
      }
    }
  },
  "checks": {
    "unsupported_skills_dropped": 5,
    "failed_batches": 0,
    "narrative": "passed"
  }
}
```