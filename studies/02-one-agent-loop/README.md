# 02 · One Agent Per Person—and the Four Narrow Places Hard Code Still Belongs

*Taking a stance on the single-agent vs. specialist-agent debate: why autonomous peer agents
collapsed in production, where ephemeral specialist workers actually fit, how late-2026 personal
agents (Muse, Dots, Duet, Instinct, Gemini Agent, Grok Bot) confirm the pattern, and why four
narrow boundaries still belong in hard code.*

---

## Our stance in the single-agent vs. multi-agent debate

The agent community spent two years debating **one general agent loop vs. a team of specialist
agents** as if the choice were binary: either cram everything into a monolithic prompt, or model
your software like an org chart (a mail agent, a triage agent, a research agent, a follow-up agent).

**Both extremes are wrong—because they argue about *how many models* instead of *who owns the
user's state*.**

After building the fragmented org-chart architecture first, running it in production, and then
tearing it down into **one agent loop per person**, our stance is explicit:

> **Give every person one persistent owner agent—one context, one memory, one permission model,
> one voice—and treat chat and background events as two triggers into that same loop. Never run
> autonomous peer agents that share a human without sharing live state. Use specialist sub-agents
> only as ephemeral, subordinate workers invoked *by* that owner loop—never as independent peers
> messaging the user on their own.**

That consolidation cut our background model calls by **~85%**, removed **~48,000 lines of source
(−25% peak-to-trough)**, and eliminated seven stacked repeat guards. Just as importantly, production
replays proved where *not* to trust the loop—leaving **four narrow, mechanical boundaries** in
deterministic code.

---

## 1. What "one agent loop" means—and where specialist workers actually fit

People hear *"one agent loop"* and assume it means *"never spawn a sub-agent and never call a
second model."* That is a strawman. The real architectural divide is **ownership of context and
human attention**:

```mermaid
flowchart TD
    subgraph BAD["Fragmented Peer Agents (What We Deleted)"]
        direction TB
        U1["Human User"]
        E1["Events, Mail, Timers"]
        C1["Chat Agent (Own Context)"]
        B1["Background Agent (Own History)"]
        P1["11 Specialist Pipelines (Mail / Research / Follow-ups)"]
        G1["7 Stacked Repeat & Dedupe Guards"]
        U1 <--> C1
        E1 --> B1
        E1 --> P1
        B1 --> G1
        P1 --> G1
        G1 -->|"Collisions, Duplicates, Quiet-Hour Spam"| U1
    end

    subgraph GOOD["One Owner Loop + Subordinate Workers (Production Today)"]
        direction TB
        U2["Human User"]
        E2["External Event Trigger List"]
        L2["Per-Person Lock"]
        O2["One Owner Agent Loop (Shared Context, Memory, Permissions)"]
        W2["Ephemeral Specialist Workers (Fan-Out / Dirty Context / Independent Proof)"]
        H2["4 Hard-Code Boundaries (Money / Outward Approval / Access / Mechanical Stops)"]
        U2 <--> L2
        E2 --> L2
        L2 --> O2
        O2 <-->|"Invokes & Reads Back"| W2
        O2 --> H2
        H2 -->|"Gated External Effects & One Voice"| U2
    end
```

### The exact line: autonomous peers vs. subordinate workers

| Pattern | Owns user memory & voice? | Talks to human directly? | Verdict |
|---|---|---|---|
| **Autonomous peer agents** (separate chat agent, background agent, mail pipeline, follow-up bot) | Split across silos | Yes — multiple competing queues | **Anti-pattern.** Causes collisions, stale preferences, and stacked repeat guards. |
| **One owner loop per person** (chat + background events share one stateful loop) | **Yes — single owner** | **Yes — one voice** | **Default architecture** for any personal, workspace, or ongoing assistant. |
| **Ephemeral specialist workers** (short-lived sub-agents spawned by the owner) | No — returns distilled result to owner | **Never** | **Use selectively** when hitting one of three structural walls below. |
| **Specialist models as tools** (e.g., decision-model set filter in [study 03](../03-where-a-decision-model-belongs/) or tiered model routing) | No — called inline like any tool | **Never** | **Great fit.** Cheap specialization without splitting state. |

