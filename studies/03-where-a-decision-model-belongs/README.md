# 03 · Nine Placements for a Decision Model, One That Survived

*Taking a position against the "decision-model middleware" trend: why offline accuracy did not decide
what stayed in production, why every fixed router, tool guard, output checker, and post-run
reviewer was deleted within days, and why only a visible tool in the agent's hands survived.*

---

## My position on decision models in agent harnesses

Small "System One" decision models (models like Jev or Clef that answer a typed question: yes/no,
choice, or score, with a calibrated probability for a fraction of a cent) have sparked a popular
2026 harness pattern: **wire them around your agent as middleware.** Route prompts before the agent
starts, guard tool calls silently inside the harness, fact-check every sentence of output, and
grade every finished trajectory.

After testing **nine placements** in a production assistant (DeepSeek V4.1 Flash + TypeSafe Jev
1.13/1.14 via OpenRouter), shipping four that scored brilliantly offline, and deleting three of
those four within eight days, my position is direct:

> **Stop wrapping your agent in decision-model middleware. Every fixed-path placement I tried
> became a context-blind authority that fought the agent, double-checked the wrong evidence, or
> dumped unread flags onto a dashboard. The only placement that survived puts the decision model
> *inside* the agent's visible tool list and returns ranked probabilities, never a silent threshold
> cut-off.**

Offline accuracy did not decide a single survivor. **Placement** did: who chose to invoke the model,
what evidence it saw, and who acted on its answer. (The routing probe is reproducible in
[`routing/`](routing/), my pinned 11-language benchmark of a decision model as an agent search
reranker lives in [study 08](../08-search-ranking-for-agents/), and a second-domain replication of
the whole-source checker lesson lives in [study 09](../09-checking-extracted-facts/).)

---

## 1. Visual map: eight dead middleware placements vs. one surviving tool

```mermaid
flowchart LR
    IN["Incoming Event / Request"] --> D1["X Event Tagger (Never Shipped)"]
    IN --> D2["X Priority Side-Layer (Dropped)"]
    IN --> D3["X Pre-Agent Subject Picker (Deleted Day 9)"]
    IN --> D4["X Model Router (Deleted - 9/9 Default)"]
    IN --> AGENT["Main Agent Loop"]
    AGENT <-->|"Chooses When to Ask & Reads Top-N"| SURV["SURVIVED: Visible Set-Filter Tool (Ranked Probabilities)"]
    AGENT --> D5["X Inside-Tool Repeat Guard (Deleted Day 1)"]
    AGENT --> D6["X Sentence Output Checker (Deleted Day 1)"]
    AGENT --> D7["X Image Output Picker (Dropped - Silent Gateway Drop)"]
    AGENT --> D8["X Post-Run Reviewer (Deleted Day 8 - Unread Page)"]
```

Experiments ran on 2026-10-18 with frozen question wordings, dev-split thresholds, and held-out
evaluation (`~$6.30` total spend, `< $1` on Jev; a 24-label spot check found zero disagreement):

| Placement | Role in architecture | Held-out measurement | Production fate |
|---|---|---|---|
| **Set filter** (one yes/no question per item over a large set) | **Visible tool the agent chooses to call** | `25/26` planted items in top 10 (vs. `9` keyword) | **Kept** (still in production on Jev 1.14) |
| Pick subject record before agent runs | Fixed pre-agent step | Accuracy never recorded | **Removed after 9 days** (16 patch commits) |
| Route delegated task to a model profile | Fixed pre-subtask router | `85` cases: `91.8%` (v1) / `100%` (v2); keyword rule `97.6%` | **Removed**: picked default `9/9` times in prod |
| Check every sentence of agent output against cited sources | Fixed post-write checker | `36` outputs / `941` sentences: P `0.87`, R `0.81`; `46/49` planted errors caught | **Shipped Oct 19 -> deleted Oct 20** |
| `"Has this already been done?"` | Fixed annotation inside 3 tools | `86` items: `51/65` repeats caught (vs. `15` exact-ID rule) | **Shipped Oct 19 -> deleted Oct 20** |
| Review each finished run | Fixed post-run evaluator | `120` runs: repeat P `0.92` / R `0.95`; no-result P `0.86` / R `0.86` | **Shipped Oct 19 -> deleted Oct 27** |
| Tag every arriving event | Fixed event annotation | `"Asks for something"`: AUROC `0.73`, P `0.08`; action prediction AUROC `0.42–0.64` | Never shipped |
| Predict what a user acts on | Trained side-layer | `209` labels: AUROC `0.97` from item type alone vs. `0.67` zero-shot decision model | Dropped |
| Pick between two generated images | Fixed output picker | `53` pairs: answered `"first"` `106/106` times | Dropped (gateway silently dropped image payload) |

