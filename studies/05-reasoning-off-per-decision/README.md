# 05 · Handling Reasoning-Budget Exhaustion in Agent Loops

*Taking a position on reasoning-model fallback policies: why toggling reasoning off mid-turn breaks
multi-step loops, why jumping straight to max output burns dollars on dead ends, and why stepped
output room with reasoning on won in production.*

---

## My position on reasoning retries in agent loops

When a reasoning model runs inside a long-context tool-calling loop, thinking tokens share the
output budget. On hard decisions, the model spends its entire `max_tokens` ceiling reasoning and
returns `finish_reason: "length"` with **neither a tool call nor a reply**. In my production chat
loop, **5.7% of reasoning calls (`37 / 649`)** hit that wall.

The two instinctive engineering fixes ("toggle reasoning off as a fallback" and "crank `max_tokens`
straight to the provider ceiling") are both traps in long-context production loops:

> **Reasoning is a property of a single decision, never a turn-level fallback switch. Turning
> reasoning off for the rest of a turn destroys refusal handling (19–29× repeated rejected calls);
> turning it off for a single retry causes hallucinated writes; jumping straight to a 131k ceiling
> hands non-converging loops a blank check. Recover by stepping output room up (`base -> 2x ->
> ceiling`) with reasoning still on, paired with a mechanical loop breaker.**

```mermaid
flowchart TD
    HIT["Step hits finish_reason: length (Empty Output)"] --> P1["Policy 1: Reasoning OFF for Rest of Turn"]
    HIT --> P2["Policy 2: Reasoning OFF for 1 Retry Only"]
    HIT --> P3["Policy 3: Reasoning ON, Jump to 131k Ceiling"]
    HIT --> P4["Policy 4: Reasoning ON, Stepped Room (base -> 2x -> ceiling)"]

    P1 --> R1["FAILED (Reverted in 3h): 19-29x identical rejected tool calls"]
    P2 --> R2["FAILED (Removed after 2 wks): Hallucinated saved records & bookings"]
    P3 --> R3["WASTEFUL: 16/20 fixed cleanly, but 4/20 burned all 131k ($0.16, 3-5 min)"]
    P4 --> R4["WINNER (Production Today): Captures 16/20 cheaply + mechanical loop stop"]
```

Where the API provides genuinely enforced separate thinking and answer budgets, cap thinking below
`max_tokens` so a tool call always fits, and verify in telemetry that the provider actually honours
the cap (I observed `11,103` reasoning tokens billed under a `4,000`-token cap).

---

## 1. The production timeline: three retry policies, measured

The agent is a single tool-calling loop ([study 02](../02-one-agent-loop/)) running DeepSeek V4.1
Flash by default and DeepSeek V4 Flash 0731 for fast turns through OpenRouter, with prompt contexts
averaging **64,000 to 81,000 tokens**.

| Date | Recovery policy when a decision hit `finish_reason: "length"` | What happened in production |
|---|---|---|
| Before Oct 6 | `2,400` tokens -> double to `4,800` -> one retry with reasoning off | 17 chat decisions in two weeks burned through both `2,400` and `4,800`. I raised base room to `16,384`. |
| Oct 7 (morning) | Retry that single decision with reasoning off, then reasoning back on | Unblocked the single call: on a captured rewrite decision, reasoning-on ran out `3/3` on both models while reasoning-off called the tool `6/6`. Downside: later steps often re-read the document and hit the ceiling again (`10` times across `3` test runs, spending ~25 of 57 minutes on cut-offs). |
| Oct 7 (afternoon) | Keep reasoning off for the **rest of the turn** | Stopped repeat cut-offs, but broke tool-result reading: V4.1 Flash sent the exact same rejected document update **19 and 23 times**; V4 Flash 0731 created the same file **29 times**. **Reverted after three hours.** |
| Oct 7 – Oct 21 | Reasoning off for **that one decision only** | Kept for two weeks as a fast escape hatch when a decision did not converge. |
| Oct 21 | **Removed** | A decision that needed to save a meeting record burned all `17,408` tokens thinking. The non-reasoning retry answered in plain text, once claiming the record was saved and two commitments booked (no write tool ran), and once claiming the record was someone else's to write. |
| Oct 21 (evening) | Reasoning on, retry with the route's **full ceiling (`131,072` tokens)** | `16/20` retries completed cleanly in `1,800` to `17,000` tokens. The other `4/20` reasoned through all `131,072` tokens and returned empty, costing **$0.16 and 3–5 minutes each**. |
| Oct 22 – present | Reasoning on, **stepped room**: `2×` the cut-off room first; full ceiling only on the final attempt | Captures the `16/20` that simply needed slightly more headroom without handing non-convergent loops a 131k blank check on retry #1. |

---

## 2. Two corroborating production measurements

### Accidental reasoning-off in background runs (14 days)
A per-task model override silently pinned reasoning off in background work, overriding the agent
loop's request for reasoning. Over 14 days on the same model:

```mermaid
xychart-beta
    title "Exact Consecutive Duplicate Tool Calls in Production (% of Steps, Same Model)"
    x-axis ["Production Chat (Reasoning ON)", "Background Runs (Bugged Reasoning OFF)"]
    y-axis "Duplicate Tool Calls (% of Steps)" 0 --> 20
    bar [1.3, 17.8]
```

| Surface | Reasoning | Exact consecutive duplicate tool calls | Pattern |
|---|---|---|---|
| Production chat | On | **1.3%** of steps | Occasional transient retries |
| Background runs (bugged override) | Off | **17.8%** (`697 / 3,917` steps) | Concentrated in 7 runs firing one identical call **13 to 79 times** |

### Replaying the real looping decisions
I replayed the exact production decision points from those looping runs with their real 64k–81k
token histories, toggling only `reasoning: {enabled: true | false}`:

| Point in the production history | Reasoning off repeated the call | Reasoning on repeated the call |
|---|---:|---:|
| Where a run **first** repeated a call | `1 / 18` | `0 / 17` |
| After the run had **already repeated 3 times** | **`4 / 21`** | **`0 / 20`** |

Without reasoning, a model that has entered a repetition pattern in a long context stays trapped in
it (a direct cousin of history self-conditioning in [study 06](../06-one-false-line/)).

---

## 3. Why the simpler alternatives failed

- **Retry the exact same request at the same budget:** On the captured rewrite decision, retrying at
  the same ceiling ran out `3/3` times on both models.
- **Lower reasoning effort globally (`effort: "low"` or `reasoning.max_tokens`):** In production,
  `low` effort still exhausted its room `2/3` times on the rewrite decision and turned another tool
  call into plain text. Provider-side `reasoning.max_tokens` was also unreliable: I observed
  `11,103` reasoning tokens billed under a `4,000`-token cap.
- **Turn reasoning off everywhere:** Cheap per call, but breaks multi-step recovery after tool
  refusals and invites hallucinated completions on write tasks.

*Note on synthetic reproduction:* I initially tried to reproduce the 19–29× repetition loops in a
small synthetic harness (~9k-token context, artificially choking step 2 to 8 tokens). That synthetic
probe did **not** reproduce either the repetition loops or the hallucinated-write failure,
confirming that those failures are specifically **long-context (64k–81k token) + genuine
overthinking** phenomena rather than short-prompt artifacts. I dropped the synthetic harness rather
than report an inconclusive toy benchmark.

---

## 4. Practitioner playbook for reasoning-model agent loops

1. **Treat `finish_reason: "length"` as an explicit state, never as empty output.** Never append a
   truncated or empty assistant message back into the conversation history.
2. **Grow output room in steps (`base -> 2x -> ceiling`), keeping reasoning on.** Most truncated
   steps need a modest bump (`16k -> 32k`), not an immediate jump to `131k` where a non-converging
   loop burns dollars and minutes.
3. **Use separate thinking vs. answer budgets where your API supports them.** Where providers expose
   adaptive thinking or independent thinking-token caps (and honour them), cap thinking below
   `max_tokens` so the model always retains room to emit a tool call. Verify honouring in telemetry
   rather than assuming the cap is enforced.
4. **Never downgrade reasoning for the rest of a turn.** A single stalled decision is not a reason
   to strip reasoning from every subsequent tool-result read in a long context.
5. **Never let a non-reasoning fallback claim a write.** If you keep a last-resort non-reasoning
   fallback, verify any claim of a state change against actual tool calls executed in the turn (or
   disallow writes on the fallback path and force a clean hand-back).
6. **Pair retry policies with a mechanical loop stop.** Answer an identical repeated refused call
   from turn state (or terminate tool use after 3 consecutive repeated calls) so a model stuck in a
   loop cannot fire 29 or 79 identical calls regardless of reasoning mode.
7. **Forbid silent per-task reasoning overrides.** A model profile tuned on single-shot evals will
   quietly break multi-step agent loops if it disables reasoning underneath the harness.

---

## Related work

- **Adaptive per-step reasoning:** Yang et al., *"Ares: Adaptive Reasoning Effort Selection for
  Efficient LLM Agents"*, 2026 (https://arxiv.org/abs/2603.07915; chooses reasoning effort per step
  rather than per task, cutting reasoning tokens by up to 52.7% without the accuracy drop of a fixed
  low effort).
