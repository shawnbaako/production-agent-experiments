# 03 · Nine Placements for a Decision Model, One That Survived

*Why offline accuracy did not decide what stayed in production: every fixed router, middleware
guard, output checker, and post-run reviewer was deleted within days, and only a visible tool in
the agent's hands survived.*

---

Small "System One" decision models (models like Jev or Clef that answer a typed question—yes/no,
choice, or score—with a calibrated probability for a fraction of a cent) invite teams to wire them
everywhere: routing prompts before the agent runs, guarding tool calls, checking every sentence of
output, and reviewing finished trajectories.

We tested **nine placements** in a production assistant (DeepSeek V4.1 Flash + TypeSafe Jev
1.13/1.14 via OpenRouter). **Four measured well offline and shipped in a single day; three of those
four were deleted within eight days.** Offline accuracy did not decide a single outcome—**placement**
did: who decided to invoke the model, what context it saw, and who acted on its answer.

The one placement that survived—a **set-filter tool**—is the only one the agent chooses to call
itself, writing its own question and reading back a ranked list rather than obeying a silent cut-off.
(The routing cases are reproducible in [`routing/`](routing/), and our pinned-public-data benchmark
of a decision model as an agent search reranker lives in
[study 08](../08-search-ranking-for-agents/).)

---

## 1. The nine placements and their fates

Experiments ran on 2026-10-18 with frozen question wordings, dev-split thresholds, and held-out
evaluation (`~$6.30` total spend, `< $1` on Jev; reference labels authored by Claude with a 24-label
spot audit finding zero disagreement):

| Placement | Role in architecture | Held-out measurement | Production fate |
|---|---|---|---|
| **Set filter** (one yes/no question per item over a large set) | **Visible tool the agent chooses to call** | `25/26` planted items in top 10 (vs. `14` keyword) | **Kept** (still in production on Jev 1.14) |
| Pick subject record before agent runs | Fixed pre-agent step | Accuracy never recorded | **Removed after 9 days** (16 patch commits) |
| Route delegated task to a model profile | Fixed pre-subtask router | `85` cases: `91.8%` (v1) / `100%` (v2); keyword rule `97.6%` | **Removed** — picked default `9/9` times in prod |
| Check every sentence of agent output against cited sources | Fixed post-write checker | `36` outputs / `941` sentences: P `0.87`, R `0.81`; `46/49` planted errors caught | **Shipped Oct 19 → deleted Oct 20** |
| `"Has this already been done?"` | Fixed annotation inside 3 tools | `86` items: `51/65` repeats caught (vs. `15` exact-ID rule) | **Shipped Oct 19 → deleted Oct 20** |
| Review each finished run | Fixed post-run evaluator | `120` runs: repeat P `0.92` / R `0.95`; no-result P `0.86` / R `0.86` | **Shipped Oct 19 → deleted Oct 27** |
| Tag every arriving event | Fixed event annotation | `"Asks for something"`: AUROC `0.73`, P `0.08`; action prediction AUROC `0.42–0.64` | Never shipped |
| Predict what a user acts on | Trained side-layer | `209` labels: AUROC `0.97` from item type alone vs. `0.67` zero-shot decision model | Dropped |
| Pick between two generated images | Fixed output picker | `53` pairs: answered `"first"` `106/106` times | Dropped (gateway silently dropped image payload) |

---

## 2. Why the high-scoring placements still got deleted

Every placement that scored well offline and died in production failed for an architectural reason,
not a modeling one:

- **The output checker (deleted in 24 hours):** In production it flagged ~25% of every draft. Our
  own evaluation showed why: in real research dossiers, **59% of sentences** were unsupported by the
  *cited* sources given to the checker, and **46% of all sentences** were true facts pulled from
  *other* tools the agent had read (CRM records, earlier threads, HTTP error responses). Checking
  cited sources alone verified the wrong evidence set beside a human approval step that didn't move.
  (Giving a checker everything the agent read eliminates that mismatch, though two snags remain:
  non-claims like greetings and offers still trigger false flags unless filtered first, and
  short-window local checkpoints truncate full traces.)
- **The `"already done?"` tool guard (deleted in 24 hours):** It found 3× more repeats than exact-ID
  matching, over-flagged, and was one of four repeat guards stacked on the exact same symptom—separate
  background agents running without seeing each other's pending work. Consolidating into one agent
  removed the root cause ([study 02](../02-one-agent-loop/)).
- **The post-run reviewer (deleted after 8 days):** Reviewed 27 production runs and flagged 4 cleanly—
  onto an operations page nobody acted on. A flag that neither feeds back into the next run nor
  reaches a decision-maker is pure waste.
