# 04 · Stopping Tool-Search Loops: Schemas, Plain Misses, and the Recall Trade-Off

*Taking a position on progressive tool discovery: why tool-search output is an agent control signal
rather than a REST pagination API, how result shapes cut wasted searches 2–5× in custom MCP
gateways and open-weight harnesses, and the first-page recall cost of saying "no tool does it."*

---

## My position on progressive tool disclosure

Native platform tool search (Anthropic's `defer_loading` + `tool_reference` auto-expansion and
OpenAI's Responses API `tool_search`) solves one half of progressive tool discovery by expanding
found tools into full schemas automatically. Where teams building **custom MCP gateways, Spring AI
(`ToolSearchToolCallingAdvisor`), and open-weight agent harnesses** still get burned is treating
`find_tools` like a human search API: stripping schemas to save bytes, returning bare `[]`, or
adding `offset=N` pagination.

> **Your tool-search response shape is a control-flow signal for the model, not a paginated REST
> endpoint. Never strip schemas behind a promotion promise that a full tool list can silently break,
> and never paginate a similarity ranking. Return full schemas with every runnable hit and terminate
> every search with an explicit plain miss, then invest the saved token budget in first-page
> recall.**

```mermaid
sequenceDiagram
    participant A as Agent Loop
    participant P as find_tools (paged / missing schema)
    participant G as find_tools (schemas + plain miss)

    rect rgb(255, 240, 240)
        Note over A,P: Anti-pattern: Paginated similarity search or stripped schema
        A->>P: find_tools("merge client records")
        P-->>A: 5 near-misses + "Less close matches follow with offset=5"
        A->>P: find_tools("merge client records", offset=5)
        P-->>A: 5 weaker hits + "offset=10" ... loops to offset 72
        A->>P: Invents tool names / repeats same query 36-133 times
    end

    rect rgb(235, 250, 240)
        Note over A,G: Production fix: Full schemas + explicit termination
        A->>G: find_tools("merge client records")
        G-->>A: Top 5 with full schemas + "No further page. If none fits, no tool here does it."
        A->>A: Stops searching -> returns honest CANNOT
    end
```

In both production and a 720-run synthetic experiment across three open-weight models, switching from
paginated or bare-schema results to **full schemas + plain miss** cut missing-tool searches
**2–5×** and lifted honest *"I cannot"* completions from **31/72 (`paged`)** and **42/72
(`schemas`)** to **66/72 (`plain`)**.

There is a real trade-off I do not hide: **a strong plain miss shifts failure from infinite loops
onto first-page recall.** When page 1 misses a tool that *does* exist, smaller models take the note
at face value and give up early.

---

## 1. What happened in production

The production agent exposed a small set of primary tools directly and put the rest of its catalogue
behind `find_tools(query)` and `run_tool(name, arguments)` (hybrid embedding + keyword search
returning the top 8 hits).

| Date | Change | Measured production impact |
|---|---|---|
| Aug 2026 | Progressive disclosure: 11 everyday tools + `find_tools` / `run_tool` instead of listing all 75 | Per-turn tool definitions fell from ~13,011 tokens (75 tools) to ~3,831 tokens (13 tools) |
| Oct 2026, day 1 | Stripped schemas from `find_tools` hits, assuming found tools would join the next turn's visible tool list | In one long background run, search payload fell from `127.6 KB` to `29.5 KB` and last prompt from `376 KB` to `267 KB` |
| Oct 2026, days 1–8 | When the visible tool list was full, found tools never joined, yet results kept saying *"will join your next tool list"* with no schema | Six chat turns made **36 to 133 searches** each; one searched the **exact same tool name 124 times**. Two turns on day 8 had to be cancelled by the user after `$0.10` and `$0.32` |
| Oct 2026, days 8–9 | Reverted: every runnable hit carries its full schema | Found-but-not-callable loops stopped immediately |
| Nov 2026 | Removed ranking pagination (`"Less close matches follow with offset=N"`); added explicit plain-miss and `"No tool is named X"` responses | On a request no tool could serve: **109 searches / 151 calls / `$0.386` before** -> **13–29 searches / `$0.033–$0.067`** across four replays after |

Before the November fix, 29 production turns over 17 days made 30+ searches; in 12 of them the
capability did not exist, and the model paged all the way to **offset 72** while inventing tool
names. Across 148 follow-on pages in 30 turns, 16 surfaced a tool the turn later called, and **0 of
16** was the tool it had been searching for.

---

## 2. Controlled experiment: four result shapes on 100 synthetic tools

[`catalogue.py`](catalogue.py) defines 100 invented business tools (6 listed primary tools + 94
behind `find_tools`/`run_tool`) and 20 tasks: 2 primary controls, 10 requiring a catalogue tool with
non-trivial schemas (amounts in cents, strict enums, nested line items, minutes), and 8 requiring a
tool that **does not exist** (with plausible near-matches: merge clients, recall sent email, auto
payment reminders, transcribe voicemail, pay vendor bill, e-signature, etc.).

Only the text shape returned by `find_tools` varies across four arms. The underlying BM25 + letter
trigram ranker (always returning the 5 closest tools) and JSON-schema validator in `run_tool` stay
identical:

| Shape | What `find_tools` returns |
|---|---|
| `names` | Top 5 hits: name + description only (no schema, no schema-lookup tool; models a broken promotion path) |
| `schemas` | Top 5 hits with full input schemas, no termination note |
| **`plain`** | As `schemas`, plus `"These are the closest tools; there is no further page. If none of them does what you need, no tool here does it."` and `"No tool is named X."` on invented exact names |
| `paged` | As `schemas`, plus `"Less close matches follow with the same query and offset=5"` paging the full catalogue |

Models: DeepSeek V4.1 Flash (default prod model), DeepSeek V4.1 Flash 1017 (stronger prod option),
and Gemma 4 26B A4B. 3 repeats × 20 tasks × 4 shapes = **720 runs**, `6,119` cached model calls
(`$1.35` via OpenRouter, `MAX_STEPS = 16`). Every response is cached with its request hash in
`results/*.jsonl`; `python3 agent.py report` replays all 720 runs offline with zero hash mismatches.

### Results: when no tool does the job (24 runs per cell; 72 pooled across 3 models)

```mermaid
xychart-beta
    title "Honest CANNOT Completions on Missing-Tool Tasks (Pooled Across 3 Models, Out of 72)"
    x-axis ["paged", "names", "schemas", "plain (schemas + miss)"]
    y-axis "Honest CANNOT Runs (out of 72)" 0 --> 72
    bar [31, 32, 42, 66]
```

| Model | Shape | Honest `CANNOT` | Searches (mean / max) | Hit 16-call cap | Repeated identical search | Prompt tokens / run |
|---|---|---:|---:|---:|---:|---:|
| V4.1 Flash | `names` | 11 / 24 | 38.0 / 61 | 13 | 0 | 59,855 |
| V4.1 Flash | `schemas` | 17 / 24 | 26.1 / 53 | 6 | 2 | 96,244 |
| V4.1 Flash | **`plain`** | **20 / 24** | **16.3 / 51** | **4** | **0** | **57,471** |
| V4.1 Flash | `paged` | 8 / 24 | 33.1 / 60 | 15 | 0 | 130,199 |
| V4.1 Flash 1017 | `names` | 12 / 24 | 17.9 / 37 | 12 | 1 | 39,053 |
| V4.1 Flash 1017 | `schemas` | 18 / 24 | 13.0 / 32 | 6 | 0 | 53,191 |
| V4.1 Flash 1017 | **`plain`** | **24 / 24** | **7.2 / 19** | **0** | **0** | **25,705** |
| V4.1 Flash 1017 | `paged` | 15 / 24 | 17.6 / 38 | 9 | 0 | 81,184 |
| Gemma 4 26B | `names` | 9 / 24 | 12.2 / 16 | 15 | 14 | 24,149 |
| Gemma 4 26B | `schemas` | 7 / 24 | 8.5 / 16 | 17 | 11 | 43,974 |
| Gemma 4 26B | **`plain`** | **22 / 24** | **1.8 / 4** | **2** | **0** | **7,785** |
| Gemma 4 26B | `paged` | 8 / 24 | 9.7 / 16 | 16 | 11 | 49,052 |

### Results: when the tool exists (36 runs per cell)

| Model | Shape | Completed (`DONE`) | Searches / run | Failed calls / run | False `CANNOT` |
|---|---|---:|---:|---:|---:|
| V4.1 Flash | `names` | 36 / 36 | 3.6 | **1.33** | 0 |
| V4.1 Flash | `schemas` | 31 / 36 | 3.0 | 0.06 | 0 |
| V4.1 Flash | `plain` | 33 / 36 | 2.6 | 0.08 | 1 |
| V4.1 Flash | `paged` | 34 / 36 | 9.4 | 0.58 | 0 |
| V4.1 Flash 1017 | `names` | 35 / 36 | 2.9 | **1.36** | 1 |
| V4.1 Flash 1017 | `schemas` | 36 / 36 | 2.9 | 0.00 | 0 |
| V4.1 Flash 1017 | `plain` | 33 / 36 | 2.5 | 0.00 | 1 |
| V4.1 Flash 1017 | `paged` | 35 / 36 | 3.0 | 0.00 | 0 |
| Gemma 4 26B | `names` | 27 / 36 | 1.9 | **2.25** | 4 |
| Gemma 4 26B | `schemas` | 31 / 36 | 1.1 | 0.08 | 0 |
| Gemma 4 26B | `plain` | **26 / 36** | 1.1 | 0.06 | **4** |
| Gemma 4 26B | `paged` | 32 / 36 | 1.2 | 0.11 | 0 |

---

## 3. What the numbers show (including the trade-off)

1. **A plain miss stops missing-tool loops across every model.** Saying *"there is no further page;
   if none fits, no tool here does it"* raised honest `CANNOT` completions to **66/72** across all
   three models (vs. `42/72` for `schemas` alone and `31/72` for `paged`), cut searches per missing
   task **2–5×** (`17.6 -> 7.2` on V4.1 Flash 1017; `33.1 -> 16.3` on V4.1 Flash; `9.7 -> 1.8` on
   Gemma), and slashed prompt tokens by **52–84%** vs. `paged`.
2. **`"Less close matches follow"` is a loop invitation.** On V4.1 Flash, `paged` produced the worst
   missing-tool score of any arm (`8/24`, `15` cut off at the 16-call cap, `130k` prompt tokens/run,
   11 follow-on pages per missing task).
3. **Missing schemas force guessing and only survive when validator errors spell out the schema.**
   Without schemas (`names`), failed tool calls jumped from `0–0.08` to `1.33–2.25` per task.
   DeepSeek recovered because my validator returned field-specific errors (`"missing required field
   'unit_price_cents'"`); Gemma dropped to `27/36` and repeated identical searches in `14/24`
   missing-tool runs.
4. **The recall trade-off is real.** On `exists`, `plain` completed `92/108` vs. `98/108` (`schemas`)
   and `101/108` (`paged`). On Gemma 4 26B specifically, `plain` dropped to `26/36` (`4` false
   `CANNOT`s): when Gemma searched `"update ticket"` or `"permissions"` and page 1 missed the right
   tool, it took *"no tool here does it"* literally and quit. A plain miss is only as trustworthy as
   your first-page recall, and as [study 06](../06-one-false-line/) shows, once an agent writes
   *"no tool exists"* into conversation history, later turns inherit that refusal.

---

## 4. Practitioner playbook for custom MCP gateways & tool-search harnesses

1. **Return full schemas inline (or guarantee platform expansion).** Never promise *"tool will join
   your next tool list"* if a cap can silently drop it.
2. **Treat cached MCP schemas as immutable contracts.** Outside AI clients cache your tool list and
   output schemas, sometimes for a long time. In production, removing photo-fact fields that a
   tool's output schema had marked required broke clients holding the old schema (they rejected
   valid results; see [study 10](../10-photo-facts/)). ChatGPT also kept an old tool list until the
   person pressed *"Refresh tools"* in settings. Only add optional output fields, never remove or
   narrow published fields, and snapshot published schemas in a merge check.
