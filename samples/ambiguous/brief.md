# Market brief: Software engineer

Austin sees strong demand for software engineers, with 90 relevant postings in the past month and 65 posted in the last 14 days. Top employers include Elastic (12 postings), Charles Schwab (4), Emerson (4), Oracle Corporation (3) and Procore (3). Median annual pay is USD 156,100, with 22% of postings disclosing salary.

**Hiring outlook: Competitive.** 90 relevant postings in Austin with 65 posted in the last 14 days show strong hiring activity

## Insights

- Demand & volume · High · n=90 — 90 relevant postings in the sample, dated 2026-11-12 to 2026-12-11 (High at 50+ relevant postings, Medium at 15+, otherwise Low. This sample has 90.)

- Demand & volume · High · n=65 — 65 of 90 relevant postings were created in the last 14 days (High at 50+ relevant postings, Medium at 15+, otherwise Low. This sample has 90. Recency uses the sample-size rule, not the size of the recent subset.)

- Demand & volume · High · n=26 — Top employers: Elastic (12), Charles Schwab (4), Emerson (4), Oracle Corporation (3), Procore (3) (High at 50+ relevant postings, Medium at 15+, otherwise Low. This sample has 90. Counts are the top employers inside this sample.)

- Compensation · Medium · n=20 — Median annual pay USD 156,100, middle 50% 122,000 to 177,500; 22% disclose pay (High at 30+ employer-stated salaries and at least 40% disclosure, Medium at 10+, otherwise Low. Predicted salaries are excluded. Stated salaries: 20; disclosure: 22%.)

- Skills · Low · n=6 — Java appears in at least 6 of 90 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 6 postings.)

- Skills · Low · n=5 — Linux appears in at least 5 of 90 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 5 postings.)

- Skills · Low · n=5 — Python appears in at least 5 of 90 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 5 postings.)

- Skills · Low · n=4 — cloud-native appears in at least 4 of 90 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 4 postings.)

- Skills · Low · n=4 — C/C++ appears in at least 4 of 90 postings (Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low. Counted in 4 postings.)

## Recommendations

- Suggested title: Software engineer

- Salary band: USD 122,000 to 177,500 per year (Medium confidence, 20 stated salaries, 22% disclose)

- Lead the job description with: Java, Linux, Python, cloud-native, C/C++

## Run notes

```json
{
  "questions_and_answers": [
    {
      "questions": [
        "What specific engineering role are you looking for?",
        "Which city in Texas do you prefer?"
      ],
      "reply": "Software engineer in Austin"
    }
  ],
  "plan": {
    "titles": [
      "software engineer",
      "backend engineer",
      "fullstack engineer"
    ],
    "location": "Austin",
    "max_days_old": 30,
    "target_postings": 100
  },
  "searches": [
    {
      "what": "software engineer",
      "where": "Austin",
      "max_days_old": 30,
      "pages": 2,
      "country": "us",
      "result": "100 postings for 'software engineer' in 'Austin'. "
    }
  ],
  "postings_fetched": 95,
  "postings_analysed": 90,
  "relevant_postings": 90,
  "confidence_rules": {
    "demand": "High at 50+ relevant postings, Medium at 15+, otherwise Low.",
    "compensation": "High at 30+ employer-stated salaries and at least 40% disclosure, Medium at 10+, otherwise Low. Predicted salaries are excluded.",
    "skills": "Capped at Medium: Adzuna returns only a 500-character description, so skill counts are undercounts. Medium at 10+ postings, otherwise Low."
  },
  "assumptions": [
    "Skills come from truncated Adzuna snippets, so counts are undercounts.",
    "Adzuna-predicted salaries excluded: 70.",
    "No currency conversion; pay is annual, in the country's currency.",
    "Adzuna country code set to us from the location."
  ],
  "metrics": {
    "node_seconds": [
      [
        "assess",
        3.23
      ],
      [
        "ask",
        0.0
      ],
      [
        "assess",
        8.2
      ],
      [
        "plan",
        1.8
      ],
      [
        "approve",
        0.0
      ],
      [
        "fetch",
        7.79
      ],
      [
        "analyse",
        5.84
      ],
      [
        "analyse",
        0.31
      ],
      [
        "analyse",
        29.72
      ],
      [
        "analyse",
        32.22
      ],
      [
        "analyse",
        36.25
      ],
      [
        "check",
        0.0
      ],
      [
        "write",
        8.08
      ]
    ],
    "tokens": {
      "openai/gpt-oss-120b": {
        "input_tokens": 15189,
        "total_tokens": 26114,
        "output_token_details": {
          "reasoning": 9012
        },
        "output_tokens": 10925,
        "input_token_details": {
          "cache_read": 256
        }
      }
    }
  },
  "checks": {
    "unsupported_skills_dropped": 3,
    "failed_batches": 0,
    "narrative": "passed"
  }
}
```