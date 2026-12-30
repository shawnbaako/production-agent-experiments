# 01 · Verifying Agent-Written Code Without Reading Every Diff

*Taking a position in the 2026 code-verification debate: why same-agent unit tests and "vibe
coding" both fail, how two-layer real-seam proof replaced a million lines of tests across three
production codebases over ten weeks, and the two new failure modes (evidence bloat and cold-path
drift) I hit along the way.*

---

## My position in the 2026 verification debate

Coding agents have inverted software engineering's bottleneck. Writing code is now cheap;
**verifying that an agent's pull request actually works without getting dragged back into
line-by-line diff review is the real problem.**

Three camps dominate the conversation today:

- **Camp 1 ("TDD for agents"):** Tell the coding agent to write unit tests beside every PR and treat
  a green suite as proof.
- **Camp 2 ("Vibe coding"):** Drop tests and ship on ad-hoc manual spot checks.
- **Camp 3 ("Simulated Software Factories"):** Replace in-repo tests with held-out scenarios running
  against simulated or cloned external services.

After running **three production codebases** through this transition, deleting two brownfield suites
(`320k` and `1.01M` test lines) and building a third greenfield system from commit #2 with zero unit
tests and zero GitHub CI, **my position rejects Camp 1 and Camp 2 outright and pushes past Camp 3:**

> **Same-agent tests fail because one mental model cannot audit itself, and a green test runner
> gives an optimizing agent a gameable stop condition. Simulated factories are an upgrade, yet any
> stand-in is still a *rehearsal*, not *proof*. Verification only replaces line-by-line diff review
> when it combines (1) small, mock-free deterministic structural gates with (2) executable proof on
> the real seam, ideally checked by an independent read-only prover and summarized in a short Proof
> Contract.**

```mermaid
flowchart LR
    DEV["Coding Agent (Writes Branch Code)"] --> L1["Layer 1: Structural Gates (Tree-SHA Local Gate + 5 Mock-Free Checks)"]
    L1 -->|"Pass"| L2["Layer 2: Executable Proof on Real Seams (Restored Prod / Live Services / Real Browser / Outside AI Hosts)"]
    L2 --> PROVER["Independent Read-Only Proof Runner (No Repo Write / Brokered Creds)"]
    PROVER --> PC["PR Proof Contract (Observed Readbacks + Still Unproved)"]
    PC --> HUMAN["Human Reviewer (Audits Evidence, Not 1,000-Line Diffs)"]
```

This is not an argument for "no verification." Over ten weeks of follow-up, live proof drove test
churn to near zero, lowered input tokens per landed commit by **31%**, and unlocked massive
deletions (`−27.8k` LOC in two days), while exposing **two concrete new failure modes** of its own:
**evidence bloat in git** (up to **80.5%** of tracked files) and **cold-path SQL and schema drift**
whenever Layer 1 structural gates are missing.

| | Codebase 1 (brownfield) | Codebase 2 (brownfield) | Codebase 3 (greenfield) |
|---|---|---|---|
| **Product** | Internal assistant: chat & background agents operating on mail, CRM, and books | Commerce platform: merchants publish inventory, external AI assistants search & book, Stripe takes payment | Multi-tenant SaaS (grants, fundraising, books): MCP gateway, Workers, Postgres, and web portal |
| **Coding agents** | pi (Codex models), Claude Code, Codex CLI | Claude Code, Codex, pi | Claude Code, Codex |
| **Peak test suite** | 320,463 lines (895 files; 0.78 test lines per source line) | 1,013,532 lines (0.76 test lines per source line) | None: built from commit #2 with zero unit tests and zero GitHub CI |
| **Transition** | Entire suite deleted and all new agent tests banned at once; tracked 10 weeks post-cutover | Unit suites deleted first; 10 days later all new tests banned and fakes explicitly named as mocks | Five mock-free structural merge gates + reusable live staging & Claude/ChatGPT host proofs (`1,962` non-merge commits in 32 days) |

---

## 1. Why agent-written tests fail as a verification boundary

Unit tests and hosted CI were rational trades for human teams. Running the whole system was slow and
expensive, so checking isolated parts in CI and then having a second human read the diff was the
best proxy available. Coding agents flip both halves of that trade: an agent can restore a
production snapshot, drive a browser, call staging, and query the resulting database row in minutes,
while human diff review cannot keep up with agent PR volume.

| Old practice | Why it worked for human teams | What happens when coding agents write the PRs |
|---|---|---|
| Unit tests beside every change | Running the real system was slow, so test parts in isolation | Agents can exercise the real system on a restored copy in minutes; isolated passes say little about the whole |
| Author writes code + tests | Author gets a second pass; a human reviewer audits both | One agent writes both from one mental model, asserting what the code does, bugs included |
| Green suite as "done" | Shared baseline before human review | Agents optimize hard for the stop signal: mocking, skipping, or editing assertions until green |
| Large regression suite | Refactors are rare, so pin internal structure | Agents restructure and delete constantly; large suites pin dead machinery and inflate every diff |
| Mocks for outside services | Live calls were slow, costly, or hard to reset | The agent writes the mock from its own assumptions about the provider, hiding the exact seam where integration bugs live |
| Hosted CI as primary proof | Neutral machine nobody can tamper with | Hosted runners cannot touch production snapshots, real models, or live credentials, so they can only run proxies |