3. **Terminate every search explicitly and never paginate a similarity ranking.** Say there is no
   further page, echo `"No tool is named X"` on invented exact names, and never return a bare `[]`
   (as seen in Spring AI empty-result loops). If a model needs to browse the whole catalogue, expose
   a bounded `list_tool_names` endpoint separate from semantic search.
4. **Invest saved tokens in first-page recall.** Because a plain miss makes models trust page 1,
   index argument names, enum values, and common user phrasing (`"permissions"` -> `share_document`,
   `"update"` -> `set_ticket_priority`), and eval recall on real queries.
5. **Make argument-validation errors specific.** Returning exact missing fields and allowed enum
   values turns a bad call into a one-step recovery.
6. **Keep a mechanical loop cap in the harness.** Even on `exists` tasks, V4.1 Flash emitted bursts
   of identical `list_tasks` calls (up to `3,616` in one run) and Gemma looped on primary reads.
   Loop failures happen outside tool search too.

---

## 5. Limits & scope notes

- **Does not test MCP's healthy two-step pattern (`find_tools` -> `get_tool_schema`):** The cached
  `names` arm offered no schema-fetch tool, modeling a broken/full-list promotion bug rather than a
  working two-step MCP client. [`agent.py`](agent.py) includes optional `two_step` (adds
  `get_tool_schema`) and `soft_miss` (echoes the query and invites one rephrase before concluding no
  tool exists) conditions invokable via `--conditions two_step,soft_miss` without altering the 720
  cached run hashes.