---

## 2. Why high offline scores still died in production

Every high-scoring placement failed for an **architectural** reason, not a modeling one:

- **The output checker (deleted in 24 hours):** Flagged ~25% of every draft in production. In real
  research dossiers, **59% of sentences** were unsupported by the *cited* sources passed to the
  checker, and **46% of all sentences** were true facts pulled from *other* tools the agent had
  read (CRM records, earlier threads, HTTP error responses). Checking cited sources alone audited
  the wrong evidence set right beside an existing human approval step. Passing every tool result
  fixes the evidence mismatch (confirmed in a second domain in
  [study 09](../09-checking-extracted-facts/)), though non-claims like greetings still trigger false
  flags and short-window local checkpoints truncate long traces.
- **The `"already done?"` tool guard (deleted in 24 hours):** Caught 3× more repeats than exact-ID
  matching, over-flagged anyway, and sat as one of four guards stacked on the exact same
  architectural disease: separate background agents running blind to each other's work. Folding into
  one agent removed the root cause ([study 02](../02-one-agent-loop/)).
- **The post-run reviewer (deleted after 8 days):** Audited 27 production runs and flagged 4 cleanly
  onto an operations page nobody acted on. A verifier whose signal reaches no actor is pure overhead.
- **The model router (removed immediately):** Accurate offline (`100%`), pointless in production.
  Only two profiles were eligible for tool-using subtasks, so it chose the default `9/9` times. Even
  with all four profiles offered ([`routing/`](routing/)), a free keyword rule hit `93.4–97.4%` vs.
  `98.7–100%` for tuned Jev/Clef prompts.

---

## 3. Why the one survivor worked, and its hidden visibility condition

| Placement | Who acts on the score | Fate |
|---|---|---|
| Before the agent | Fixed code, before the agent sees the task | Removed twice |
| On the agent's draft | Human reviewer, as extra noise beside existing review | Removed |
| Inside tool results | Agent, whether or not it asked | Removed |
| After the run | Nobody | Removed |
| **As a visible agent tool** | **The agent, when the task warrants scanning a set** | **Kept** |

With the set filter in its visible tool list, the agent wrote its own yes/no question (often sharper
than my hand-written templates), skipped the tool when a narrow client filter sufficed, and read the
top of the ranked list itself. No downstream code acted blindly on a raw probability cut-off.

**The visibility condition:** In a scratch-mailbox test (`n=1` trial per arm, DeepSeek V4.1 Flash),
the agent invoked the set filter on **`3/3` mailbox-wide requests** when listed directly, finding
**`30/30`** planted items (adding `~$0.03` per 1,500 threads while cutting main-agent spend
`15–46%`), and invoked it **`0/12` times** when hidden behind tool search (`22/30` found, identical
to `23/30` with the tool absent). If a decision-model tool is meant to replace brute-force scanning,
it must sit in the primary visible tool list.

---

## 4. Two operational traps from the dropped experiments

### Trap 1: Strong rankings hide brutal threshold fragility
Rewording the `"already done?"` predicate flipped **27 of 86 answers**. Across set-filter checks,
dev-fitted thresholds ranged from **`0.19` to `0.99`** across questions and models, and rewording a
single question flipped dozens of binary decisions even while **ranking AUROC stayed `≥ 0.998`**:

```mermaid
xychart-beta
    title "Answers Flipped by One Question Rewording (While Ranking AUROC Stayed >= 0.998)"
    x-axis ["Clef", "Jev 1.14", "Clef Flash", "Laya (Local)"]
    y-axis "Flipped Binary Decisions" 0 --> 60
    bar [9, 26, 37, 54]
```