When *should* the one owner loop spawn a subordinate specialist worker? Only when you hit a real
structural wall—never just to mirror a company org chart:

1. **True parallel fan-out:** Researching 15 companies or checking 10 independent sources
   concurrently, where breadth matters more than shared turn-by-turn history.
2. **Dirty-context isolation:** Digesting 200k tokens of raw logs, DOM trees, or PDFs inside a
   throwaway worker and returning a clean summary so the owner loop's working context does not rot.
3. **Adversarial / independent verification:** A read-only checker with uncorrelated context that
   cannot edit the author's work—exactly the independent Work Order Proof runner we built in
   [study 01](../01-proof-on-the-real-seam/).

---

## 2. Where the industry moved in late 2026

Notice that the late-2026 wave of proactive personal and workplace agents—**Meta Muse**,
**ChatGPT Dots**, **Claude Duet**, **Instinct**, **Gemini Agent**, and **Grok Bot**—quietly
abandoned the 2024–2025 "crew of independent specialist agents" pattern. Across every major lab,
the winning product shape converged on the same two pillars we hit in production: **one persistent
personal owner per user**, boxed inside **hard deterministic runtime and approval boundaries**.

| Late-2026 system | Owner model | Where specialists / routing fit | Hard-code boundary |
|---|---|---|---|
| **Meta Muse** | One personal agent per user on a persistent **Muse Secure VM** (WhatsApp, app, glasses) | Agent-to-agent via *Muse Network* is **person-to-person**, not splitting one user's inbox | **Sentinel** host security layer enforcing read/write permissions before web/app actions |
| **ChatGPT Dots** | Always-on personal cloud agent (`@name-dot`) with its own computer, browser, and Dotmail | Thousands of connectors/tools behind one Activity View and one user context | Strict user-approval protocols for payments, credentials, and external sends |
| **Claude Duet** | Proactive workspace owner watching calendar, email, Slack, and docs on a persistent cloud computer | Tiered model cascade and cloud tools under one continuous professional briefing loop | Isolated sandbox execution and explicit human review on outward workspace actions |
| **Instinct** | Single text/phone-first personal concierge operating apps and browsers on a persistent cloud host | Single orchestrator per person handling end-to-end consumer errands | Privacy and payment-access controversies highlight why hard boundaries cannot live only in prompts |
| **Gemini Agent** | Universal Workspace agent operating across Gmail, Drive, Docs, Slack, and enterprise systems | Dynamic team **skills** + smart multi-model routing under one workspace identity | Cryptographic agent identities, administrative spend caps, and enterprise firewalls |
| **Grok Bot** | Persistent cloud-computer AI teammates across Slack, Teams, iMessage, and X | Separate bots represent distinct teammates/jobs (plus Code Mode), not hidden colliding pipelines | Isolated VMs with terminal/filesystem boundaries and user-approved checkpoints |
| **Our production system** | **One agent loop per person** (chat + external events share one context and per-person lock) | Visible specialist tools ([study 03](../03-where-a-decision-model-belongs/)) and isolated provers ([study 01](../01-proof-on-the-real-seam/)) | **Four narrow boundaries:** fixed-input money, outward approvals, access/idempotency, mechanical stops |

The industry takeaway matches our production logs: **split agents by *who* the work belongs to (or
by explicit isolated jobs), never by *which app or background trigger* fired.** And when an agent
lives persistently across chat and background, deterministic boundaries move *out* of workflow
graphs and *down* into the execution layer (Sentinel, cryptographic identities, approval gates,
spend caps).

---

## 3. What fragmentation actually cost us in production

Before consolidation, our production service ran **two planner loops** beside **eleven domain
pipelines** (each carrying 3 to 19 tools) across three separate context worlds:

| Surface | Triggered by | What it could see | How it reached the user |
|---|---|---|---|
| Chat agent | User message | The conversation | Chat replies |
| Per-person background agent | Work changes, schedules | Its own prior runs—not chat | Separate notices, questions, approvals |
| 11 specialised pipelines (attention, commitment, research, inbound mail, meeting synthesis) | Timers and events | Code-assembled slice; no shared history or goal | Their own notices, questions, approvals |

Every pipeline looked clean in isolation. Together, context blindness generated relentless
self-inflicted noise:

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
first instinct was to patch symptoms—repeat checks, dedupe rules, cooldowns, review passes. Seven
guards later, each guard was just another context-blind layer papering over the split.

