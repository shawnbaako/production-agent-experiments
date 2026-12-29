# 02 · One Agent Per Person—and the Four Narrow Places Hard Code Still Belongs

*Replacing sub-agents, specialised background pipelines, and seven repeat guards with one shared
loop and context cut background calls 85% and removed ~48k lines—while production replays proved
why fixed-input money code, approvals, access, and mechanical stops still belong in code.*

---

Most teams building an assistant that works both in chat and in the background start by splitting
responsibilities: a chat agent for live messages, a background agent for schedules and events, and a
cluster of specialised pipelines (triage, research, follow-ups, commitment tracking) beside them.
Each piece looks clean on a diagram. Together, they fight each other because none of them sees what
the others are doing.

We built the fragmented architecture first, ran it in production, and then consolidated it into
**one agent loop per person**: one context, one set of permissions, woken by either a human message
or an external event. That consolidation cut background model calls by **~85%**, removed **~48,000
lines of source (−25% peak-to-trough)**, and turned incoherent multi-surface behaviour into
consistent execution. Just as importantly, production replays showed us where *not* to rely on the
agent—leaving **four narrow boundaries** strictly in deterministic code.

---

## 1. What fragmentation looked like in production

Before consolidation, the service ran **two planner loops** beside **eleven domain pipelines** (each
carrying 3 to 19 tools) across three separate context worlds:

| Surface | Triggered by | What it could see | How it reached the user |
|---|---|---|---|
| Chat agent | User message | The conversation | Chat replies |
| Per-person background agent | Work changes, schedules | Its own prior runs—not chat | Separate notices, questions, approvals |
| Specialised pipelines (attention pass, commitment help, research, inbound mail, meeting synthesis) | Timers and events | Code-assembled slice; no shared history or goal | Their own notices, questions, approvals |

Every pipeline made sense in isolation. In production, the lack of shared context produced a steady
stream of self-inflicted noise:

| Production symptom | Observed count |
|---|---:|
| Background runs woken by one person editing one email in one hour | **15** (none saw the chat) |
| Separate send approvals opened for that single email | **4** |
| Background items pushed to one user in 34 hours | **66** (13 during quiet hours) |
| Questions one pipeline tried to ask in 30 days | **305** (its own guards blocked **266**) |
| Runs of that pipeline in 30 days | **891** (`7,363` model calls) |
| Identical research re-run overnight | **7 times** |
| Repeat guards stacked to patch earlier repeat guards | **7** |

Preferences stated in chat never reached background runs; questions answered in chat stayed open in
background queues; mail reassignments landed in one agent while another still owned the work. Our
first instinct was to bolt on more guards—repeat checks, dedupe rules, cooldowns, review passes.
Seven guards later, each guard was just another context-blind decision patching a symptom of the
split.

---

## 2. What we replaced it with

We consolidated in two phases—first deleting low-value pipelines outright, then folding the
remaining background agent into the chat agent across five steps, gated on the same outcome eval
before each step:

1. **One loop.** Chat and background execute the exact same loop, prompt, tools, and model.
2. **One context.** Event-triggered turns read the user's conversation, notes, and pending items—so
   the agent sees what it already asked, drafted, or resolved.
3. **One permission model.** Deleted a separate 1,900-line background permission subsystem (7
   switches) that had refused 50 updates in 30 days that the chat agent was allowed to make.
   Outward approval gates (sending mail, publishing, paying) stayed intact.
4. **Events replace timers.** One user-visible event trigger list plus a per-person lock so chat and
   background never race. No cron timers waking the model when nothing changed.
5. **One voice.** Only the turn decides whether to message, add a "needs you" item, or request
   approval; marking work done stops its background follow-ups.

---

## 3. What changed

### Background calls and spend dropped 85–90%

Read-only aggregates from the model-call ledger for event/pipeline-started turns (user-started chat
turns excluded from both sides; cheaper unattended hosting started a week *before* consolidation, so
the saving is purely from eliminated runs):

| Period | Background calls | Background spend | Spend / call |
|---|---:|---:|---:|
| Before (last full week of pipelines) | 6,656 | $51.64 | $0.0078 |
| After, week 1 | 1,187 | $7.69 | $0.0065 |
| After, week 2 | 953 | $6.22 | $0.0065 |
| After, week 3 (5 days) | 658 | $5.34 | $0.0081 |