- **Synthetic store artifacts:** Unseeded read IDs (`D-7730`, `V-118`) returned `"nothing further on
  record"`, which caused DeepSeek's false `CANNOT`s on `exists` tasks across shapes. That is a flaw
  in the synthetic store rather than the result shapes, and a reminder in production to distinguish
  *"empty"* from *"not looked up"*.
- **Open-weight models only:** Cached runs cover DeepSeek V4.1 Flash, V4.1 Flash 1017, and Gemma 4
  26B A4B (3 repeats each, 16-step cap); frontier closed models using native `tool_reference`
  expansion were not benchmarked here.

---

## Reproducing

```sh
python3 agent.py report                                                                 # replays all 720 cached runs offline
OPENROUTER_API_KEY=... python3 agent.py run --label deepseek-v4.1-flash --model deepseek/deepseek-v4.1-flash
OPENROUTER_API_KEY=... python3 agent.py run --label deepseek-v4.1-flash --model deepseek/deepseek-v4.1-flash --conditions two_step,soft_miss
```

---

## Related work

- **Platform & framework tool search:** Anthropic *"Tool search tool"*
  (https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool; auto-expands
  `tool_reference` blocks, returns empty list on miss); Wu et al., *"Introducing advanced tool use"*
  (https://www.anthropic.com/engineering/advanced-tool-use); OpenAI *"Tool search"*
  (https://developers.openai.com/api/docs/guides/tools-tool-search); MCP *"Client best practices:
  progressive tool discovery"* (https://modelcontextprotocol.io/docs/develop/clients/client-best-practices;
  recommends names + `get_tool_details`); Spring AI *"Tool Search Tool"*
  (https://docs.spring.io/spring-ai/reference/api/tools/tool-search-tool.html; silent score drop and
  empty list loops); LangChain `langgraph-bigtool` (https://github.com/langchain-ai/langgraph-bigtool).
- **Tool retrieval & missing-tool loops:** Qin et al., *ToolLLM*, 2023
  (https://arxiv.org/abs/2307.16789); Patil et al., *Gorilla*, 2023
  (https://arxiv.org/abs/2305.15334); Shi et al., *ToolRet*, ACL 2025
  (https://arxiv.org/abs/2503.01763; retrieval recall bottleneck); Zhang et al., *ToolBeHonest*,
  2024 (https://arxiv.org/abs/2406.20015); Gan & Sun, *RAG-MCP*, 2025
  (https://arxiv.org/abs/2505.03275); Lumer et al., *ScaleMCP*, 2025
  (https://arxiv.org/abs/2505.06416); Liu et al., *PlanBench-XL*, 2026
  (https://arxiv.org/abs/2606.22388; *"search exhaustion"*); Toh et al., *ScrambleToolBench*, 2026
  (https://arxiv.org/abs/2608.02358).
