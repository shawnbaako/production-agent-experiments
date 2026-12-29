# Production Agent Experiments

Opinionated practitioner field notes and controlled experiments from building and operating LLM
agents in production across three codebases. Each study stakes out a concrete architectural stance
in a live agent-engineering debate—backed by production logs, visual schematics, and (where
reproducible) committed code, inputs, and cached model responses so every benchmark figure can be
recomputed offline.

## Studies

| # | Study | Stance & core takeaway | Kind |
|---|---|---|---|
| 01 | [Verifying Agent-Written Code Without Reading Every Diff](studies/01-proof-on-the-real-seam/) | **Reject both same-agent unit tests and vibe coding.** Across three production codebases over ten weeks, we replaced agent-authored tests with mock-free structural merge gates, executable proof on real seams, an independent read-only prover, and a PR Proof Contract—and documented the new failure modes (evidence bloat in git and cold-path SQL/schema drift) | Production field report (3 codebases) |
| 02 | [One Agent Per Person—and the Four Narrow Places Hard Code Still Belongs](studies/02-one-agent-loop/) | **One persistent owner per person; ephemeral subordinate workers only for fan-out, dirty-context isolation, or independent proof.** Deleting autonomous peer agents and seven repeat guards cut background calls 85% and removed ~48k lines—matching late-2026 personal-agent convergence (Muse, Dots, Duet, Instinct, Gemini Agent, Grok Bot)—while leaving four narrow mechanical boundaries in hard code | Production field report |
| 03 | [Nine Placements for a Decision Model, One That Survived](studies/03-where-a-decision-model-belongs/) | **Stop wrapping agents in decision-model middleware.** Offline accuracy did not decide what survived—placement did. Every fixed router, tool guard, output checker, and post-run reviewer was deleted within days; only a visible tool in the agent's hands returning ranked probabilities survived | Production field report + synthetic routing probe |
| 04 | [Stopping Tool-Search Loops: Schemas, Plain Misses, and the Recall Trade-Off](studies/04-tool-search-results/) | **Treat tool-search output as a control signal, not a paginated REST API.** Returning full schemas with an explicit *"no further page / no tool here does it"* cut missing-tool searches 2–5× (`66/72` vs `31/72` paged) across custom MCP gateways and open-weight harnesses, shifting failure onto first-page recall | Synthetic experiment + production data |
| 05 | [Handling Reasoning-Budget Exhaustion in Agent Loops](studies/05-reasoning-off-per-decision/) | **Never use reasoning-off as a turn-level fallback.** When a step hits `finish_reason: "length"`, step up output room (`base -> 2x -> ceiling`) with reasoning still on: disabling reasoning mid-turn triggered 19–29× repeated refused calls, single-retry disable caused hallucinated writes, and jumping straight to 131k burned budget | Production field report |
| 06 | [When an Agent Trusts Its Own Past Refusal Over Its Tool List](studies/06-one-false-line/) | **Edit working history instead of stacking system-prompt warnings.** One false *"no tool exists"* line overrides system prompts and live tool lists (an extra reassurance note dropped DeepSeek `7/15 → 2/15`). Progressive disclosure manufactures the first false line itself (`14/15` on Haiku); editing history restores `14–15/15` everywhere | Synthetic probe (3,240 trials) + production data |
| 07 | [Fixing Self-Hosted Agent Search: Engine Mixes and SearXNG's Silent Date-Filter Drop](studies/07-search-engine-mix/) | **Fix metasearch infrastructure before tuning search prompts.** Auditing real-IP engine survival and down-weighting quote-droppers cut off-topic hits `26.1% → 1.7%`; forwarding `time_range` to SearXNG general search silently skips unsupported engines without populating `unresponsive_engines` (`20/20` empty on Bing+DDG) | Reproducible (live Docker) + production data |
| 08 | [Decision Models Beat Specialist Rerankers for Agent Search](studies/08-search-ranking-for-agents/) | **Skip the purpose-built cross-encoder for agent search.** A pointwise decision model beat `bge-reranker-v2-m3` by `+0.15` NDCG@10 across 11 languages (where `bge` failed to beat `EmbeddingGemma 2`), handled exclusions, and provided a calibrated 3-band *"nothing matches"* signal—hardened with per-script embedding gates and per-listing prompt-injection isolation | Reproducible (pinned public data) + production data |

Related, in its own repository: [Tool calls, stop tokens and missing issue text: Gemma 4 as a coding agent](https://github.com/shawnbaako/gemma4-agent-failure-analysis).

## Hardware notes

- [Tesla P40 at a 125 W limit](hardware/p40-thermals/): 10 weeks of clock, power, and temperature telemetry; at the power limit heat costs ~13% of SM clock by 80 °C, and forcing idle P8 holds the card at 31 °C instead of 60 °C.

## Conventions

- **Evidence types are labelled explicitly:** live-system and pinned public-data benchmarks are distinguished from agent-authored synthetic probes and production aggregates.
- **Offline recomputation:** every committed experiment includes a `report` command that recomputes tables directly from cached responses without making network calls.
- **Privacy:** reproducible experiments use public or synthetic data only; production figures are anonymized aggregates.

## Licence

Code is under the Apache License 2.0 (see `LICENSE`). Text, figures, and data are under CC BY 4.0.
