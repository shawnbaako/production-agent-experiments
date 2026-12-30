# Production Agent Experiments

Positions on how to build and operate LLM agents, backed by production logs across three live
codebases and offline-reproducible benchmarks.

Each study stakes out a concrete stance in a live agent-engineering debate, shows what broke in
production, shows what survived, and (where reproducible) commits the code, inputs, and cached model
responses so anyone can verify every number without making a single paid API call.

```mermaid
flowchart TD
    ROOT["Production Agent Stack (10 Studies, 3 Live Codebases)"]
    ROOT --> BUILD["Shipping & Verification"]
    ROOT --> ARCH["Architecture & Boundaries"]
    ROOT --> LOOP["Loop Reliability & Context"]
    ROOT --> SEARCH["Search, Extraction & Vision"]

    BUILD --> S01["01 Real-Seam Proof vs. Same-Agent Tests"]
    ARCH --> S02["02 One Agent Per Person + 4 Hard-Code Boundaries"]
    ARCH --> S03["03 Decision Models as Tools, Not Middleware"]
    LOOP --> S04["04 Tool-Search Schemas & Plain Misses"]
    LOOP --> S05["05 Reasoning-Budget Exhaustion Recovery"]
    LOOP --> S06["06 Context Poisoning & Working-History Edits"]
    SEARCH --> S07["07 Self-Hosted SearXNG Mix & Silent Date Drops"]
    SEARCH --> S08["08 Decision Models vs. Cross-Encoder Rerankers"]
    SEARCH --> S09["09 Checking Extracted Facts Against Whole Sources"]
    SEARCH --> S10["10 Photo Facts From Existing Embeddings & Safety Rules"]
```

---

## Core positions

Eight engineering convictions run across these ten studies:

1. **Done means proved on the real seam, not a green suite of same-agent tests.** When the same
   coding agent writes code and tests, one mental model audits itself. Replace agent-written unit
   tests with small, mock-free structural gates, executable proof on restored production / real
   services / browsers, an independent read-only prover, and a PR Proof Contract
   ([01](studies/01-proof-on-the-real-seam/)).
2. **Give each person one persistent owner agent, and keep hard code narrow and mechanical.** Chat
   and background are two triggers into one shared loop. Use specialist sub-agents strictly as
   ephemeral, subordinate workers (for parallel fan-out, dirty-context isolation, or independent
   proof), never as autonomous peers messaging the same human. Keep only fixed-input money code,
   outward approval gates, access/idempotency, and mechanical loop/byte/spend stops in hard code
   ([02](studies/02-one-agent-loop/)).
3. **Give decision models to the agent as visible tools, never as fixed middleware.** Every fixed
   router, tool guard, output checker, and post-run reviewer died within days. Only a visible tool
   returning ranked probabilities (never a silent probability cut-off) survived
   ([03](studies/03-where-a-decision-model-belongs/)).
4. **Treat tool-search output as an agent control signal, not a paginated REST API.** Return full
   schemas inline with every runnable hit, terminate every search with an explicit plain miss,
   treat published MCP output schemas as immutable contracts, and invest saved tokens in first-page
   recall ([04](studies/04-tool-search-results/)).
5. **Reasoning belongs to a single decision, never to a turn-level fallback switch.** When a step
   hits `finish_reason: "length"`, step up output room (`base -> 2x -> ceiling`) with reasoning
   still on and pair it with mechanical loop stops. Turning reasoning off mid-turn triggers 19–29×
   repeated refused calls; disabling it for one retry causes hallucinated writes
   ([05](studies/05-reasoning-off-per-decision/)).
6. **Edit working history instead of stacking system-prompt warnings.** One false *"no tool exists"*
   line in conversation history overrides system prompts and live tool lists (an extra reassurance
   note made DeepSeek worse). Edit stale refusals out of working history, replay tool calls and
   results beside prose, and provide a typed-state "Start fresh" boundary
   ([06](studies/06-one-false-line/)).
7. **Fix search infrastructure and retrieval before blaming prompts.** Audit self-hosted engine
   survival from your real IP, never forward `time_range` to SearXNG general search, skip specialist
   cross-encoder rerankers in favor of pointwise decision models with per-script embedding gates and
   per-listing prompt-injection isolation, and pass a calibrated three-band *"nothing matches"*
   signal to the assistant ([07](studies/07-search-engine-mix/),
   [08](studies/08-search-ranking-for-agents/)).
8. **Verify extracted facts against whole sources, and never infer safety facts from photos.** Check
   extracted numbers deterministically first, then judge facts against the whole source rather than
   the cited excerpt alone. For catalogue photos, train small linear heads on existing search
   embeddings, gate every answer on a 95% Wilson lower bound, and ask the responsible operator for
   safety and accessibility facts ([09](studies/09-checking-extracted-facts/),
   [10](studies/10-photo-facts/)).

---

## Studies