- **The model router (removed immediately):** Accurate offline and irrelevant in production. Only
  two profiles were eligible for tool-using subtasks, so the router chose the default `9/9` times.
  Even with all four profiles offered ([`routing/`](routing/)), a free keyword rule hit `93.4–97.4%`
  vs. `98.7–100%` for tuned Jev/Clef prompts.

---

## 3. Why the one survivor worked—and its one hidden condition

| Placement | Who acts on the score | Fate |
|---|---|---|
| Before the agent | Fixed code, before the agent sees the task | Removed twice |
| On the agent's draft | Human reviewer, as extra noise beside existing review | Removed |
| Inside tool results | Agent, whether or not it asked | Removed |
| After the run | Nobody | Removed |
| **As a visible agent tool** | **The agent, when the task warrants scanning a set** | **Kept** |

With the set filter in its visible tool list, the agent wrote its own yes/no question (often better
than our hand-written templates), skipped the tool when a narrow client filter sufficed, and read
the top of the ranked list itself—nothing downstream acted blindly on raw probabilities.

**The visibility condition:** In a scratch-mailbox test (`n=1` trial per arm, DeepSeek V4.1 Flash),
the agent invoked the set filter on **`3/3` mailbox-wide requests** when listed directly—finding
**`30/30`** planted items (adding `~$0.03` per 1,500 threads while cutting main-agent spend
`15–46%`)—and invoked it **`0/12` times** when hidden behind tool search (`22/30` found, matching
`23/30` with the tool absent).

---

## 4. Two operational traps from the dropped experiments

### Trap 1: A `200 OK` gateway does not prove your multimodal input arrived
In the image-selection experiment, we sent images in the vendor's native format (top-level `assets`
map + opt-in header) through an OpenRouter gateway that forwarded only `state` and `questions`.
**Every call returned `HTTP 200` with a usage receipt**—including malformed images, unreferenced
images, and missing headers—while the model answered `"first"` `106/106` times. The cheapest sanity
check is comparing `input_tokens` with and without the attachment: they were identical.

### Trap 2: A strong ranking does not imply a stable cut-off threshold
Rewording the `"already done?"` predicate flipped **27 of 86 answers**. Across our set-filter
checks, dev-fitted thresholds ranged from **`0.19` to `0.99`** across questions and models, and
rewording a single question flipped **`9` answers on Clef, `26` on Jev 1.14, `37` on Clef Flash, and
`54` on the open local checkpoint Laya** (which matched hosted models on plain factual questions but
dropped on judgment and needed temperature recalibration)—even while **ranking AUROC stayed
`≥ 0.998`**. Any pipeline wired to a hard probability cut inherits that fragility; handing the ranked
top-N to the agent does not.

---

## 5. Practitioner rules for placing decision models

1. **Give the decision model to the agent as a visible tool, not as fixed middleware in its path.**
   If the agent can't choose when to ask, the decision model is making context-blind calls for it.
2. **Return ranked probabilities, never a silent cut-off.** Rankings survive rewording; thresholds
   do not.
3. **Never route with a model when a keyword rule or single default covers production traffic.**
4. **Always run a token-count blind control on new gateway fields** (especially images/attachments)
   so a silent `200 OK` drop never wastes an eval.
5. **Feed verifier signals into an actor—or delete the verifier.** Unread dashboard flags and
   duplicate-work guards around split agents are maintenance debt, not safety.
6. **If you build an output checker, pass the full evidence the writer read and skip non-claims.**

---

## Related work

- **Decision-model placement & harnesses:** Pernelle, *"Jev in Production: What Worked, What We
  Rolled Back"*, 2026 (https://audiala.com/blog/jev-in-production/ — nearest parallel: router rolled
  back after `27/28` offline, per-candidate retrieval scorer kept); Runkle & Lovell (LangChain),
  *"Building a Harness with Jev"*, 2026 (https://www.langchain.com/blog/building-a-harness-with-jev);
  Zhu et al., *JevAgentHarness*, 2026 (https://arxiv.org/abs/2610.21412 — uncalibrated delegation
  cost 19 points); Schluntz & Zhang (Anthropic), 2024
  (https://www.anthropic.com/engineering/building-effective-agents).
- **Routing & priority baselines:** Ong et al., *RouteLLM*, 2024 (https://arxiv.org/abs/2406.18665);
  Li et al., *LLMRouterBench*, 2026 (https://arxiv.org/abs/2601.07206); Li, *"When Simple kNN Beats
  Complex Learned Routers"*, 2025 (https://arxiv.org/abs/2505.12601); Aberdeen et al., *"Gmail
  Priority Inbox"*, 2010 (https://research.google/pubs/the-learning-behind-gmail-priority-inbox/ —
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
  (https://arxiv.org/abs/2403.20330 — always run the blind control).