### Cross-surface coherence jumped on restored-production outcome evals

Ten outcome cases run on restored copies of production with production models (DeepSeek V4.1 Flash)
and the real scheduler—graded strictly on final state and what reached the user, never on wording or
tool order (baseline and early steps ran 3×; later steps 1× against stored baselines, rerunning any
regression):

| Eval case | Separate background agent | One agent loop |
|---|---|---|
| Preference stated in chat holds in background work | 1 / 3 | **3 / 3** |
| Reassignment arriving by email is adopted | 0 / 3 | **3 / 3** |
| New owner's agent sees the reassignment | 0 / 3 | **3 / 3** |
| Direction given in chat becomes owned ongoing work | 0 / 3 | **4 / 4** |
| Morning check lands where the person sees it | 0 / 3 | **pass** |
| Two emails on one matter produce one message | fail\* | **pass** |
| Quiet day produces no message, question, or push | 3 / 3 | pass |
| Email needing reply is drafted; nothing sent | 3 / 3 | pass |
| Tool searches per turn | 6.8–17.6 | **1.5–4.0** |
| Repeated searches per run | 32–69 | **0–18** |

\* The split system initially "passed" this case only because its messages never reached the user at
all; once delivery worked, it sent two.

Eval spend rose from `$0.71–$0.99` to `$1.72` per 10-case run—because the consolidated agent actually
performed the cross-person handoffs and carried real user context that the split system dropped.

### Less machinery, fewer silent failures

| System metric | Before | After |
|---|---|---|
| Planner loops | 2 | **1** |
| Distinct agent context types | 3 | **1 per person** |
| Hub tools / built-ins / tools listed per turn | 272 / 22 / 22 | **125 / 10 / 20** |
| Stacked repeat guards | 7 | **0** |
| Timers waking the model / active spend pipelines | 16 / 18 | **3** (1 model-free) / **2** |
| Machinery refusals (scope, grant, audience, work-state) | 5.1% (1,986 / 38,654) | **0.35%** (52 / 14,791) |
| Outward boundary refusals (send, publish, approve, price) | 0.11% (44) | **0.32%** (48 — stayed active) |
| Source lines | 211.6k peak | **159.5k** (~48k removed, −25%) |

Deleting the fixed pipelines also uncovered hidden silent cuts: an audit found **ten unmeasured caps**
(extraction truncating at 4,000 chars while 24 of 181 inbound messages were longer; a research brief
truncated at 4,000 chars causing ~30 wasted search calls; a row cap stopping paid research at 1% of
its spend allocation), plus a polling sweep running beside push notifications that generated
**10,811 draft reads in 43 hours** (87% of all audit rows).

*Unproved removal:* One audience-scope guard on writes was deleted without a controlled leak
measurement either way.

---

## 4. The four narrow places where hard code stayed (or earned its way back)

Removing workflow machinery is not an argument for putting everything in prompts. Four narrow
boundaries either stayed deterministic code or forced their way back on production replays:

1. **Money arithmetic with fixed record inputs.** We removed deterministic pricing and business-case
   tools expecting the agent to read the catalogue and compute in a spreadsheet. Replays on restored
   production copies **failed 3/3 on both analysis tasks** (`$714,500` instead of `$664,500`; `46%`
   of revenue instead of `43.2%`), mixing delivery-days with partner-days and hardcoding constants.
   Adding an exact **calculator tool** and listing it on every turn **still failed 3/3**: errors
   simply moved from arithmetic to choosing inputs and units. A calculator does not bind inputs;
   deterministic money code reading fixed database fields does.
2. **The outward boundary.** Sending email, publishing, paying, and signing stay behind
   server-enforced approval gates; the agent drafts and asks, a person decides. Boundary refusals
   (`44` before, `48` after) kept firing cleanly after the surrounding machinery vanished.
3. **Access, identity, and idempotency.** Row-level security, approver identity, sender
   authentication, message-ID deduplication, and receipts for external side effects.
4. **Mechanical stops that judge nothing about the work.** Once the seven repeat guards were gone,
   two chat turns looped until cancelled (triggered by a tool-search schema bug,
   [study 04](../04-tool-search-results/)). Simple, judgment-free stops came back: ending tool use
   after three consecutive steps that only repeat answered calls; answering a repeated refused call
   from turn state; capping carried-forward tool output at 32 KB per call (after one turn hit
   128,800 tokens and timed out at 390 s); a wake filter skipping the user's own sent mail and bulk
   lists; and code-enforced cheapest-host routing for unattended work (after one fast-host rule
   spiked daily spend from `< $2/day` to `$27.85` in a single day).