| # | Study | Position | Evidence |
|---|---|---|---|
| 01 | [Verifying Agent-Written Code Without Reading Every Diff](studies/01-proof-on-the-real-seam/) | Reject both same-agent unit tests and vibe coding; pair mock-free structural gates with executable proof on real seams and an independent prover | Production (3 codebases, 10 wks) + offline scripts |
| 02 | [One Agent Per Person, and the Four Narrow Places Hard Code Still Belongs](studies/02-one-agent-loop/) | One persistent owner per person (`−85%` background calls, `−48k` LOC); ephemeral workers only for fan-out, dirty-context isolation, or independent proof | Production field report |
| 03 | [Nine Placements for a Decision Model, One That Survived](studies/03-where-a-decision-model-belongs/) | Stop wrapping agents in decision-model middleware; expose a visible tool returning ranked probabilities | Production + reproducible routing probe |
| 04 | [Stopping Tool-Search Loops: Schemas, Plain Misses, and the Recall Trade-Off](studies/04-tool-search-results/) | Return full schemas and an explicit plain miss (`66/72` vs `31/72` paged); invest saved tokens in first-page recall | Reproducible (720 runs) + production |
| 05 | [Handling Reasoning-Budget Exhaustion in Agent Loops](studies/05-reasoning-off-per-decision/) | Step output room up with reasoning still on; never toggle reasoning off as a turn-level fallback | Production field report |
| 06 | [When an Agent Trusts Its Own Past Refusal Over Its Tool List](studies/06-one-false-line/) | Edit stale capability refusals out of working history; system-prompt warnings lose to history (`7/15 -> 2/15`) | Reproducible (3,240 trials) + production |
| 07 | [Fixing Self-Hosted Agent Search: Engine Mixes and SearXNG's Silent Date-Filter Drop](studies/07-search-engine-mix/) | Measure real-IP engine survival (`26.1% -> 1.7%` off-topic) and never pass `time_range` to SearXNG general search | Reproducible (560 Docker queries) + production |
| 08 | [Decision Models Beat Specialist Rerankers for Agent Search](studies/08-search-ranking-for-agents/) | Skip `bge-reranker-v2-m3`; pointwise decision models win by `+0.15` NDCG@10 across 11 languages and enable calibrated abstention | Reproducible (11 languages, pinned data) + production |
| 09 | [Checking Extracted Facts: A Number Check, Then a Judge That Reads the Whole Source](studies/09-checking-extracted-facts/) | Run a deterministic number/unit check first, then a cheap whole-source judge; excerpt-only judges miss cross-offering copies | Reproducible (130 Wikivoyage sources) + production |
| 10 | [Photo Facts From the Embedding You Already Have](studies/10-photo-facts/) | Train linear heads on existing image vectors, gate on a 95% Wilson lower bound, and never infer safety facts from photos | Reproducible (human-labeled Open Images / Places365) + production |

Related, in its own repository: [Tool calls, stop tokens and missing issue text: Gemma 4 as a coding agent](https://github.com/shawnbaako/gemma4-agent-failure-analysis).

---

## Where the production data comes from

Production numbers come from three live systems:

1. **Codebase 1 (internal assistant):** Chat and background agents operating on mail, CRM, and books
   for a small firm (studies 01–07).
2. **Codebase 2 (travel & commerce platform):** Merchants publish inventory, external AI assistants
   search and book, and Stripe takes payment (studies 01, 08, 09, and 10).
3. **Codebase 3 (multi-tenant SaaS):** Greenfield MCP gateway, Workers, Postgres, and web portal
   built from commit #2 with zero unit tests and zero GitHub CI (study 01).

---

## Reproducing numbers offline

Every benchmark study commits its inputs and cached responses. Recompute all headline tables offline
with zero network calls:

```sh
python3 studies/01-proof-on-the-real-seam/codebase-2/scripts/report.py
python3 studies/04-tool-search-results/agent.py report
python3 studies/06-one-false-line/probe.py report
python3 studies/07-search-engine-mix/mix.py report
python3 studies/08-search-ranking-for-agents/run.py report
uv run --directory studies/09-checking-extracted-facts python run.py report
uv run --directory studies/10-photo-facts --frozen python run.py report
```

---

## Hardware notes

- [Tesla P40 at a 125 W limit](hardware/p40-thermals/): 10 weeks of clock, power, and temperature
  telemetry. At the power limit, heat costs ~13% of SM clock by 80 °C, and forcing idle P8 holds the
  card at 31 °C instead of 60 °C.

---

## Terms

- **Decision model:** A small hosted model that answers one typed question (yes/no, choice, or
  score) with a calibrated probability for a fraction of a cent. I tested Jev 1.13 and 1.14
  (TypeSafe), Clef and Clef Flash (Cloudflare), and Laya (open local checkpoint) over the System One
  protocol, where `noul` is the yes/no question type.
- **Production models:** The chat and background models in Codebase 1: DeepSeek V4.1 Flash (default),
  V4.1 Flash 1017 (stronger), and V4 Flash 0731 (fast).
- **Progressive disclosure:** Listing a small primary tool set on every turn while hiding the rest
  of the catalogue behind `find_tools` and `run_tool`.
- **Restored copy:** A fresh copy of the production database on a private host, letting me replay
  branch code against real data, roles, and row-level security with production models.
- **Outcome eval:** An eval graded strictly on final world state (what changed, what reached the
  user), never on wording or tool-call order.
- **Held-out split & Wilson lower bound:** Thresholds are fitted on a dev split and reported on a
  held-out split; a lower bound is the 95% Wilson lower bound on a proportion.

## Conventions & licence

- **Evidence labels:** Live-system and pinned public-data benchmarks are explicitly distinguished
  from synthetic probes and anonymized production aggregates.
- **Privacy:** Reproducible studies use public or synthetic data only; production figures are
  anonymized aggregates.
- **Licence:** Code is under the Apache License 2.0 (see [`LICENSE`](LICENSE)). Text, figures, and
  data are under CC BY 4.0.
