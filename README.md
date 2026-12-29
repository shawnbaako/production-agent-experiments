# Production agent experiments

Experiments from building and running an LLM agent in production: what was tried, what the numbers
were, what was kept and what was removed. Each study answers a question that came up in real work,
with the code and per-item results needed to check it.

## Studies

| # | Study | What it argues | Kind |
|---|---|---|---|
| 01 | [Decision models as a set-reading tool](studies/01-decision-model-set-filter/) | Give the agent a set-filter tool: one yes-no question per item, answered by a decision model. Jev, Clef, Laya, embeddings, BM25 and keyword search on the same 2,900 items | Synthetic corpus, with production data |
| 02 | [Verifying agent-written code without reading every diff](studies/02-proof-on-the-real-seam/) | Why agent-authored tests fail as a verification boundary, what replaced them across three production codebases over ten weeks (mock-free structural merge gates + executable proof on the real seam + a PR Proof Contract), and the new failure modes we hit along the way (evidence bloat in git and cold-path SQL/schema drift) | Design position, with production data |
| 03 | [Where a decision model belongs in an agent](studies/03-where-a-decision-model-belongs/) | A decision model belongs in the agent's hands as a tool; nine placements in a production agent, and why only that one survived | Design position, with production data |
| 04 | [What the checker sees](studies/04-what-the-checker-sees/) | A sentence checker given only the cited sources flags almost every true sentence taken from other records. Given everything the agent read, the false flags disappear and the errors are still caught | Synthetic experiment |
| 05 | [One agent loop](studies/05-one-agent-loop/) | Why we replaced sub-agents and specialised background agents with one loop, one context and one set of permissions, and what it did to duplicate work, cost and coherence | Design position, with production data |
| 06 | [Stopping tool-search loops: schemas, plain misses, and the recall trade-off](studies/06-tool-search-results/) | In custom MCP gateways and open-weight tool-search harnesses, omitting schemas or paginating similarity rankings ("less close matches follow") triggers 30–133-search loops. Returning full schemas with an explicit "no further page / no tool here does it" cut missing-tool searches 2–5× (66/72 honest `CANNOT`s vs 31/72 paged), at the cost of higher dependence on first-page recall | Synthetic experiment, with production data |
| 07 | [Handling reasoning-budget exhaustion in agent loops](studies/07-reasoning-off-per-decision/) | When one decision burns its output room thinking (`finish_reason: "length"`), retry with stepped room and reasoning still on. Turning reasoning off for the rest of the turn caused 19–29× repeated refused calls in production; turning it off for one retry caused hallucinated writes; jumping straight to 131k tokens burned budget on non-converging loops | Design position, with production data |
| 08 | [One false line](studies/08-one-false-line/) | An agent's own earlier "that tool is unavailable" outweighs its tool list and system prompt. Under progressive disclosure it is near absolute, and the agent writes the first false line itself; removing, rewriting or following the line with a real tool result fixes it | Synthetic probe, with production data |
| 09 | [Search engine mix](studies/09-search-engine-mix/) | Choose an agent's metasearch engines by measuring them from your own address, keep three that answer, and don't pass a date filter to general search: SearXNG silently drops engines that can't filter, turning a three-engine search into one engine or none | Reproducible (live system), with production data |
| 10 | [Decision models beat specialist rerankers for agent search](studies/10-search-ranking-for-agents/) | A pointwise decision model beat a purpose-built cross-encoder (`bge-reranker-v2-m3`) by ~0.15 NDCG@10 across 11 languages (where the cross-encoder didn't beat the multilingual embedding), handled exclusions, and gave assistants a calibrated 3-band "nothing matches" signal (`< 0.3` / `0.3–0.5` / `>= 0.5`)—plus per-script retrieval gates and per-listing prompt-injection isolation. Production pools + pinned Wikivoyage replica | Reproducible (public data), with production data |
| 11 | [Workflows versus one agent](studies/11-workflows-vs-agent/) | Fixed workflows match an agent with the same tools only on the cases they were written for; off script they hand back or do harm, each guard fixes one named case, and machinery bolted onto the agent costs it the work. Keep hard code for money, access, the send boundary and mechanical loop stops | Design position, with production data and synthetic experiment |

Related, in its own repository: [Tool calls, stop tokens and missing issue text: Gemma 4 as a coding agent](https://github.com/shawnbaako/gemma4-agent-failure-analysis).

## Hardware notes

- [Tesla P40 at a 125 W limit](hardware/p40-thermals/): clock, power and temperature over ten weeks; at the power limit heat costs about 13% of clock by 80 °C, and an idle downclock keeps the card at 31 °C instead of 60 °C.

## What a study here contains

- **Our position first.** What we think builders should do, and the result that backs it.
- **Real numbers.** From a production agent, or from a reproducible experiment with the code, the data
  and every model answer committed, so the numbers can be recomputed without paying for a call.
- **The simple alternative.** Keyword search, BM25, a rule, a default: whatever a builder would try first.
- **Pitfalls.** The mistakes we made, so others can skip them.
- **Related work.** Who said it before, who disagrees, with links that were opened and read.

Reproducible experiments use synthetic or public data only. Production figures are aggregates.

## Licence

Code is under the Apache License 2.0 (see `LICENSE`). Text, figures and data are under CC BY 4.0.