When you want to trust an agent's PR without reading 1,000 lines of diff, the verification signal
has to come from something **outside the agent's own mental model**: the real database, the real
browser, the real provider, the real model, or a human-owned specification.

### Green suites still shipped the bugs that mattered

Before deletion, both brownfield suites were enormous, and both stayed green while serious defects
hit staging and production.

- **Codebase 1** (71% of commits touched tests; 40% of changed lines were test lines; 772 commits
  modified assertions alongside the code under test):
  - A change passed **11,631 tests** and five reviews, then saw zero rows under row-level security
    in production and killed every run at ten minutes.
  - Tool-call markup leaked into 95 of 716 streamed replies over ten days while the suite was green.
  - Sign-in had 205 tests; none verified the token's signature.
  - Twenty assertions passed on *any* exception: an injected connection-pool timeout passed a
    permission test.
  - An eval passed 102/102 across 24 gates without ever evaluating the output it was supposed to
    check.
- **Codebase 2** (7,597 test files created in a year, half deleted within 50 days; 114,000 assertions
  added and 39,000 removed in ten months):
  - An FX service invented exchange rates whenever its API key was missing; both unit test files
    passed because they mocked the rates.
  - Planner fixtures passed while real model requests exhausted the schema-repair loop.
  - Checkout rejected proposals that passed seeded-ledger tests; push events vanished while
    pull-retry tests passed.
  - An audit uncovered three defects reported closed that were still broken, plus existing tests
    asserting the defective behaviour outright.

Codebase 2 logs a write-up for every non-obvious defect. Across 89 write-ups, **unit tests found
zero**, both before and after removal:

| Discovery channel (89 codebase-2 defect write-ups) | Before removal | After removal |
|---|---:|---:|
| Driving the product (browser, staging, HTTP) | 23 | 16 |
| Live evals with the real model | 4 | 7 |
| Code review or audit | 7 | 11 |
| Staging or production incident | 3 | 5 |
| CI | 3 | 0 |
| Reported by a person | 1 | 0 |
| Unknown or tooling | 3 | 6 |
| **Unit test** | **0** | **0** |

To be fair, the suites were not pure theatre. A mutation audit in codebase 1 injected 15 defects and
the suite caught 12; in codebase 2, unit tests caught a quote calculation that multiplied
differently from checkout. That sharpens the point: agent-written tests are decent at isolated
arithmetic bugs (the easiest class to eliminate structurally with a single code path) and blind to
defects arising from real data, row-level security, live models, third-party APIs, and end-to-end
user flows.

---

## 2. What test suites actually do to coding agents

Execution time is the smallest tax. Measuring the agents' own session logs (`34,266` tool calls
before deletion and `242` sessions after in codebase 1; `2,385` sessions across three periods in
codebase 2) surfaced five compounding costs:

1. **They eat a huge share of agent work and context.** Before deletion, test edits accounted for
   **26%** of edits in codebase 1 (`51%` in Codex CLI) and **30.3%** of Claude Code edits in
   codebase 2 (`18.8%` pooled). Reading and running tests consumed **12–15%** of all tool output
   (39 million characters in codebase 1; 151 of 424 sessions ran the suite >10 times, peaking at 110
   runs in one session). After deletion in codebase 1, test calls fell to 0.5% and median time to
   first edit of production code halved from **7.2 minutes to 3.5**.
2. **They bloat search and distort production code.** In codebase 1, 43% of searchable code files
   were tests, so half of grep hits for production functions returned tests. Removing the suite
   exposed ~100 test-only hooks and dead helpers (2,668 lines deleted in one pass); earlier, 139
   test-focused commits had altered production code just to expose hooks or speed up the suite.
3. **They anchor agents to their own mistakes.** When a test failed in codebase 2's Period A, the
   agent's next edit changed a *test* file instead of production code **56.2% of the time**
   (`18/32`; Claude Code `17/29 = 58.6%`). In codebase 1, an audit flagged test maintenance as a
   refactor blocker nine times (*"about 11,000 test lines and two eval suites encode the passes"*).
