# Production Agent Experiments

Field notes and controlled experiments from building and running LLM agents in production across
three codebases: what we tried, what the numbers showed, what survived, and what broke along the
way. Where an experiment is reproducible, the code, inputs, and cached model responses are committed
so every figure can be recomputed offline.

## Studies

| # | Study | Core takeaway | Kind |
|---|---|---|---|
| 01 | [Verifying Agent-Written Code Without Reading Every Diff](studies/01-proof-on-the-real-seam/) | Agent-authored tests fail as a verification boundary when the same agent writes both sides. Across three production codebases over ten weeks, we replaced them with mock-free structural merge gates, live proof on real seams, and a PR Proof Contract—and documented the new failure modes (evidence bloat in git and cold-path SQL/schema drift) | Production field report (3 codebases) |
| 02 | [One Agent Per Person—and the Four Narrow Places Hard Code Still Belongs](studies/02-one-agent-loop/) | Consolidating sub-agents, background pipelines, and seven repeat guards into one agent loop per person cut background calls 85% and removed ~48k lines—while production replays proved why fixed-input money arithmetic, outward approvals, access/idempotency, and mechanical stops still belong in code | Production field report |
| 03 | [Nine Placements for a Decision Model, One That Survived](studies/03-where-a-decision-model-belongs/) | Offline accuracy didn't decide what survived in production—placement did. Every fixed router, middleware guard, output checker, and post-run reviewer was deleted within days; only a visible tool in the agent's hands returning ranked probabilities survived | Production field report + synthetic routing probe |
| 04 | [Stopping Tool-Search Loops: Schemas, Plain Misses, and the Recall Trade-Off](studies/04-tool-search-results/) | In custom MCP gateways and open-weight tool-search harnesses, omitting schemas or paginating similarity rankings triggers 30–133-search loops. Returning full schemas with an explicit *"no further page / no tool here does it"* cut missing-tool searches 2–5× (`66/72` vs `31/72` paged), shifting failure onto first-page recall | Synthetic experiment + production data |
| 05 | [Handling Reasoning-Budget Exhaustion in Agent Loops](studies/05-reasoning-off-per-decision/) | When a reasoning step hits `finish_reason: "length"`, retry with stepped output room and reasoning still on. Disabling reasoning for the rest of the turn triggered 19–29× repeated refused calls; disabling it for one retry caused hallucinated writes; jumping straight to 131k tokens burned budget on non-converging loops | Production field report |
| 06 | [When an Agent Trusts Its Own Past Refusal Over Its Tool List](studies/06-one-false-line/) | One false *"no tool exists"* line in conversation history overrides system prompts and live tool lists (a system note saying tools work actually made DeepSeek worse, `7/15 → 2/15`). Behind progressive disclosure the block is near-absolute and models write the first false line themselves; editing working history fixes every model | Synthetic probe (3,240 trials) + production data |
| 07 | [Fixing Self-Hosted Agent Search: Engine Mixes and SearXNG's Silent Date-Filter Drop](studies/07-search-engine-mix/) | Measuring engine survival from your own IP and down-weighting quote-droppers cut off-topic hits from `26.1%` to `1.7%`. Passing `time_range` to SearXNG general search silently skips non-supporting engines without populating `unresponsive_engines`, collapsing 3-engine queries to 1 or `20/20` empty results | Reproducible (live Docker) + production data |
| 08 | [Decision Models Beat Specialist Rerankers for Agent Search](studies/08-search-ranking-for-agents/) | A pointwise decision model beat a purpose-built cross-encoder (`bge-reranker-v2-m3`) by `+0.15` NDCG@10 across 11 languages (where `bge` failed to beat `EmbeddingGemma 2`), handled exclusions, and gave assistants a calibrated 3-band *"nothing matches"* signal—plus per-script retrieval gates and per-listing prompt-injection isolation | Reproducible (pinned public data) + production data |

Related, in its own repository: [Tool calls, stop tokens and missing issue text: Gemma 4 as a coding agent](https://github.com/shawnbaako/gemma4-agent-failure-analysis).

## Hardware notes

- [Tesla P40 at a 125 W limit](hardware/p40-thermals/): 10 weeks of clock, power, and temperature telemetry; at the power limit heat costs ~13% of SM clock by 80 °C, and forcing idle P8 holds the card at 31 °C instead of 60 °C.

## Conventions

- **Evidence types are labelled explicitly:** live-system and pinned public-data benchmarks are distinguished from agent-authored synthetic probes and production aggregates.
- **Offline recomputation:** every committed experiment includes a `report` command that recomputes tables directly from cached responses without making network calls.
- **Privacy:** reproducible experiments use public or synthetic data only; production figures are anonymized aggregates.

## Licence

Code is under the Apache License 2.0 (see `LICENSE`). Text, figures, and data are under CC BY 4.0.