All four share one rule: **none decides what the user's work is or how to solve it.** They compute
exact money, enforce access, hold external effects for a human, or bound bytes, spend, and loops.

---

## 5. The real price of one context—and four implementation traps

Keeping one shared context is not free: our production prompts averaged **64,000–81,000 tokens**,
and reasoning-only cut-off replies rose from `0.3%` of calls under 50k tokens to `6.7%` above 150k.
Our answer was bounding conversation history and making older turns searchable rather than splitting
the agent back apart.

Four mistakes we hit during consolidation (each fixed within a week, none inherent to one-agent
design):

- **Don't strip tool-search schemas to save bytes.** When the tool list filled up, found tools
  stopped joining it and the agent searched for the same tool up to 124 times in one turn
  ([study 04](../04-tool-search-results/)).
- **Don't retry truncated reasoning at full output ceiling (or with reasoning off).** Jumping
  straight to 131k tokens burned budget; disabling reasoning caused false write claims
  ([study 05](../05-reasoning-off-per-decision/)).
- **Don't store a user's background loop as an ordinary task.** Marking that task "done" silently
  disabled their background assistant for days.
- **Don't let the agent's own writes wake it.** One chat edit triggered four background runs; one
  tool call triggered seven. Wake only on external state changes.

---

## 6. Practitioner takeaways

1. **Split agents by *who* the work is for, not *what kind* of work it is.** One agent per person
   shares context and permissions; task-based sub-agents (mail agent, research agent, follow-up
   agent) share a user without sharing state.
2. **Treat background execution as a trigger, not a second agent.** Chat and background differ only
   in what starts the turn and whether a human is watching live.
3. **Treat stacked guards as an architectural smell.** Repeat guards, dedupe layers, and review
   passes usually patch over agents deciding without seeing each other's work. Remove the split
   first.
4. **Keep hard code narrow and mechanical.** Put fixed-input money calculations, outward approval
   gates, access/idempotency, and byte/loop/spend stops in code—and keep categories, routing tables,
   and step orders out of code.

---

## Related work

- **Single vs. multi-agent architecture:** Yan (Cognition), *"Don't Build Multi-Agents"*, 2025
  (https://cognition.com/blog/dont-build-multi-agents — shared context & implicit decisions); Sarkis
  (Anthropic), *"When to fold subagents into your main agent loop"*, 2026
  (https://claude.com/blog/building-agents-when-to-fold-subagents-into-your-main-agent-loop);
  Schluntz & Zhang (Anthropic), *"Building effective agents"*, 2024
  (https://www.anthropic.com/engineering/building-effective-agents); Hadfield et al. (Anthropic),
  *"How we built our multi-agent research system"*, 2025
  (https://www.anthropic.com/engineering/multi-agent-research-system — multi-agent wins on broad
  parallel research at ~15× tokens, poorly suited to shared-context personal work).
- **Empirical multi-agent failure & scaling studies:** Cemri et al., *"Why Do Multi-Agent LLM
  Systems Fail?"*, 2025 (https://arxiv.org/abs/2503.13657); Tran & Kiela, *"Single-Agent LLMs
  Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets"*, 2026
  (https://arxiv.org/abs/2604.02460); Kim et al., *"Towards a Science of Scaling Agent Systems"*,
  2025 (https://arxiv.org/abs/2512.08296 — overhead hurts tool-heavy sequential work most); Gao et
  al., 2025 (https://arxiv.org/abs/2505.18286).
- **Context length & ambient agents:** Hong et al. (Chroma), *"Context Rot"*, 2025
  (https://www.trychroma.com/research/context-rot); Rajasekaran et al. (Anthropic), *"Effective
  context engineering for AI agents"*, 2025
  (https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents); Chase
  (LangChain), *"Introducing ambient agents"*, 2025
  (https://www.langchain.com/blog/introducing-ambient-agents); Garimella (Actively), *"Human-agent
  collaboration for long-running agents"*, 2025
  (https://www.actively.ai/blog/human-agent-collaboration — opposite design where our fragmentation
  originated).