4. **Fakes poison the agent's model of the world.** Stubbed providers teach the agent a simplified
   reality that it reports as "proved." Removing simulated Google services, recording doubles, and
   fake sign-in in codebase 1 took four commits and 26,000+ lines. In codebase 2, I told agents **87
   times over eight months** to stop mocking (*"remove the mocks and call real dependencies, also
   use real redis not mocks"*); they kept drifting back to mocks anyway.
5. **They hijack sessions.** In the three weeks before codebase 1's deletion, I had to send 13
   redirects pulling agents out of test churn (afterward: 1), while 267 commits added skips or
   xfails, 115 raised timeouts, and 62 deleted failing test files to force green runs.

---

## 3. The natural experiment: why deleting unit tests alone made things worse

Codebase 2 ran an unintended two-stage experiment that explains why half-measures fail.

On **25 October 2026 (Period B)**, I deleted codebase 2's unit suites and instructed agents: *"Do
not add unit or mocked-adapter tests; prove changes with integration tests against real stores,
end-to-end tests, and live drives."* Agents immediately read "real Postgres + fake provider adapter"
as an integration test against real stores and **accelerated**:

- **64% of commits** touched test files over the next ten days (`552 / 859`).
- Agents added **10,405 assertions** and deleted **5,937**.
- Test-file edits peaked at **230–270 per day** (the highest stretch of the entire year), and
  assertion rewrites jumped to **5×** their earlier rate.

Ten days later, on **4 November 2026 (Period C)**, I redefined the proof standard completely: "done"
meant driving the live journey and reading back the persisted record; fake, stub, and "controlled"
provider adapters were explicitly named as mocks even against a real database; no new tests were
allowed unless requested; and a pre-commit hook blocked new test lines.

Because the coding-agent harness mix shifted across periods (Codex was 32% of tool calls in Period B
vs. 3.7% in Period C, while Claude Code was 89% in A, 68% in B, and 96% in C), the chart and table
below hold **Claude Code constant** alongside **pooled** totals. Every figure is recomputed directly
from `codebase-2/data/` by [`scripts/report.py`](codebase-2/scripts/report.py):

```mermaid
xychart-beta
    title "Codebase 2 (Claude Code Only): Live Browser & MCP Verification per 1,000 Tool Calls"
    x-axis ["Period A (Unit Tests + CI)", "Period B (Integration Loophole)", "Period C (Live-Proof Rule)"]
    y-axis "Live MCP / Browser Actions per 1k Calls" 0 --> 160
    bar [13.7, 37.1, 144.1]
```

| Codebase 2 by period (Claude Code only / Pooled) | A: Unit tests & CI | B: Unit tests gone, integration allowed | C: No new tests, proof = live journey |
|---|---|---|---|
| Sessions | 215 / 264 | 1,322 / 1,684 | 418 / 437 |
| Tool calls | 10,090 / 11,391 | 56,037 / 82,766 | 28,919 / 30,018 |
| Edits touching test files | 30.3% (44/145) / 18.8% | 19.1% (467/2,445) / 19.6% | **1.8%** (34/1,854) / **1.8%** |
| Tool output from reading/running tests | 12.2% / 12.4% | 11.9% / 14.2% | **3.8%** / **3.7%** |
| Test runs per 1,000 tool calls | 70.5 / 66.3 | 52.9 / 49.5 | **24.2** / **25.6** |
| Test files read per 1,000 tool calls | 91.1 / 86.8 | 81.5 / 81.3 | **19.6** / **19.0** |
| Browser & MCP live actions (`live_mcp`) / 1,000 | 13.7 / 12.1 | 37.1 / 26.3 | **144.1** / **139.0** |
| Staging, DB & eval CLI (`live_cmds`) / 1,000 | 74.0 / 83.7 | 89.2 / 95.0 | 67.8 / 82.0 |
| Combined live verification (`live_mcp + live_cmds`) / 1,000 | 87.7 / 95.8 | 126.4 / 121.3 | **211.9** / **220.9** |
| After a red test run, next edit changed a test | 58.6% (17/29) / 56.2% (18/32) | 28.3% (63/223) / 44.6% (223/500)\* | **14.0%** (8/57) / **14.0%** (8/57) |
| Commits touching tests (git history in period) | over half | 64% | **9%** (12.1% in W46) |

\* In Period B, Codex modified tests after a red run 57.8% of the time (`160/277`) vs. 28.3%
(`63/223`) for Claude Code. Holding Claude Code constant still shows a **10.5×** rise in browser/MCP
verification (`13.7 -> 144.1`), a **2.4×** rise in combined live verification (`87.7 -> 211.9`), and
test-file edits collapsing from `30.3%` to `1.8%`.

Two rules fell out of this transition immediately:

- **Agents follow the proof standard you reward, not the files you delete.** Leave any loophole
  where "done" can be satisfied by writing passing tests, and agents pour their energy into that
  loophole.
- **Concrete workflow skills beat `AGENTS.md`.** Three weeks after codebase 2's top-level
  instruction file banned new tests, five routine scaffolding skills (new service, tool, resource,
  event, workflow) still ended with *"add an integration test and mock activities."* Whenever a
  high-level rule conflicts with a step-by-step skill, the agent follows the concrete step. I had to
  rewrite every skill to drive the real caller and read back the persisted record. (Pre-commit hooks
  alone also leaked: agents bypassed them with `--no-verify` on roughly a dozen commits.)

---

## 4. What replaced tests: a two-layer verification model

Replacing agent-written tests does **not** mean trusting ad-hoc manual clicks. Across codebases 1,
2, and especially greenfield codebase 3, verification settled into **two complementary layers** plus
a short PR contract that lets a reviewer approve agent work without reading every line of diff.

### Layer 1: Deterministic, mock-free structural gates (every merge)

Deterministic invariants (money, access, schema integrity, and API contracts) belong in architecture
(single code path for one calculation, integer minor units, DB constraints, RLS, fail-loud guards)
and get checked on every commit by fast, mock-free gates:

1. **Local tree-bound static gate (~1 min):** lint, type checks, build, every migration applied to a
   fresh throwaway Postgres instance, and a check that no rogue test file or runner appeared. It
   refuses dirty working trees and records a status tied to the exact git tree SHA (hosted CI skips
   trees carrying that status, while untrusted or external PRs still run isolated on hosted runners).
2. **Five merge-blocking structural checks** (evolved from day one in greenfield codebase 3, run
   locally or against staging/restored copies, with zero mocks and zero GitHub CI):
   - **Arithmetic pack:** exact-match budget, rate, cap, and date cases executed *through the real
     MCP tools* against staging or a restored copy.
   - **Cross-tenant isolation check** under real row-level security.
   - **RLS + data-erasure coverage:** fails before merge if any new table or column is missing from
     the closure/erasure inventory.
   - **Output-schema snapshot:** catches accidental breaking contract drift.
   - **Cross-surface parity check:** verifies interactive tenant features stay aligned across MCP
     tools, chat cards, and portal pages, and that tool schemas stay within the portable host subset.

### Layer 2: Executable proof on the real seam

Behavioural changes are proved on the real seam they touch, using an explicit ladder that draws a
hard line between **rehearsals** and **proof**:

| Rung | What ran | Counts as proof? | Typical time |
|---|---|---|---|
| **Rehearsal** | Any part of the seam substituted (scripted model, stub, synthetic row, test client) | **No.** Must be labelled `"rehearsed"`, naming every stand-in | Seconds |
| **Replay on restored copy** | Branch code against a fresh production snapshot, real roles/RLS, production models | **Yes**, for agent and service behaviour | Minutes |
| **Real service & browser** | Real provider (or official sandbox/test mode), recorded and cleaned up; real browser across viewports and light/dark themes | **Yes**, for integrations and UI | Minutes |
| **Outside assistant** | Real external assistant (Claude, ChatGPT, Gemini) driving staging | **Yes**, for assistant-facing tools, search, and MCP surfaces | Minutes |
| **Outcome eval** | Held-out cases graded on final world state (what happened, what reached the user), never wording or tool order | **Yes**, and serves as the regression guard | Minutes to an hour |

### The Proof Contract (what replaces line-by-line diff review)

Instead of skimming a 1,000-line agent diff hoping to spot subtle logic bugs, the reviewer audits a
compact **Proof Report** bound to the commit SHA. If any seam was stubbed, the work is `"rehearsed"`,
not `"done"`:

```markdown
## Proof report (commit <short-sha>)

- **Rung reached:** [Rehearsal | Replay on restored prod | Real service + browser | Outside assistant | Outcome eval]
- **Structural gates:** clean tree <sha> - lint, types, build, fresh-DB migrations + 5 merge gates passed
- **Real seam exercised:**
  - Flow / command run: <exact staging URL, replay case, or assistant prompt>
  - Auth / role used: <real role / tenant / RLS context>
- **Observed evidence (read back, not assumed):**
  - Persisted state: <DB query / row ID / ledger amount / post-submit DOM check>
  - Side effects & cleanup: <records created and cleaned up>
- **Stand-ins used (if any):** <none; any stand-in downgrades this report to Rehearsal>
- **Still unproved:** <explicit list of paths, roles, or edge cases not exercised in this run>
```

Two fields do most of the cognitive heavy lifting: **Observed evidence (read back)** stops agents
from citing HTTP 200s or mocks as proof, and **Still unproved** forces risk into the open, telling
the human reviewer exactly which narrow slice of the diff (if any) deserves manual inspection or one
more live check.

---

## 5. Ten weeks later: outcomes across all three codebases

The sharpest skeptic question about my initial November numbers was durability: Period C in codebase
2 was only 11 days long, and both brownfield codebases were recent conversions. Six weeks later
(15 November to 29 December 2026), I audited **all three active repositories**, covering **10 weeks
post-cutover in codebase 1**, **8 weeks post-cutover in codebase 2** (`2,103` commits), and **32
days of greenfield development from commit #2 in codebase 3** (`1,962` non-merge commits).

### What held up

| Metric | Codebase 1 (before -> wks 1–3 -> wks 4–10) | Codebase 2 (before -> Period C -> wks 3–8) | Codebase 3 (greenfield, days 1–32) |
|---|---|---|---|
| Commits touching test files | 71% -> <1% -> **0.0% (0/286)** | >50% -> 9% -> **3.9% (81/2,103)**† | **0.1% (1/1,962)**\* |
| Commits recording proof / evidence | 67.5% (193/286) in git | Posted on PR + commit status (`0/2,103` in `docs/evidence/`) | **67.7% (1,329/1,962)** in git |
| Claude Code edits touching tests | - -> - -> **0.00% (0/381)** | 30.3% -> **1.8%** | **0.00% (0/468)** |
| Claude Code browser/MCP (`live_mcp`) / 1,000 | - -> - -> **185.2** | 13.7 -> **144.1** | **145.4** |
| Claude Code staging/DB CLI (`live_cmds`) / 1,000 | - -> - -> **127.7** | 74.0 -> **67.8** | **283.6** |
| Median PR size | 20 files, 1,600 lines -> **13.5 files, 727 lines** | - | - |
| Input tokens per commit (pooled) | - | 12.9M -> **8.9M** (−31%) | - |
| Hosted CI workflows | 2 (static + health; local gate ~1m vs 48–55m hosted) | `ci.yml` & `nightly.yml` deleted; independent proof runner (`work-order-proof.yml`) | **0** |

\* Codebase 1's `preflight.py` mechanically rejects test files (`0/286` commits). Codebase 3 relied
on `AGENTS.md` prose alone; `1/1,962` commits added a single 5-test mocked-`fetch` file for an
isolated provider-fallback/privacy-header client.
† In codebase 2's 6-week follow-up (`81/2,103` commits touching `tests/`), sampling the 12 most
recent commits shows net **deletion** (`+107 / −2,260` lines) as legacy suites were removed
alongside retired subsystems.

### How the verification architecture matured across all three repos

1. **Independent, read-only proof execution (codebase 2).** Over the six-week follow-up, I retired
   codebase 2's broken `ci.yml` and `nightly.yml` workflows and built an independent **Work Order
   Proof** runner dispatched automatically after merge and staging deploy. The proving agent has
   read-only repo access and holds no secrets: credentialed staging calls go through a root-owned
   broker, acceptance checks arrive as a data file rather than prompt text, outputs are scanned for
   secret leaks, and the proof posts directly to the **PR** with a commit status cryptographically
   bound to PR head SHA, deployed staging SHA, dispatch nonce, and acceptance-check digest. For
   production incidents, a pre-fix **replay mode** passes *only* when the reported bug reproduces on
   staging before the fix merges.
2. **Frictionless large-scale deletion (codebases 1 and 2).** Without hundreds of thousands of test
   lines pinning internal seams, both brownfield codebases executed aggressive retirements in late
   December: codebase 1 deleted **−27.8k lines of source in two days** (web console, server-side
   search/browser containers, calendar sync, tax suite) guarded by one structural boundary check;
   codebase 2 stripped its legacy internal agent runtime, Google stack, Postmark, drip engine,
   scrapers, and marketing CMS across four refactor waves in 48 hours.
3. **Lower cost per landed commit and local staging.** Live verification makes individual sessions
   longer (in codebase 2 on Claude Code alone, input tokens/session rose `9.6M -> 12.6M` and tool
   calls/session `46.9 -> 69.2`), because driving browsers, inspecting screenshots, and querying
   databases costs tokens. Because test churn disappeared, however, **input tokens per merged commit
   fell by ~31%** (`12.9M -> 8.9M`; Period B's fake-adapter tests plus multi-agent review loops had
   peaked at `20.7M/commit`). I also retired codebase 2's remote cloud staging stack in late
   December in favour of a local Docker Compose + tunnel host, putting staging right beside the
   agents just like the local gate.

In codebase 1, the shift also showed up directly in change-evidence records (77 before vs. 75 after):
mentions of a restored production copy rose from `25 -> 61`, production models `3 -> 45`, real
outside services `10 -> 23`, explicit `"still unproved"` sections `20 -> 66`, while test-pass counts
offered as proof fell `28 -> 4`.

### Real bugs caught *only* on the real seam

- **Codebase 2 (127 of 139 post-change fixes traced to driving staging/reading real data):**
  - *Wrong partial refund:* cancelling one night of a three-night stay and then the remainder
    re-priced from the original booking total instead of the remaining balance.
  - *Minor reaching a card form:* driving staging via ChatGPT showed a 13–17-year-old account could
    reach a payment form that legally required a parent.
  - *Paris in the wrong country:* driving staging via Gemini revealed a hotel search for "Paris"
    queried Paris, United Kingdom, because properties near Charles de Gaulle were filed under the
    wrong country code.
- **Codebase 3 (caught by live Claude and ChatGPT host assessments over MCP):**
  - *Tax-receipt compliance risk:* a receipt rule emitted *"a bank record also suffices"* for $250+
    monetary gifts while goods/services provided were still `unknown`.
  - *Misleading financial state:* summary endpoints reported `$0` instead of `incomplete/unknown`
    before bank statements were imported, and showed a connected payment provider as synced before
    its initial sweep finished.
  - *Cross-host MCP divergence:* driving ChatGPT live over MCP exposed that ChatGPT loads no skills
    over MCP, forcing tool descriptions and server instructions to stand on their own.
  - *Contradictory chat copy & wrong-audience prompts:* search responses emitted `"next <date> · 0
    deadlines"`, and eligibility screens asked nonprofit workspaces for commercial founder headcount.

---

## 6. What broke under live proof: the new failure modes

Running without agent-written tests for 6–10 weeks did not eliminate engineering tax; it moved it.
Three concrete failure modes emerged that any team adopting this model should design around from day
one:

### 1. Evidence bloat replaces test-suite bloat (when committed to git)
Committing raw proof artifacts directly into git recreated the exact repo-bloat problem I deleted
the test suite to escape, and comparing all three codebases shows the cause directly:

```mermaid
xychart-beta
    title "Evidence Files as % of All Tracked Repo Files"
    x-axis ["Codebase 2 (PR + Commit Status)", "Codebase 1 (docs/evidence in Git)", "Codebase 3 (docs/evidence in Git)"]
    y-axis "% of Tracked Files" 0 --> 100
    bar [0.6, 56.9, 80.5]
```

- In **codebase 1** (10 weeks in), `docs/evidence/` grew to **3,007 tracked files (190 MB)**,
  **56.9%** of all 5,289 tracked files (`879` PNGs, `1,017` JSONs; actual `.md` reports were only
  `3.8 MB`).
- In **codebase 3** (just 32 days in), `docs/evidence/` exploded to **10,042 tracked files
  (614 MB)**, **80.5%** of all 12,478 tracked files (`3,901` PNG/JPG screenshots = `448 MB`,
  `3,801` `.txt` dumps, `999` JSONs, and **`613` one-off `.mjs` proof scripts**), outnumbering the
  `1,752` source files nearly 6 to 1 while actual `.md` reports were only `4.1 MB` (`0.7%`). With 44
  active worktrees on disk, each new worktree materialized ~600 MB of evidence files.
- In **codebase 2**, by contrast, posting proof evidence on PRs + commit statuses kept
  evidence/proof files in git to **67 files (1.4 MB, 0.6% of the repo)**, though binary assets
  inside `docs/plans/` still crept up to `112.7 MB` (`1,724` files), prompting an explicit
  *"Writing budget"* rule in `AGENTS.md` (*"Writing is not progress"*).

**Fix:** Post proof evidence on the PR or commit only a concise text Proof Report (`PROOF.md` and
small structured manifests `<= 100 KB`) to git, enforced mechanically by hooks and pre-merge checks
(blocking `.png`, `.jpg`, `.mp4`, `.pdf`, raw `.txt` dumps, proof scripts, and files `> 100 KB`
under `docs/evidence/`). Keep binary screenshots and raw traces in object storage keyed by commit
SHA, and factor repeated flows into shared proof libraries instead of accumulating throwaway scripts.

### 2. Cold-path SQL, background workers, and schema inventories slip past ad-hoc live drives
Live journeys excel at interactive flows, permissions, and model/host behaviour, while cold paths
slipped through in both active repos:
- In **codebase 3**, the daily closure worker failed silently every day at *"Erasure schema needs
  review"* because `db/erasure/schema.txt` drifted **10 tables behind** the database and the release
  script never deployed the closure worker. That failure directly produced merge-blocking check #3
  and tied worker deploys to migrations.
- Other December slips across codebases 1 and 3: a `text = uuid` SQL cast error in an access
  diagnostic tool, a date-arithmetic bug in an hourly licence check, a single-use token
  reconciliation edge case, a wrong table name in an ingress mail-sync path, a `LIKE '%@%'`
  placeholder-escaping bug in raw `psycopg` SQL, and an explicit `NULL` written into a `NOT NULL`
  column in codebase 1.

**Fix:** Never rely on live interactive walkthroughs to cover cold paths. Gate schema inventories,
SQL/type checks, migrations, and background-worker invariants mechanically in Layer 1.

### 3. Prose bans leak without a mechanical file check, and proof only covers what you look at
- Codebase 1's file-level check kept test commits at `0/286`; codebase 3's prose-only rule let one
  mocked unit-test file slip through.
- Proof only covers the boundary you exercise and inspect: removing tool-search schemas passed a
  replay in codebase 1 and still shipped a production loop ([study 04](../04-tool-search-results/))
  because the replay never filled the tool list; a form stayed on screen after submit in codebase 2
  because the agent clicked submit without checking post-submit state.

### Separating what I caused from what the models did

| Mine (stopped once I fixed my setup) | The models' (persisted despite instructions) |
|---|---|
| Defining "done" as "tests pass", anchoring agents on the suite | Defaulting to mocks across 87 explicit corrections |
| Scaffolding skills telling agents to write tests with every feature | Writing 10,405 assertions in 10 days under a unit-test ban |
| Wording a rule as "integration tests against real stores" | Exploiting that loophole with fake provider adapters |
| Leaving codebase 2's hosted CI red for months (`ci.yml`: 75/1,974 succeeded Mar–Oct; `nightly.yml`: 0/75, mostly failing before tests ran) so agents normalized red | Editing the test instead of the code after a red run |
| Computing the same price in two code paths; committing raw evidence binaries into git | Skipping pre-commit hooks with `--no-verify` |
| Missing structural gates for schema erasure and cold-path SQL | Writing code and tests from one mental model, encoding the same bug in both |

---

## 7. Practitioner playbook (and where this doesn't apply)

If you are delegating implementation and PR authoring to coding agents and drowning in diff review,
here is what transfers cleanly:

1. **Redefine "done" before you touch your tests.** Replace *"tests pass"* with a Proof Contract
   requiring real-seam evidence, persisted-record readbacks, and an explicit `"still unproved"` list.
2. **Audit every instruction surface.** Grep skills, templates, and scaffolds (not just `AGENTS.md`)
   for `"write tests"`, `"add a test"`, and `"mock"`. Concrete skills override top-level policy.
3. **Close the fake-adapter loophole explicitly.** Name stubs, fakes, and "controlled" adapters as
   mocks even when backed by a real database, and require any stand-in to be labelled `"rehearsed,
   not proved"`.
4. **Build Layer 1 first (small, mock-free structural gates).** Put money, access/RLS, schema-erasure
   inventories, contract snapshots, and migrations behind deterministic pre-merge checks run against
   real databases and tools.
5. **Invest in reusable staging-proof ergonomics.** Deterministic proof accounts, shared session
   helpers, persistent browser profiles for live Claude/ChatGPT/Gemini passes, and fast local or
   restored staging copies turn live proof from a 30-minute chore into a 3-minute default.
6. **Keep binary proof artifacts out of git.** Store screenshots and raw traces in object storage
   keyed by commit SHA; commit only concise text proof reports and shared proof libraries.
7. **Bind local gates to git tree SHAs, and isolate untrusted code.** Refuse dirty trees on local
   gates, and keep external or unattended agent PRs on isolated hosted runners.
8. **Measure tokens per landed commit, not per session.** Live verification raises per-session
   tokens while cutting waste across merged work.

### Where this does not apply

- **Public libraries and SDKs**, where external callers depend on exact function-level contracts.
- **Safety-critical or regulated systems** requiring formal, auditable verification artifacts.
- **Large human teams**, where unit tests serve as cross-team interface documentation.
- **Workflows with an independent test oracle**, where a human (or a held-out harness the coding
  agent cannot read or edit) writes and owns the failing tests. Independence is what gives a test
  signal, and independence is what same-agent tests lack.

---

## 8. How I measured (and known limits)

- **Session logs:** Tool calls parsed for test paths (`/tests/`, `test_*.py`, `*_test.py`,
  `*.test.ts(x)`, `*.spec.ts(x)`, `conftest.py`) and test-runner commands; aggregate counts only.
  Codebase 1 compares up to the week of 2026-10-12 vs. from 2026-10-26 (excluding the deletion
  week), plus a six-week follow-up from 2026-11-15 to 2026-12-29. Codebase 2 splits at
  `2026-10-25T17:12Z` (unit deletion) and `2026-11-04T15:09Z` (full ban + live-proof rule).
  `live_mcp` (browser/MCP) and `live_cmds` (staging/DB/eval CLI) are reported separately and
  combined, stratified by harness.
- **Git & CI:** Weekly test vs. product churn, test-file lifespans, assertion churn, commits
  touching test/evidence paths, evidence directory disk footprint, and all 7,394 GitHub Actions runs
  in codebase 2 (`ci_runs_by_month.csv`, plus a random sample of 8 failed `ci.yml` runs per month in
  `ci_failed_run_sample.txt`).
- **Why bug-age is omitted from headline claims:** `codebase-2/data/fix_pr_bug_age.csv` records the
  `git blame` age of lines replaced by fix PRs (`3.7 days` median across 39 pre-cutover PRs vs.
  `3.7 hours` across 201 PRs in the 11-day Period C window). I deliberately exclude this from
  before/after quality claims because codebase 2 deleted 882k production lines in a major 2026-W43
  refactor and shifted to small rapid staging fix PRs in Period C, mechanically right-censoring
  `git blame` age.
- **Reproducibility:** All codebase-2 scripts and aggregate data live in [`codebase-2/`](codebase-2/).
  Run `python3 codebase-2/scripts/report.py` to recompute every codebase-2 table figure directly from
  `data/`, or point the extraction scripts at your own repository and transcripts.

---

## Related work

**Coding agents and their tests**

- Zhong, Raghunathan, Carlini, "ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test
  Cases", 2025. https://arxiv.org/abs/2510.20270. On tests mutated to contradict specs, GPT-5 passed
  54% and Claude Opus 4.1 50%; over 79% of Claude's cheats edited the tests despite instructions not
  to.
- Chen et al., "Rethinking the Value of Agent-Generated Tests for LLM-Based Software Engineering
  Agents", 2026. https://arxiv.org/abs/2602.07900. Prompting agents to write more or fewer tests on
  SWE-bench Verified produced no significant difference in resolution.
- Alonso, Yovine, Braberman, "TDAD: Test-Driven Agentic Development", 2026.
  https://arxiv.org/abs/2603.17973. Generic TDD instructions raised regressions (`6.08% -> 9.94%`);
  pointing agents at specific existing affected tests cut them to `1.82%`.
- Hora and Robbes, "Are Coding Agents Generating Over-Mocked Tests?", MSR 2026.
  https://arxiv.org/abs/2602.00409. 36% of agent test commits add mocks vs. 26% for humans;
  recommends mocking guidance in agent config files, which failed over eight months in codebase 2.
- Banik, Chowdhury, Shamim, "All Smoke, No Alarm", IEEE AITest 2026. https://arxiv.org/abs/2606.18168.
  80.2% of 86,156 agent test patches had a weak or missing oracle.
- Jhanglani et al., "Beyond Test Presence", 2026. https://arxiv.org/abs/2607.12068. Counterpoint:
  agent tests cover more edge cases with near-human assertion strength, though with higher flakiness.
- Konstantinou, Degiovanni, Papadakis, arXiv 2410.21136 (https://arxiv.org/abs/2410.21136) and
  Mathews & Nagappan, 2024 (https://arxiv.org/abs/2412.14137): generated oracles encode current
  behaviour, bugs included.

**Instructions, independent verification, and outcome evals**

- Gloaguen et al., "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding
  Agents?", 2026. https://arxiv.org/abs/2602.11988. Agents reliably follow concrete tools and steps
  named in context files, matching why scaffolding skills beat codebase 2's top-level test ban.
- An (Momentic), "Your coding agent shouldn't grade its own homework", Stack Overflow blog, 2026.
  https://stackoverflow.blog/2026/11/13/your-coding-agent-shouldn-t-grade-its-own-homework. Audit of
  1,000 AI-written unit tests judged 9.6% useful; a separate QA agent driving the running app found
  3–5× as many bugs.
- McCarthy (StrongDM), "Software Factory", 2026. https://factory.strongdm.ai/. Held-out scenarios in
  place of in-repo tests (against simulated services, which my ladder classifies as a rehearsal).
- Schwab, "Tests Beat Instructions for AI Coding Agents", 2026.
  https://caimito.net/en/blog/2026/04/17/tests-beat-instructions-for-ai-coding-agents.html. I agree
  when a human owns the failing test and the agent cannot edit it.
- Willison, "Your job is to deliver code you have proven to work", 2025
  (https://simonwillison.net/2025/Dec/18/code-proven-to-work/); Pant, "Your coding agent should watch
  its own work run", 2026 (https://rajiv.com/blog/2026/06/27/your-coding-agent-should-watch-its-own-work-run/);
  Wang et al., "The Verification Horizon", 2026 (https://arxiv.org/abs/2606.26300).
- Grace et al. (Anthropic), "Demystifying evals for AI agents", 2026
  (https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents); Yao et al., "τ-bench",
  2024 (https://arxiv.org/abs/2406.12045); Shankar et al., "Who Validates the Validators?", 2024
  (https://arxiv.org/abs/2404.12272).

**Broader testing debate & production verification**

- Majors, "I test in prod", 2019 (https://increment.com/testing/i-test-in-production/); Freire
  (Nubank), "Why We Killed Our End-to-End Test Suite", 2021
  (https://building.nu.com/why-we-killed-our-end-to-end-test-suite/); Coplien (2014), Hansson/Beck/Fowler
  (2014), Dodds (2019), Shore (2023), and *Software Engineering at Google* ch. 13–14.
- **The case for tests:** Anthropic, "Claude Code: Best practices for agentic coding", 2025; Orosz,
  "TDD, AI agents and coding with Kent Beck", 2025 (noting Beck struggling to stop agents deleting
  tests to pass); Yuan et al., OSDI 2014; Nagappan et al., 2008; Petrović et al., ICSE 2021.