- **Provider docs & cache trade-offs:** Anthropic *"Extended thinking"*
  (https://platform.claude.com/docs/en/build-with-claude/extended-thinking; notes adaptive thinking
  and that flipping thinking parameters mid-session invalidates prompt caches); OpenRouter
  *"Reasoning tokens"* (https://openrouter.ai/docs/guides/best-practices/reasoning-tokens; documents
  billed `finish_reason: "length"` with empty content); DeepSeek *"Thinking mode"*
  (https://api-docs.deepseek.com/guides/thinking_mode).
- **Overthinking & underthinking in agent loops:** Cuadron et al., *"The Danger of Overthinking:
  Examining the Reasoning-Action Dilemma in Agentic Tasks"*, 2025 (https://arxiv.org/abs/2502.08235);
  Wang et al., *"On the Underthinking of o1-Like LLMs"*, 2025 (https://arxiv.org/abs/2501.18585);
  Shen et al., *"Thinking vs. Doing"*, 2025 (https://arxiv.org/abs/2506.07976).
- **Agent loops & unfaithful execution:** Hou et al., *"When Agents Do Not Stop: Uncovering Infinite
  Agentic Loops in LLM Agents"*, 2026 (https://arxiv.org/abs/2607.01641); Zhang et al.,
  *"MIRAGE-Bench"*, 2025 (https://arxiv.org/abs/2507.21017).
