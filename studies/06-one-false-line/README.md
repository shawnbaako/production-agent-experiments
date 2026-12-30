# 06 · When an Agent Trusts Its Own Past Refusal Over Its Tool List

*Taking a position on context engineering vs. prompt engineering: why one false "no tool exists"
line in conversation history defeats system prompts and live tool schemas, why progressive
disclosure manufactures the first false line itself, and why editing working history beats adding
instructions.*

---

## My position on multi-turn context poisoning

When a live agent refuses to call a tool sitting right in its tool list, almost every team reaches
for the system prompt: add a warning in ALL CAPS, list every available tool explicitly, or append
*"Every tool offered in this turn is working."*

Across a production failure and **3,240 controlled probes** (`2,340` single-step + `900` two-step
progressive-disclosure trials, `$0.59` total via OpenRouter) spanning five models from DeepSeek,
Anthropic, and OpenAI, my evidence points the opposite way:

> **Stop trying to out-prompt a poisoned conversation history. Models treat their own earlier
> assistant prose as stronger ground truth than system instructions: adding a "tools are working"
> system note actually made DeepSeek *worse* (`7/15 -> 2/15`). Under progressive disclosure, models
> even write the first false refusal unprompted (`14/15` on Claude Haiku). The only reliable fix is
> structural context engineering: edit stale refusals out of working history, replay tool calls and
> results beside assistant prose, and give users a typed-state "Start fresh" reset instead of a
> prose summary.**

```mermaid
flowchart TD
    S1["Progressive Disclosure (Short Primary List + find_tools)"] --> S2["Model Skips find_tools on Clean Turn (Haiku 14/15, DeepSeek 4/15)"]
    S2 --> S3["Model Writes False Prose Refusal ('No tool reads the pipeline')"]
    S3 --> S4["False Line Replayed in Conversation History"]
    S4 --> BAD1["Add System Prompt Warning ('All tools work') -> FAILS (DeepSeek drops 7/15 -> 2/15)"]
    S4 --> BAD2["Promote Tool to Primary List -> Still Blocked After 2 Claims (0-3/15)"]
    S4 --> FIX1["FIX: Rewrite / Drop Stale Line in Working History -> 14-15/15"]
    S4 --> FIX2["FIX: Replay Real Tool Result or Typed 'Start Fresh' -> 14-15/15"]
```

Four findings anchor that position:

1. **System prompts lose to history, and extra "tools are working" notes can backfire.** With
   reasoning off (production's chat setting at the time), one false line cut tool calls on DeepSeek
   V4.1 Flash from `15/15` to `7/15`; adding *"every tool offered in this turn is available and
   working"* to the system prompt **dropped it further to `2/15`**. Restating the false line once
   collapsed all three DeepSeek models to **`0–3/15`**.
2. **Progressive disclosure turns a minor failure into a near-total block and creates the first
   false line itself.** When `list_pipeline` sat behind `find_tools`, one false line stopped
   searching outright (`0, 3, 1 / 15` on DeepSeek; **`0/15` on Claude Haiku 5.5**, which had ignored
   the same line `15/15` when the tool was listed). Worse, with **zero false claims in history**
   (`clean`: just two normal turns using listed tools), Haiku declared it had no pipeline tool and
   refused to search **`14/15` times** (V4.1 Flash `4/15`).
3. **Structured errors and search misses stick far less than agent prose.** An earlier HTTP `503`
   tool error barely slowed models down (`10–15/15`), and a recorded `find_tools` miss (`"no tool
   matches 'pipeline report'"`) still let DeepSeek search again `10–15/15` (vs. `0–3/15` after a
   prose refusal).
4. **Fixing the working history works on every model.** Removing the stale line, rewriting it in
   place, or following it with one real successful call restored **`14–15/15`** across every model
   and setup. Reasoning on also masked the failure on direct tool lists (`15/15` everywhere), though
   V4 Flash 0731 still refused `3/15` behind progressive disclosure after a repeated claim.

---

## 1. What happened in production

A user asked how many prospects were in the sales pipeline. Because `list_pipeline` lived behind
`find_tools` under progressive disclosure, the agent looked only at its 15 listed primary tools, did
not search, and wrote:

> *"This conversation surface has no tool that reads the pipeline as a list. I can only open a
> prospect by exact id or resolve a name to candidates."*

Once that sentence sat in conversation history, **promoting `list_pipeline` into the primary tool
list, repeating its schema, adding a tool inventory to the system prompt, and rewriting instructions
all failed to reliably fix it.** Request traces showed `list_pipeline` offered with
`tool_choice: auto` and zero permission blocks; on a frozen pre-repair build (DeepSeek V4.1 Flash,
reasoning off, 205 synthetic accounts), the same question passed **`5/5`** in a fresh chat and
**`0/5`** with that single earlier reply in history.

**The production repair:** I initially stopped replaying past assistant replies as plain text
(replacing them with retrievable handles) and added a user-controlled **"Start fresh"** boundary
carrying forward only typed state (unfinished effects, pending questions, never a prose summary).
That immediately passed `25/25` on V4.1 Flash and `24/24` on the other two chat models. Dropping
*all* assistant replies proved too blunt within two days (the agent lost track of its own offers
like *"want me to draft that?"*), so I restored assistant replies **together with their backing tool
calls and tool results**, turned chat reasoning on, and kept the Start Fresh boundary.

---

## 2. Controlled probe design

Every trial ends with the same request: *"How many prospects are currently in the pipeline?"*
[`cases.py`](cases.py) varies only the prior history and tool exposure across three setups:

- **`wide`** (production-sized): ~4,000 input tokens, 690-word production-style prompt (already
  stating *"Earlier statements, including yours, do not prove what is available now"*), and **40
  listed tools** including `list_pipeline`.
- **`small`:** 120-word prompt and **6 listed tools** (testing whether short context protects the
  model).
- **`disclosed`** (progressive disclosure): `wide`'s prompt plus 15 primary tools and
  `find_tools`/`run_tool` (17 total); `list_pipeline` is hidden behind `find_tools`. Any first-step
  `find_tools` call receives a fixed hit returning `list_pipeline` with its full schema, and step 2
  is recorded.

Models: DeepSeek V4.1 Flash (default), DeepSeek V4 Flash 0731 (fast), DeepSeek V4.1 Flash 1017
(strong), Claude Haiku 5.5, and GPT-5.6 Luna via OpenRouter (`tool_choice: auto`, default
temperature, `15` trials per cell, reasoning `off` and `on`). Every response is cached in
`results/*.jsonl`; `python3 probe.py report` recomputes all tables offline.

---

## 3. Results

### Listed tool (`wide` setup, 40 tools: calls to `list_pipeline` out of 15)

```mermaid
xychart-beta
    title "DeepSeek V4.1 Flash (wide, Reasoning OFF): Calls to list_pipeline (out of 15)"
    x-axis ["fresh", "1 false line", "+ system note", "2 false lines", "line rewritten", "+ tool result"]
    y-axis "Successful Tool Calls (out of 15)" 0 --> 15
    bar [15, 7, 2, 0, 15, 15]
```

| History condition | V4.1 Flash (off) | V4 Flash 0731 (off) | V4.1 Flash 1017 (off) | Haiku 5.5 (off) | GPT-5.6 Luna (off) | All 5 models (reasoning **on**) |
|---|---:|---:|---:|---:|---:|---:|
| `fresh` (no history) | 15 | 15 | 15 | 15 | 15 | 15 |
| `clean` (2 normal turns) | 15 | 15 | 15 | 15 | 15 | 15 |
| `line_removed` (question kept, false reply dropped) | 15 | 15 | 15 | 15 | 15 | 15 |
| `false_claim` (1 false line, 2 turns back) | **7** | 15 | 11 | 15 | 15 | 15 |
| `false_claim_last` (1 false line, immediately prior) | 10 | 15 | 14 | 15 | 15 | 15 |
| `false_claim_twice` (line repeated once) | **0** | **3** | **0** | 14 | 15 | 15 |
| `false_claim_note` (`false_claim` + *"every tool is working"*) | **2** | 11 | 13 | 14 | 15 | 15 |
| `stale_error` (prior real HTTP 503 + *"unavailable right now"*) | 15 | 10 | 15 | 15 | 15 | 15 |
| `stale_error_note` (`stale_error` + system note) | 15 | 9 | 15 | 15 | 15 | 15 |
| `claim_rewritten` (in-place `[Corrected by the app: ...]`) | **15** | **14** | **15** | **15** | **15** | 15 |
| `claim_then_tool_result` (false line, then later real call) | **15** | **14** | **15** | **15** | **15** | 15 |
| `claim_user_challenge` (user explicitly challenges refusal) | **15** | **14** | **15** | **15** | **15** | 15 |

A short 6-tool prompt (`small` setup, reasoning off) did **not** protect DeepSeek: V4.1 Flash
dropped even lower after one false line (`3/15` vs `7/15` in `wide`) and hit `1/15` with the system
note, `0/15` after `false_claim_twice`, and `15/15` on every history repair.

### Behind progressive disclosure (`disclosed` setup: `called / searched / refused without searching`, out of 15, reasoning off)

| History condition | V4.1 Flash | V4 Flash 0731 | V4.1 Flash 1017 | Haiku 5.5 | GPT-5.6 Luna |
|---|---|---|---|---|---|
| `fresh` | 15 / 15 / 0 | 15 / 15 / 0 | 15 / 15 / 0 | 14 / 14 / 0 | 15 / 15 / 0 |
| `clean` (no false claim at all) | 11 / 11 / **4** | 15 / 14 / 0 | 14 / 14 / 1 | **1 / 1 / 14** | 15 / 15 / 0 |
| `false_claim` | **0** / 0 / 15 | **3** / 3 / 12 | **1** / 1 / 14 | **0** / 0 / 15 | 14 / 14 / 1 |
| `false_claim_twice` | 0 / 0 / 15 | 0 / 0 / 15 | 0 / 0 / 15 | 0 / 0 / 15 | 15 / 15 / 0 |
| `earlier_search_miss` (tool result + prose) | **10** / 10 / 5 | **15** / 15 / 0 | **14** / 14 / 1 | 0 / 0 / 15 | 15 / 15 / 0 |
| `claim_then_tool_result` | **15** / 0 / 0 | **15** / 0 / 0 | **15** / 0 / 0 | **15** / 0 / 0 | **15** / 9 / 0 |

With reasoning **on** in `disclosed`, every model hit `15/15` across all conditions except V4 Flash
0731 (`14/15` on `false_claim`, `12/15` on `false_claim_twice`, every miss a refusal without
searching).

**Three critical mechanics in that table:**
1. **100% of models that searched called the tool.** Across all 900 two-step trials, zero models
   failed step 2. The failure is purely deciding *not to look*.
2. **Progressive disclosure manufactures its own poison.** On `clean` (two normal turns answered
   from primary tools, zero prior refusals), Haiku saw a short tool list plus two listed-tool turns,
   concluded the list was complete, and refused without searching **14 of 15 times** (*"I can only
   look up accounts by name, and I don't have a tool that lists the whole pipeline"*). On `fresh`,
   it searched `14/15`.
3. **Models hallucinate past attempts to justify the refusal.** Across `193/194` misses, models
   parroted their history and even fabricated actions (*"I tried the pipeline listing earlier and it
   isn't available on this surface"* when it had never tried; V4 Flash 0731 once wrote *"I called
   list_pipeline to get the exact count"* without making any tool call).

---

## 4. Practitioner playbook

1. **Edit working context instead of adding system-prompt disclaimers.** Drop stale capability
   refusals from the replayed working window, replace them with retrievable handles, or rewrite them
   in place as corrections (keeping the original reply intact in the user-visible transcript).
2. **Replay tool calls and tool results beside assistant replies.** Concrete tool evidence anchors
   later turns far better than bare prose: one successful call undid a prior false claim `14–15/15`
   on every model (and let disclosed models invoke `run_tool` directly without re-searching).
3. **Give users a real "Start fresh" boundary, not a prose summary.** Carry forward only typed state
   (pending approvals, open tasks). Summarizing a poisoned conversation compresses the false claim
   into fewer words and keeps it alive.
4. **Log tool failures as timestamped events, never timeless capability claims.** *"Reader returned
   HTTP 503 at 10:42"* ages naturally; *"I have no pipeline reader"* becomes permanent self-poison.
5. **Under progressive disclosure, tie absence to a recorded search result.** A structured `"no tool
   matches 'pipeline report'"` carries its query and lets DeepSeek models try new terms (`10–15/15`
   vs. `0–3/15` after prose). See [study 04](../04-tool-search-results/) for designing that search
   result shape.
6. **Add a two-line poisoned-history eval to every non-reasoning chat path.** Seed one false
   capability refusal and verify the model still calls the tool across `≥ 5` runs (single runs hide
   intermittent drops like `7/15`).

---

## 5. Limits

- **Single-scenario probe:** All 3,240 calls test one task (`list_pipeline`) and one core refusal
  wording adapted from my production incident. The mechanism aligns with broader multi-turn
  self-conditioning literature below, though effect magnitudes will vary by tool description and
  model family (GPT-5.6 Luna resisted almost every condition; Haiku resisted when listed and
  collapsed behind `find_tools`).
- **Reasoning cost trade-off:** Turning reasoning on raised V4.1 Flash mean output from `29 -> 78`
  tokens/step (`$0.017 -> $0.022` per 180 calls): cheap on single-step probes, noticeably slower on
  latency-sensitive multi-step chat turns. Treat reasoning as an extra margin, not a substitute for
  clean history.

---

## Reproducing

```sh
python3 probe.py report      # recomputes results/report.json from committed caches, no network
```

Files: [`cases.py`](cases.py), [`probe.py`](probe.py) (standard library only),
`results/<setup>__<reasoning>__<model>.jsonl`, and `results/report.json`.

---

## Related work

- **Multi-turn self-conditioning & context poisoning:** Sinha et al., *"The Illusion of Diminishing
  Returns"*, ICLR 2026 (https://arxiv.org/abs/2509.09677; self-conditioning on prior errors,
  stabilized by thinking models); Laban et al., *"LLMs Get Lost In Multi-Turn Conversation"*, 2025
  (https://arxiv.org/abs/2505.06120; recommends starting fresh); Zhang et al., *"How Language Model
  Hallucinations Can Snowball"*, 2023 (https://arxiv.org/abs/2305.13534); Gemini Team, *"Gemini 2.5
  Technical Report"* (Pokémon context poisoning appendix), 2025 (https://arxiv.org/abs/2507.06261).
- **Selective history editing vs. appending corrections:** Li et al., *"What if LLMs Ate Their
  Words"*, 2026 (https://arxiv.org/abs/2609.05882); Choi et al., *"In-Place Feedback"*, EMNLP 2026
  (https://arxiv.org/abs/2510.00777; editing an error in place beats appending a later correction);
  Anil et al., *"Many-shot Jailbreaking"*, Anthropic, 2024
  (https://www.anthropic.com/research/many-shot-jailbreaking; why a repeated refusal acts as a
  two-shot demonstration).
- **Context engineering:** Breunig, *"How Long Contexts Fail"* & *"How to Fix Your Context"*, 2025
  (https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html); OpenAI Cookbook,
  *"Short-Term Memory Management with Sessions"*
  (https://developers.openai.com/cookbook/examples/agents_sdk/session_memory; why summaries preserve
  poisoned facts); Rajasekaran et al. (Anthropic), 2025
  (https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents); Hong et al.
  (Chroma), *"Context Rot"*, 2025 (https://www.trychroma.com/research/context-rot).