*(Note: local checkpoint Laya matched hosted models on plain factual questions but dropped on
judgment and required temperature recalibration.)* Any middleware wired to a hard probability cut
inherits that brittleness; handing the ranked top-N to the agent avoids it completely.

### Trap 2: A `200 OK` gateway does not prove your multimodal payload arrived
In the image-selection experiment, I sent images in the vendor's native format (top-level `assets`
map + opt-in header) through an OpenRouter gateway that forwarded only `state` and `questions`.
**Every call returned `HTTP 200` with a usage receipt** (including malformed images, unreferenced
images, and missing headers) while the model answered `"first"` `106/106` times. The cheapest sanity
check is comparing `input_tokens` with and without the attachment: they were identical.

---

## 5. Practitioner rules for placing decision models

1. **Give the decision model to the agent as a visible tool, not as fixed middleware in its path.**
   If the agent cannot decide when to ask, the decision model is making context-blind calls for it.
2. **Return ranked probabilities, never a silent cut-off.** Rankings survive rewording (`AUROC ≥
   0.998`); hard thresholds do not.
3. **Never deploy a learned router when a keyword rule or single default covers production traffic.**
4. **Always run a token-count blind control on new gateway fields** (especially images and
   attachments) so a silent `200 OK` drop never wastes an eval.
5. **Wire verifier signals into an actor, or delete the verifier.** Unread dashboard flags and
   duplicate-work guards around split agents are maintenance debt, not safety.
6. **If you build an output checker, pass every tool read the writer saw and filter out non-claims.**

---

## Related work

- **Decision-model placement & harnesses:** Pernelle, *"Jev in Production: What Worked, What We
  Rolled Back"*, 2026 (https://audiala.com/blog/jev-in-production/; nearest parallel: router rolled
  back after `27/28` offline, per-candidate retrieval scorer kept); Runkle & Lovell (LangChain),
  *"Building a Harness with Jev"*, 2026 (https://www.langchain.com/blog/building-a-harness-with-jev);
  Zhu et al., *JevAgentHarness*, 2026 (https://arxiv.org/abs/2610.21412; uncalibrated delegation
  cost 19 points); Schluntz & Zhang (Anthropic), 2024
  (https://www.anthropic.com/engineering/building-effective-agents).
- **Routing & priority baselines:** Ong et al., *RouteLLM*, 2024 (https://arxiv.org/abs/2406.18665);
  Li et al., *LLMRouterBench*, 2026 (https://arxiv.org/abs/2601.07206); Li, *"When Simple kNN Beats
  Complex Learned Routers"*, 2025 (https://arxiv.org/abs/2505.12601); Aberdeen et al., *"Gmail
  Priority Inbox"*, 2010 (https://research.google/pubs/the-learning-behind-gmail-priority-inbox/;
  metadata + linear model beating text/zero-shot).
- **Claim checking, trajectory review & wording sensitivity:** Tang et al., *MiniCheck*, EMNLP 2024
  (https://arxiv.org/abs/2404.10774); Yin et al., *ContextCheck*, ACL 2026
  (https://aclanthology.org/2026.findings-acl.658/); Onweller et al., *"Cited but Not Verified"*,
  2026 (https://arxiv.org/abs/2605.06635); Frank (Vals AI), 2026
  (https://vals.ai/blogs/independent-evaluation-of-jev); George et al., *"Unsupervised Cycle
  Detection"*, 2025 (https://arxiv.org/abs/2511.10650); Sclar et al., ICLR 2024
  (https://arxiv.org/abs/2310.11324); Zheng et al., ICLR 2024 (https://arxiv.org/abs/2309.03882);
  Rafe & Das, 2026 (https://arxiv.org/abs/2610.00346).
- **Silent gateway drops:** `keltokhy/jevkit-core` PR #24 (https://github.com/keltokhy/jevkit-core/pull/24);
  Chen et al., *"Are We on the Right Way for Evaluating Large Vision-Language Models?"*, 2024
  (https://arxiv.org/abs/2403.20330; always run the blind control).
