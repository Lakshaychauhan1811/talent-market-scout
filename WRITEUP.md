# Talent Market Scout: write-up

## Architecture

`assess ⇄ ask → plan → approve → fetch → analyse (parallel) → check ⟲ fetch → write`

- **assess** decides whether the request is clear and extracts role, location, country, seniority, work mode, currency, and company.
- **ask** pauses for the user.
- **plan** drafts titles, location, date range, and target.
- **approve** is an optional second pause so the user can edit that plan.
- **fetch** lets the model call the Adzuna tool.
- **analyse** scores relevance and skills in batches of 20, in parallel, via `Send`.
- **check** broadens and fetches again, at most twice, while fewer than 30 postings are relevant.
- **write** computes statistics in Python and asks the model only for the narrative.

Analyse sits before the "enough postings?" decision on purpose. The spec says to broaden when there are too few *relevant* postings, and relevance is a judgement about each ad. The reference diagram fetches first and counts later; this order uses the same decisions, with the count based on ads the model has actually kept.

The typed state holds the request, answers, search spec, pending questions, attempt count, searches made, deduplicated postings, batch results, and the final brief. Batch results use an additive reducer so parallel branches can merge. The brief itself is a Pydantic model: summary, insights, recommendations, one hiring outlook, and run notes.

The model handles judgement (ambiguity, search terms, relevance, skills, wording). Code handles counting (salary quartiles, confidence, evidence checks), so a number in the brief can be traced to the postings.

## Human-in-the-loop

`ask` calls `interrupt()`, and `Command(resume=...)` continues the same thread from the `MemorySaver` checkpoint. It is a separate node so that resuming does not repeat the assessment call before the pause. The answer is assessed again, with at most two rounds of questions. A request that is already clear skips the pause. After two vague answers the agent proceeds on a stated assumption.

An optional second pause (`approve`) lets the user edit the search plan before any API call. Currency, work mode, and hiring company persist in a LangGraph `SqliteStore`, keyed by the user name, and a Streamlit app handles both pauses. Remembered company is recorded on the brief. It is not added to the job query, because that would stop the brief from describing the open market.

## Failure modes

- Adzuna descriptions are truncated at 500 characters by the API, so skills are undercounted and skill confidence is capped at Medium. With those snippets, a top skill may rest on only 2-3 postings, as in the Bangalore sample, so the skill list is directional.
- Pay uses only employer-stated salaries. Predicted salaries are dropped. Hourly pay outside India is inferred when a figure is under 500. A small stated sample stays Low confidence instead of inventing a range.
- Relevance is the model's judgement and has not been measured against labelled data.
- The narrative check catches unsupported numbers, not unsupported claims in words. The outlook is still a judgement: these ads say nothing about how many candidates exist, and the prompt says so.
- Country names are mapped to Adzuna's two-letter codes. A failed search, timeout, or rate limit is retried, then recorded, and the brief is written from whatever was retrieved.
- More than 200 postings are split into batches of 20. A failed batch is noted and those ads are left out of the counts rather than crashing the run.
- Remote or on-site only shapes search terms, and currency is not converted.
- Checkpoints are lost when the process exits. Successful Adzuna calls are cached for one hour so a retry or a second sample run does not spend the free-tier quota again. Rate limits still apply to a first search.

## What's next

1. Test relevance and skill extraction against hand-labelled real postings.
2. Filter postings by remote or on-site, and convert currency.
3. Persist checkpoints and add authentication.
