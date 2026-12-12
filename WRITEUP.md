# Talent Market Scout: write-up

## Architecture
`assess ⇄ ask → plan → approve → fetch → analyse → check ⟲ fetch → write`

The typed state carries the request, answers, search plan, searches made, attempt count, postings, batch results and the final brief (a Pydantic model). Batch results use an additive reducer so parallel branches can merge.

I put `check` after `analyse`, unlike the reference flow, because the question is whether there are enough relevant postings, and I only know that after analysing them. A retry costs more, but only new postings are analysed.

I split the work by what each side does well. The model judges ambiguity, relevance and skills. Python does the counting, so numbers trace back to postings.

## Human-in-the-loop
`ask` calls `interrupt()`, and `Command(resume=...)` continues the same thread from the `MemorySaver` checkpoint. It is its own node so resuming does not repeat the model call before it. After two unclear answers the agent states its assumption and carries on. An optional second pause lets the user edit the search plan.

## Failure modes
- Descriptions stop at 500 characters. In my Bangalore run each top skill appeared in only 2-3 of 38 postings.
- Pay can rest on very few salaries (5 in Bangalore). Hourly pay outside India is guessed from the size of the figure.
- Some extracted skills are too generic, and I have not measured relevance against labelled data.
- The plan lists several job titles, but the model often searches only the first.
- The number check cannot catch an unsupported claim made in words.
- Free-tier token limits make runs slow, and a batch can fail. The brief says when that happens.

## What's next
1. Label some postings by hand and measure relevance and skill accuracy.
2. Make sure every planned title is searched.
3. Add currency conversion and persistent checkpoints.