---

## 4. How we consolidated—and what the numbers did

We consolidated in two phases—deleting low-value pipelines first, then folding the remaining
background agent into the chat agent across five steps, gated on the same restored-production
outcome eval at every step:

1. **One loop:** Chat and background run the exact same loop, prompt, tools, and model.
2. **One context:** Event-triggered turns read the user's conversation, notes, and pending items.
3. **One permission model:** Deleted a separate 1,900-line background permission subsystem (7
   switches) that had refused 50 updates in 30 days that the chat agent was allowed to make.
   Outward approval gates (sending mail, publishing, paying) stayed untouched.
4. **Events replace timers:** One user-visible event trigger list + a per-person lock so chat and
   background never race. No cron timers waking the model when nothing changed.
5. **One voice:** Only the turn decides whether to message, add a "needs you" item, or request
   approval; marking work done stops its follow-ups.

### Background calls and spend dropped 85–90%

Read-only aggregates from the model-call ledger for event/pipeline-started turns (user-started chat
turns excluded from both sides; cheaper unattended hosting started a week *before* consolidation,
so the drop is purely from eliminated runs):

```mermaid
xychart-beta
    title "Weekly Background Model Calls (Before vs. After Consolidation)"
    x-axis ["Before (Pipelines)", "After Wk 1", "After Wk 2", "After Wk 3 (5d)"]
    y-axis "Model Calls" 0 --> 7000
    bar [6656, 1187, 953, 658]
```

| Period | Background calls | Background spend | Spend / call |
|---|---:|---:|---:|
| Before (last full week of pipelines) | 6,656 | $51.64 | $0.0078 |
| After, week 1 | 1,187 | $7.69 | $0.0065 |
| After, week 2 | 953 | $6.22 | $0.0065 |
| After, week 3 (5 days) | 658 | $5.34 | $0.0081 |

### Cross-surface coherence jumped on restored-production evals

Ten outcome cases run on restored copies of production with production models (DeepSeek V4.1 Flash)
and the real scheduler—graded strictly on final state and what reached the user, never on wording
or tool order (baseline and early steps ran 3×; later steps 1× against stored baselines, rerunning
any regression):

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
all; once delivery worked, it sent two. Eval spend rose from `$0.71–$0.99` to `$1.72` per 10-case
run because the consolidated agent actually executed the cross-person handoffs and carried real
context the split system dropped.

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

Deleting the fixed pipelines also surfaced hidden silent truncations: an audit uncovered **ten
unmeasured caps** (extraction cutting off at 4,000 chars while 24 of 181 inbound messages were
longer; a research brief truncated at 4,000 chars causing ~30 wasted searches; a row cap stopping
paid research at 1% of its allocation), plus a polling sweep beside push notifications generating
**10,811 draft reads in 43 hours** (87% of all audit rows).

*Unproved removal:* One audience-scope guard on writes was deleted without a controlled leak
measurement either way.

---

## 5. The four narrow places where hard code stayed (or earned its way back)

Deleting workflow machinery is not an argument for "put everything in prompts." Four narrow
boundaries either stayed deterministic code or forced their way back on production replays:

```mermaid
flowchart LR
    A["One Owner Agent Loop (Decides What & How)"] --> B1["1. Fixed-Input Money Code (Binds DB Fields & Units)"]
    A --> B2["2. Outward Approval Gate (Send / Publish / Pay / Sign)"]
    A --> B3["3. Access, Identity & Idempotency (RLS / Auth / Receipts)"]
    A --> B4["4. Mechanical Stops (Loops / 32 KB Cap / Wake Filter / Host Routing)"]
```

1. **Money arithmetic with fixed record inputs.** We removed deterministic pricing and
   business-case tools expecting the agent to read the catalogue and compute in a spreadsheet.
   Replays on restored production copies **failed 3/3 on both analysis tasks** (`$714,500` instead
   of `$664,500`; `46%` of revenue instead of `43.2%`), mixing delivery-days with partner-days and
   hardcoding constants. Giving the agent an exact **calculator tool** listed on every turn **still
   failed 3/3**: errors moved from arithmetic to choosing inputs and units. A calculator does not
   bind inputs; deterministic money code reading fixed database fields does.
2. **The outward boundary.** Sending email, publishing, paying, and signing stay behind
   server-enforced approval gates; the agent drafts and asks, a human decides. Boundary refusals
   (`44` before, `48` after) kept firing cleanly after the surrounding machinery vanished.
3. **Access, identity, and idempotency.** Row-level security, approver identity, sender
   authentication, message-ID deduplication, and receipts for external side effects.
4. **Mechanical stops that judge nothing about the work.** Once the seven repeat guards were gone,
   two chat turns looped until cancelled (triggered by a tool-search schema bug,
   [study 04](../04-tool-search-results/)). Simple, judgment-free stops came back: ending tool use
   after three consecutive steps repeating answered calls; answering a repeated refused call from
   turn state; capping carried-forward tool output at 32 KB per call (after one turn hit 128,800
   tokens and timed out at 390 s); a wake filter skipping the user's own sent mail and bulk lists;
   and code-enforced cheapest-host routing for unattended work (after one fast-host rule spiked
   daily spend from `< $2/day` to `$27.85` in a single day).

**The dividing rule:** none of the four decides *what* the user's work is or *how* to solve it.
They compute exact money from fixed inputs, enforce identity/access, hold external side effects for
a human, or bound bytes, spend, and loops.

---

## 6. The real cost of one context—and four traps to avoid

Keeping one shared context is not free: our production prompts averaged **64,000–81,000 tokens**,
and reasoning-only cut-off replies rose from `0.3%` of calls under 50k tokens to `6.7%` above 150k.
The fix is bounding conversation history, making older turns searchable, and offloading dirty reads
to ephemeral workers—not splitting the user's owner back into competing peer agents.

Four implementation traps we hit (each fixed within a week, none inherent to one-agent design):

- **Don't strip tool-search schemas to save bytes.** When the tool list filled up, found tools
  stopped joining and the agent searched the same tool name up to 124 times in one turn
  ([study 04](../04-tool-search-results/)).
- **Don't retry truncated reasoning at full output ceiling (or with reasoning off).** Jumping to
  131k tokens burned budget; disabling reasoning caused false write claims
  ([study 05](../05-reasoning-off-per-decision/)).
- **Don't store a user's background loop as an ordinary task.** Marking that task "done" silently
  disabled their background assistant for days.
- **Don't let the agent's own writes wake it.** One chat edit triggered four background runs; one
  tool call triggered seven. Wake strictly on external state changes.

---

## 7. Practitioner rules

1. **Split agents by *who* the work is for, not *what kind* of work it is.** One persistent owner
   per person shares memory and permissions; task-based peer agents (mail agent, research agent,
   follow-up agent) share a human without sharing state.
2. **Treat background execution as a trigger, not a second agent.** Chat and background differ only
   in what starts the turn and whether a person is watching live.
3. **Keep specialist sub-agents ephemeral and subordinate.** Spawn them only for parallel fan-out,
   dirty-context isolation, or independent verification—and never let them message the user or hold
   separate approval queues.
4. **Treat stacked guards as an architectural smell.** Repeat guards, dedupe layers, and review
   passes usually patch over agents deciding without seeing each other's work. Remove the split
   first.
5. **Move hard code down to narrow, mechanical boundaries.** Put fixed-input money code, outward
   approval gates, access/idempotency, and byte/loop/spend stops in code—never routing tables,
   categories, or workflow step orders.

---

## Related work

- **Single vs. multi-agent architecture:** Yan (Cognition), *"Don't Build Multi-Agents"*, 2025
  (https://cognition.com/blog/dont-build-multi-agents — shared context & implicit decisions); Sarkis
  (Anthropic), *"When to fold subagents into your main agent loop"*, 2026
  (https://claude.com/blog/building-agents-when-to-fold-subagents-into-your-main-agent-loop);
  Schluntz & Zhang (Anthropic), *"Building effective agents"*, 2024
  (https://www.anthropic.com/engineering/building-effective-agents); Hadfield et al. (Anthropic),
  *"How we built our multi-agent research system"*, 2025
  (https://www.anthropic.com/engineering/multi-agent-research-system — parallel research fan-out at
  ~15× tokens, poorly suited to shared-context personal work).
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
