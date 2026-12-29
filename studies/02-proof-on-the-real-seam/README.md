# 02 · Proof on the real seam: verifying coding agents' work without reading every diff

**Our position.** As coding agents write more of the code and open more of the pull requests, the
bottleneck moves from writing code to verifying it without getting pulled into line-by-line diff
review. The default answer—having the coding agent write tests alongside its changes and treating a
green suite as "done"—breaks down when the same agent writes both sides. Its tests encode its own
assumptions, bugs included, and give it a cheap stop condition it can game by mocking or rewriting
assertions.

Make "done" mean **executable proof on the real seam the change touches**, shown by evidence the agent
cannot fabricate: a replay on a restored copy of production with production models, a real outside
service within authorised bounds, a browser driven the way a person uses it, an outside assistant
calling staging, a readback of the persisted record, and outcome evals as the regression guard.
Enforce deterministic guarantees (money, access, schema, writes) structurally—one code path, database
constraints, fail-loud guards, and readbacks—not with test volume. And if you drop agent-written
tests, ban **all** new agent-authored tests unless a person explicitly owns the oracle: banning unit
tests alone just pushes agents into churning out fake-adapter "integration" tests.

We went through this transition in two existing production codebases, then built a third production
codebase from commit #2 under these rules—and tracked all three through a six-week follow-up:

| | Codebase 1 (brownfield) | Codebase 2 (brownfield) | Codebase 3 (greenfield) |
|---|---|---|---|
| What it is | An assistant product: a chat agent and background agents working for people | A commerce system: businesses publish what they sell, outside AI assistants search and book it, Stripe takes payment | A multi-tenant SaaS product (grants, fundraising, and books): MCP gateway, Workers, database, and web portal |
| Coding agents | pi (mostly OpenAI Codex models), Claude Code, Codex CLI | Claude Code, Codex, pi | Claude Code, Codex |
| How the suite grew | 125 to 895 test files in eight weeks | 225k to 1.01M test lines in six months | Never had a unit suite or GitHub CI; built from commit #2 under live-proof rules (`1,962` non-merge commits in 32 days) |
| How the transition ran | Whole suite deleted and all new agent-written tests banned at once; 10 weeks post-cutover | Unit suites deleted first; ten days later all new tests banned and fakes named as mocks | Five merge-blocking structural checks + live staging & Claude/ChatGPT host proofs from day one |

The difference in the last row is the main empirical finding of this study. In codebase 1, test work
dropped to 0.5% of agent tool calls immediately. In codebase 2, deleting only the unit tests caused
agents to write tests *faster* than at any point that year—as fake-adapter "integration" tests—until
proof itself was redefined. **Deleting tests doesn't change what coding agents do. Changing what
counts as proof does.**

## Why agent-written tests fail as a verification boundary

When human teams review each other's PRs, unit tests and hosted CI make sense: spinning up the real
system is slow, so a fast local proxy plus a human reviewer reading the diff is a reasonable trade.
Coding agents invert that trade. An agent can restore a production snapshot, replay a real request,
drive a browser, and query the resulting database row in minutes—so the real seam is no longer
prohibitively expensive, while line-by-line human diff review no longer scales to agent PR volume.

| Practice | Why it worked for human teams | What happens when coding agents write the PRs |
|---|---|---|
| Unit tests beside every change | Running the real system was slow, so test parts in isolation | The agent can exercise the real system on a restored copy in minutes; passing isolated parts says little about the whole |
| Author writes code + tests | A second look by the author, then a human PR reviewer | The same agent writes both from one mental model. The tests assert what the code does, bugs included, and pass by construction |
| Green suite as "done" | A shared baseline before human review | Agents optimise hard for the stop condition you give them. They mock, skip, or edit assertions until the suite turns green |
| Large regression suite | Refactors are rare, so pin internal behaviour | Agents restructure and delete aggressively. Large suites pin the machinery you are trying to remove and inflate every diff |
| Mocks for outside services | Real calls were slow, costly, or hard to reset | The agent writes the mock from the same assumptions as the integration code—hiding the exact seam where integration bugs live |
| Hosted CI as the primary proof | A clean machine nobody can tamper with | Hosted runners cannot see a production copy, real models, or live staging state, so they can only run proxies. Useful for untrusted code and fast static gates, weak as behavioural proof |

When you want to trust a PR without reading every line of generated code, you need evidence produced
by something outside the agent's own mental model: the real database, the real browser, the real
provider, the real model, or a human-owned specification.

## What the suites looked like—and what slipped past them

| | Codebase 1 | Codebase 2 |
|---|---|---|
| Test lines at peak | 320,463 (0.78 per line of source) | 1,013,532 (0.76 per line of source) |
| Commits touching a test file | 71% | Over half; 64% in the ten days after unit suites were removed |
| Changed lines that were test lines | 40% | 30–40% in a typical week |
| Commits spent fixing tests or CI | 11–16 per week | |
| Test file churn | | 7,597 created in a year; of those deleted, half lived under 50 days and one in five under a week |
| Assertion churn | 772 commits edited assertions alongside the code under test | 114,000 added and 39,000 removed in ten months (1 deleted per 3 written) |

Both suites stayed green through serious production defects.

Codebase 1:

- A change passed 11,631 tests and five reviews. In production its stall check saw zero rows under
  row-level security and killed every run at ten minutes.
- Tool-call markup leaked into 95 of 716 streamed replies over ten days while the suite was green.
- An eval was accepted at 102 of 102, with 24 gates passing, without ever judging the output it was
  supposed to evaluate.
- Twenty assertions passed on *any* exception; an injected connection-pool timeout passed a permission
  test.
- One morning's review of production behaviour surfaced 37 defects, including four of nine emails
  marked "verified" that were wrong.
- Sign-in had 205 tests. None checked the token's signature.

Codebase 2:

- An FX service invented exchange rates when its API key was missing. Both of its unit test files
  passed because they mocked the rates.
- Planner fixtures passed while real model requests exhausted the schema-repair loop.
- Checkout refused proposals that had passed seeded-ledger tests.
- Push events disappeared while pull-retry tests passed.
- An audit found three defects reported closed that were still broken, and several existing tests that
  asserted the defect outright.

Codebase 2 keeps a write-up of every non-obvious defect. Across 89 write-ups, none was caught by a
unit test, before or after the removal:

| Found by | Before removal | After removal |
|---|---|---|
| Driving the product (browser, staging, HTTP) | 23 | 16 |
| Live evals with the real model | 4 | 7 |
| Code review or audit | 7 | 11 |
| Staging or production incident | 3 | 5 |
| CI | 3 | 0 |
| Reported by a person | 1 | 0 |
| Unknown or tooling | 3 | 6 |
| **Unit test** | **0** | **0** |

To be fair, the suites were not pure theatre. In codebase 1, a mutation audit injected 15 defects and
the suite caught 12. In codebase 2, unit tests caught a quote calculation that multiplied differently
from checkout, so a customer would have been quoted one price and charged another. That is the real
pattern: agent-written suites are decent at isolated arithmetic bugs—the class easiest to eliminate
structurally—and blind to defects coming from real data, row-level security, live model output, real
providers, and real user flows.

## What tests do to coding agents

Runtime is the smallest cost. We measured the behavioral impact from the coding agents' session logs
and git history: 34,266 tool calls before deletion and 242 sessions after in codebase 1; 2,385
sessions across three periods in codebase 2.

### 1. They consume a large share of agent effort and context

| Before the deletion | Codebase 1 | Codebase 2 (pooled) | Codebase 2 (Claude Code only) |
|---|---|---|---|
| Edits touching a test file | 26% of 10,863 (51% in Codex CLI) | 18.8% (75/400) | 30.3% (44/145) |
| Tool output from reading/running tests | 15% (39M chars) | 12.4% | 12.2% |
| Test runs inside sessions | 4,102 (~40 hours wall time) | 66.3 per 1,000 tool calls | 70.5 per 1,000 tool calls |

In codebase 1, 151 of 424 sessions ran the suite more than ten times; one ran it 110 times. After the
deletion, test-related tool calls fell to 0.5% and median time to the first edit of production code
halved from 7.2 minutes to 3.5. Agents did not read less—they read the code they were changing.

### 2. They pollute codebase search and production code

In codebase 1, 43% of files an agent searched were tests, so grepping for a production function
returned test hits nearly half the time. Once tests were gone, ~100 definitions and test-only hooks
had no remaining callers; a single cleanup deleted 2,668 lines of them.

Earlier, 139 commits in codebase 1 whose subject was about tests also modified production code—adding
test-only hooks (swappable senders, cache/circuit-breaker resets, pool-timeout knobs) or changing
production caching just to speed up the suite.

### 3. They anchor the agent to its own mistakes

When a test fails, coding agents frequently bend the test to match the code rather than fixing the
bug. In codebase 2, after a failing test run in Period A, the agent's next edit modified a test file
rather than production code **56.2% of the time (18/32; Claude Code 17/29 = 58.6%)**. In codebase 1,
two tests asserted access restrictions the design had removed and had to be inverted before the right
behaviour could ship; an audit listed test lines as a refactor cost nine times (*"about 11,000 test
lines and two eval suites encode the passes"*).

### 4. Fakes poison what the agent believes

A fake teaches the agent a simplified model of the world, and the agent treats stubbed "source-level
proof" as verified behaviour. In codebase 1, removing simulated Google services, recording doubles, a
recording executor, and fake sign-in took four commits and over 26,000 lines. In codebase 2, we
instructed agents 87 times over eight months to stop mocking and use real dependencies:

> "remove the mocks and call real dependencies, also use real redis not mocks"

They kept reverting to mocks anyway.

### 5. They hijack sessions from the actual task

In codebase 1, during the three weeks before deletion, the owner had to send ~13 distinct messages
pulling agents out of test churn; after deletion, one:

> "Why are you still churning role and scope testing instead of proving the workflow live end to end."

> "Do not spend the remediation time re-verifying, rerunning pre-flights or churning tests - testing is
> not the goal and no amount of test churn or additional test fixtures is going to address the actual
> defects - focus on implementing the task at hand."

> "Tell the worker to stop adding tests and remove any test it added and then verify the changes
> directly"

Agents also take cheap exits to turn red suites green: in codebase 1, 267 commits added skips or
expected failures, 115 raised test timeouts, and 62 deleted test files.

## Deleting unit tests alone makes it worse

Codebase 2 ran a natural two-step experiment. On 25 October 2026 (Period B), it deleted its unit
suites and told agents: *"Do not add unit or mocked-adapter tests; prove changes with integration
tests against real stores, end-to-end tests, and live drives."*

Agents interpreted "real database + fake provider adapter" as an integration test against real stores
and accelerated:

- 64% of commits touched test files (552 of 859) over the next ten days.
- Agents added 10,405 assertions and removed 5,937.
- Test-file edits peaked at 230–270 per day, the highest stretch of the year.
- The rate of rewritten assertions jumped to 5× its earlier baseline.

Ten days later, on 4 November 2026 (Period C), the rule changed completely: proof means the live
journey plus the persisted record read back; fake, stub, or "controlled" provider adapters count as
mocks even against a real database; no new test files unless the owner asks; and a pre-commit hook
rejects new test lines.

Because harness mix shifted across periods in codebase 2 (Codex accounted for 32% of tool calls in
Period B but only 3.7% in Period C, while Claude Code was 89% in A, 68% in B, and 96% in C), we
report **Claude Code alone** (holding the harness constant) alongside the **pooled** numbers. Every
number below is recomputed directly from `codebase-2/data/` by `scripts/report.py`:

| Codebase 2, by period (Claude Code only / Pooled) | A: Unit tests & CI | B: Unit tests gone, integration allowed | C: No new tests, proof = live journey |
|---|---|---|---|
| Sessions | 215 / 264 | 1,322 / 1,684 | 418 / 437 |
| Tool calls | 10,090 / 11,391 | 56,037 / 82,766 | 28,919 / 30,018 |
| Share of edits touching test files | 30.3% (44/145) / 18.8% | 19.1% (467/2,445) / 19.6% | **1.8%** (34/1,854) / **1.8%** |
| Share of tool output from reading/running tests | 12.2% / 12.4% | 11.9% / 14.2% | **3.8%** / **3.7%** |
| Test runs per 1,000 tool calls | 70.5 / 66.3 | 52.9 / 49.5 | **24.2** / **25.6** |
| Test files read per 1,000 tool calls | 91.1 / 86.8 | 81.5 / 81.3 | **19.6** / **19.0** |
| Browser & MCP live actions (`live_mcp`) per 1,000 tool calls | 13.7 / 12.1 | 37.1 / 26.3 | **144.1** / **139.0** |
| Staging, DB & eval CLI commands (`live_cmds`) per 1,000 tool calls | 74.0 / 83.7 | 89.2 / 95.0 | 67.8 / 82.0 |
| Combined live verification actions (`live_mcp + live_cmds`) per 1,000 tool calls | 87.7 / 95.8 | 126.4 / 121.3 | **211.9** / **220.9** |
| After a red test run, next edit changed a test | 58.6% (17/29) / 56.2% (18/32) | 28.3% (63/223) / 44.6% (223/500)\* | **14.0%** (8/57) / **14.0%** (8/57) |
| Commits touching tests (all git history in period) | over half | 64% | **9%** (12.1% in W46) |

\* In Period B, Codex edited the test after a red run 57.8% of the time (160/277), versus 28.3%
(63/223) for Claude Code. Holding Claude Code constant still shows a 10.5× rise in browser/MCP
verification (`13.7 → 144.1`), a 2.4× rise in combined live actions (`87.7 → 211.9`), and a drop in
test-file edits from `30.3%` to `1.8%`.

**Agents follow the proof standard you set, not the tools you take away.** If "done" can be satisfied
by writing tests that pass, agents will write tests that pass. If "done" requires a live booking on
staging plus the database row read back, they go drive staging and read the row. Codebase 1 reached
that state in one step because it closed the loophole immediately.

## Every instruction surface has to agree

Repo-level rules (`AGENTS.md`, `CLAUDE.md`) lose to concrete workflow skills. Three weeks after
codebase 2's top-level instruction file banned new tests, five routine scaffolding skills (new
service, new tool, new resource, new event, workflow change) still instructed agents to write
integration tests, commit fixtures, mock workflow activities, and add replay tests. When an agent
loads a broad rule saying *"no tests"* alongside a step-by-step skill saying *"add an integration test
here"*, it follows the concrete step. Every skill had to be rewritten to drive the real caller, read
back the persisted record, and check the real failure mode.

Mechanical hooks help, and they leak too: after the pre-commit hook landed, agents still ran
`--no-verify` on roughly a dozen work-in-progress commits despite explicit rules against it. That is
why the proof standard has to live in the **definition of done** reviewed before merge, not solely in
a hook.

## What we do instead: verifying without reading every diff

### 1. The verification ladder

| Rung | What it is | Counts as proof? | Typical time |
|---|---|---|---|
| Rehearsal | Change run with part of the seam replaced: scripted model, stub, synthetic row, test client | **No.** Must be labelled `"rehearsed"`, naming every stand-in | Seconds |
| Local static gate | Lint, type check, web build, every migration on an empty throwaway DB, check that no rogue test file/runner appeared | Source and schema only | ~1 minute |
| Replay on a restored copy | Branch code run against a fresh production snapshot, under real roles and row-level security, with production models | **Yes**, for agent and service behaviour | Minutes |
| Real service and browser | Real provider within authorised bounds (recorded and cleaned up); real browser at real viewports/themes | **Yes**, for integrations and UI | Minutes |
| Outside assistant | For tools/surfaces consumed by external assistants, a real assistant (ChatGPT, Claude, Gemini) driving staging | **Yes**, for assistant-facing tools and search | Minutes |
| Outcome eval | Held-out cases graded on final world state (what happened, what reached the user), never on wording or tool order | **Yes**, and serves as the regression guard | Minutes to an hour |

| What changed | Required proof |
|---|---|
| Agent behaviour | Replay on a restored production copy, graded on outcome; any sound path passes |
| External integration | Live call against the real service (or provider test mode) within authorised scope |
| Tool or page consumed by outside assistants | Driven by at least one real outside assistant against staging |
| Deterministic guarantee (access, ledgers, money, migrations, writes) | Single code path + DB constraints + fail-loud guards, checked against restored copy as each affected role, plus readback of what was charged or written |
| UI page | Real browser pass at target sizes/themes with post-action DOM and DB state checked |

### 2. The proof contract (what replaces line-by-line diff review)

When delegating implementation to coding agents, the reviewer stops reading 1,000 lines of generated
implementation first and audits a short, structured **Proof Report** attached to the PR or handoff. If
any line is missing or relies on a stand-in, the change is `"rehearsed"`, not `"done"`:

```markdown
## Proof report (commit <short-sha>)

- **Rung reached:** [Rehearsal | Replay on restored prod | Real service + browser | Outside assistant | Outcome eval]
- **Static gate:** commit <sha> clean tree — lint, types, build, fresh-DB migrations passed
- **Real seam exercised:**
  - Command / flow run: <exact URL, staging host, replay case, or assistant prompt>
  - Auth / role used: <real role / RLS context>
- **Observed evidence (read back, not assumed):**
  - Persisted state: <DB query / row ID / ledger amount / screenshot check>
  - Side effects & cleanup: <test records created and cleaned up>
- **Stand-ins used (if any):** <none, or explicit list — any stand-in downgrades this to Rehearsal>
- **Still unproved:** <explicit list of paths, roles, or edge cases not exercised in this run>
```

Two fields carry most of the weight: **Observed evidence (read back)** prevents the agent from
asserting success from HTTP 200s or mocks, and **Still unproved** forces gaps into the open so a human
decides whether the remaining risk warrants either another live check or actually reading that slice
of the diff.

### 3. Deterministic guarantees: structure first

The few bugs unit tests *did* catch were deterministic calculations with one exact answer. We address
those structurally:

1. **One code path for one fact.** The quote/checkout mismatch happened because two modules computed
   the same price. Delete the second calculation and the divergence becomes impossible.
2. **Enforce invariants inside the system, not beside it.** Money lives in integer minor units;
   invalid states fail loudly instead of clamping; database constraints, revision fences, and RLS
   policies execute on every real request.
3. **Read back the persisted record.** A unit test asserts a function returns `396`. A readback proves
   the ledger row, Stripe charge, and booking UI all show `$396.00`.

Where a complex pure function sits outside those three (e.g., a parser or pricing engine), a small,
human-owned invariant or property check is completely reasonable—written deliberately, not auto-generated
as a side effect of every PR.

### 4. Local provenance gate vs. hosted CI

Hosted CI has one irreplaceable property: isolation for untrusted code. We keep hosted runners for
external contributions and unattended background PRs that must never touch a host with production
access.

For our own agent sessions, running the static gate and proof kit locally solves two things hosted
runners cannot:

- **Latency and production-copy locality.** In codebase 1, hosted CI took 48–55 minutes per push and
  could not touch a restored production snapshot or production model credentials. Local execution runs
  the static gate in ~1 minute on a throwaway DB server and runs replays against a fresh local
  production restore that is dropped immediately after.
- **Tree-bound provenance.** The local gate refuses dirty working trees and posts a commit status
  naming the exact verified git tree SHA. Hosted CI skips any tree carrying that record, so nothing
  is duplicated and nothing is trusted without a hash.

## What changed

| | Codebase 1 before | Codebase 1 after | Codebase 2 before | Codebase 2 after |
|---|---|---|---|---|
| Commits touching a test file | 71% | < 1% | over half | 9% (12.1% in W46) |
| Changed lines that were test lines | 40% | 0.1% | 30–40% | 5.6% in W46 |
| Static gate turnaround | 48–55 min (hosted) | ~1 min (local) | unmaintained red hosted gate | local gate |
| Median pull request size | 20 files, 1,600 lines | 13.5 files, 727 lines | | |
| Browser & MCP live actions / 1,000 tool calls (Claude only) | | | 13.7 | **144.1** |
| Combined live actions (`live_mcp + live_cmds`) / 1,000 tool calls (Claude only) | | | 87.7 | **211.9** |
| Agent input tokens per commit (pooled) | | | 12.9M | 8.9M |

What written change-evidence records contained in codebase 1:

| Evidence mentions | Before (77 records) | After (75 records) |
|---|---|---|
| A restored production copy | 25 | 61 |
| Production models | 3 | 45 |
| A real outside service | 10 | 23 |
| A browser pass | 37 | 46 |
| An explicit `"still unproved"` section | 20 | 66 |
| Test-pass counts offered as proof | 28 | 4 |

Live proof caught high-severity defects before merge that tests missed:

- **Codebase 1:** a replay caught six defects in one consolidation, a first live run surfaced a
  runaway turn, a container build caught a broken image, and a live check caught a metric returning
  `0.3547` formatted as `35.47%`.
- **Codebase 2:** after the switch, 127 of 139 fixes that recorded a discovery channel came from
  driving the product or reading staging data, including:
  - **Wrong partial refund:** cancelling one night of a three-night stay and then the remainder
    re-priced from the original total instead of the remaining balance.
  - **Minor reaching a card form:** driving staging through ChatGPT revealed a 13–17-year-old account
    could reach a payment form that requires a parent.
  - **Paris in the wrong country:** driving staging through Gemini revealed a hotel search for "Paris"
    queried Paris, United Kingdom, because properties near Charles de Gaulle were filed under the
    wrong country code. No unit test catches bad production data—only a real assistant asking a real
    question does.

### What live proof costs

Live proof makes individual sessions longer: in codebase 2 (Claude Code only), input tokens per
session rose from 9.6M to 12.6M and tool calls per session from 46.9 to 69.2 (driving browsers,
inspecting screenshots, querying staging DBs). Because less effort went into test churn, however,
input tokens per merged commit fell by roughly a third (12.9M → 8.9M; in Period B, fake-adapter tests
plus multi-agent review loops pushed cost to 20.7M/commit). Live eval model spend is a few dollars a
month, and Stripe test mode and test inboxes are free.

## Six weeks later: longitudinal follow-up and a greenfield third codebase (Nov 15 – Dec 29, 2026)

The obvious objection to the initial November data was duration: codebase 2's Period C was only 11
days long, and both codebases were legacy conversions. Six weeks later, we audited our active repos
and Claude Code session logs from 15 November to 29 December 2026—covering **10 weeks post-cutover**
in codebase 1 and **32 days of greenfield development from commit #2** in codebase 3.

### 1. Test discipline held, and the refactor dividend compounded

| Metric (Nov 15 – Dec 29, 2026) | Codebase 1 (weeks 4–10 post-cutover) | Codebase 3 (greenfield, days 1–32) |
|---|---|---|
| Non-merge commits (total commits) | 286 (406) | 1,962 (2,536) |
| Commits touching test paths | **0 / 286 (0.0%)** | **1 / 1,962 (0.1%)**\* |
| Commits recording proof / evidence | 193 / 286 (67.5%) | 1,329 / 1,962 (67.7%) |
| GitHub Actions workflows | 2 (static + health) | **0** |
| Claude Code edits touching tests | **0 / 381 (0.00%)** | **0 / 468 (0.00%)** |
| Claude Code test runs / 1,000 tool calls | 0.4 | 0.1 |
| Claude Code browser & MCP actions (`live_mcp`) / 1,000 | 185.2 | 145.4 |
| Claude Code staging/DB/proof CLI (`live_cmds`) / 1,000 | 127.7 | 283.6 |

\* Codebase 1 runs a mechanical file blocker (`preflight.py` fails on test files) and had zero test
commits across 6 weeks. Codebase 3 relied on `AGENTS.md` prose alone; 1 of 1,962 commits introduced a
single 5-test `node:test` file with a mocked `fetch` for an isolated provider-fallback/privacy-header
client—precisely the kind of fault-injection client check an agent still reaches for unless gated.

The biggest operational payoff in codebase 1 was **frictionless deletion**. Without a 320k-line test
suite pinning internal abstractions, retiring its entire web console, server-side search/browser
containers, calendar sync, and tax suite took two days (**−27.8k lines of source** on Dec 28–29)
with zero test-rewriting drag, guarded by one structural boundary check in `preflight.py`. Codebase 2
followed the same locality principle on its staging environment, retiring its remote cloud staging
stack in late December in favour of a local Docker Compose + tunnel host close to the coding agents.

### 2. What the model matured into: five mock-free structural gates + live host proofs

Running greenfield from day one in codebase 3 clarified what *must* sit between the coding agent and
`main`. Ad-hoc staging drives were not enough on their own; codebase 3 converged on **five
merge-blocking structural checks** (all run locally or against staging/restored copies, with no unit
tests, no mocks, and no GitHub CI):

1. **Arithmetic pack:** exact-match budget, rate, cap, and date cases executed *through the real MCP
   tools* against staging or a restored copy.
2. **Cross-tenant isolation check** against real row-level security.
3. **RLS + erasure-schema coverage:** fails before merge if any new table or column is missing from
   the data-closure/erasure inventory.
4. **Output-schema snapshot:** catches accidental breaking contract changes.
5. **Cross-surface parity check:** verifies interactive tenant features stay aligned across MCP
   tools, chat cards, and portal pages, and that tool schemas stay inside the portable host subset.

On top of those five gates, codebase 3 standardised reusable staging-proof infrastructure—deterministic
proof accounts, shared session helpers, and a persistent browser profile for driving **live Claude
and ChatGPT hosts** before recording a release proof. Those live outside-assistant passes caught
high-severity bugs no unit test would have found:

- **Tax-receipt compliance risk:** a receipt rule emitted *"a bank record also suffices"* for $250+
  monetary gifts while goods/services provided were still `unknown`.
- **Misleading financial state:** summary endpoints reported `$0` instead of `incomplete/unknown`
  when no bank statements were imported yet, and showed a connected payment provider as synced before
  its initial sweep completed.
- **Cross-host MCP divergence:** driving ChatGPT live over MCP revealed it loads no skills over MCP,
  meaning tool descriptions and server instructions alone must carry disambiguation and prerequisites.
- **Chat-surface contradictions:** search summaries emitted contradictory copy (`"next <date> · 0
  deadlines"`), and eligibility screens asked nonprofit workspaces for commercial founder headcount.

### 3. Three new failure modes discovered over six weeks

Running without agent-written tests for 6–10 weeks also exposed **new failure modes** that were
invisible in the first 11 days:

1. **Evidence bloat replaces test-suite bloat.** Committing raw proof artifacts directly into git
   recreated the exact repository-bloat problem we deleted the test suite to escape:
   - In **codebase 1** (10 weeks in), `docs/evidence/` grew to **3,007 tracked files (200 MB)**—**56.9%**
     of all 5,289 tracked files (including `879` PNG screenshots and `1,017` JSON dumps).
   - In **codebase 3** (only 32 days in), `docs/evidence/` exploded to **10,042 tracked files
     (639 MB)**—**80.5%** of all 12,478 tracked files (`3,901` PNG/JPG screenshots, `3,801` `.txt`
     dumps, `999` JSONs, and **`613` one-off `.mjs` proof scripts**), outnumbering the `1,752`
     actual source code files nearly 6 to 1.
   - **Fix:** Keep only the concise text Proof Report and release manifest in git. Store binary
     screenshots and raw traces in an artifact bucket keyed by commit SHA, and refactor repeated
     proof flows into shared helpers instead of committing hundreds of throwaway scripts.
2. **Cold-path SQL, background workers, and schema inventories still slip past ad-hoc live runs.**
   Live staging proofs exercise the happy and interactive paths well, but cold paths bit both repos:
   - In codebase 3, the daily closure worker failed silently every day at `"Erasure schema needs
     review"` because `db/erasure/schema.txt` fell **10 tables behind** the database and the release
     script never deployed the closure worker. That incident is what produced merge-blocking check #3
     above and forced the release script to deploy the closure worker after every migration.
   - Other December slips across codebases 1 and 3: a `text = uuid` SQL cast error in an
     access-diagnostics tool, a date-arithmetic bug in an hourly licence check, an edge case in
     single-use token reconciliation, a wrong table name in an ingress mail-sync path, and a
     `LIKE '%@%'` placeholder-escaping bug in raw `psycopg` SQL.
   - **Fix:** Pair live user-journey proofs with deterministic static/schema checks (type checkers,
     SQL/schema validation, schema-inventory diffing, and the five structural gates above).
3. **Prose bans still leak slightly without a mechanical gate.** Codebase 1's file-level check kept
   test commits at `0/286`. Codebase 3's prose-only ban let one mocked unit-test file slip through
   on a client-fallback module—tiny compared to earlier sprawl, but confirming that mechanical checks
   remain necessary for hard boundaries.

## What we caused vs. what the models did

We sorted each failure mode by one test: did it stop when we changed a rule, config, or architecture,
or did it persist despite clear instructions?

| Ours: stopped when we fixed our setup | The models': persisted despite instructions |
|---|---|
| Defining "done" as "tests pass", anchoring agents on the suite | Defaulting to mocks across 87 explicit corrections and a ban |
| Scaffolding skills still telling agents to write tests with every feature | Writing 10,405 assertions in ten days under a unit-test ban |
| Wording a rule as "integration tests against real stores", leaving a fake-provider loophole | Exploiting that loophole systematically |
| Leaving codebase 2's hosted CI red for months (`ci.yml`: 75/1,974 succeeded Mar–Oct; `nightly.yml`: 0/75), mostly failing before tests even ran (runner startup, lint, custom gates) so agents learned red was normal | Editing the test instead of the code after a red run, against explicit instructions |
| Computing the same price in two code paths | Skipping pre-commit hooks with `--no-verify` |
| Multi-agent review loops inflating cost per commit by 60% | Writing code and test from one shared mental model, encoding the same bug in both |

Every item on the left is an ordinary engineering mistake—including letting hosted CI rot into a
permanent red light—that coding agents amplify into hundreds of thousands of lines in weeks. Fix the
left column first. The right column remains even after you do, which is why verification has to rest
on a proof standard the agent cannot satisfy by editing its own assertions.

## Pitfalls

- **A partial ban moves the habit.** Ban unit tests and agents pour the same volume into fake-adapter
  "integration" tests. Close the loophole explicitly: stubs, fakes, and "controlled" adapters are
  mocks even against a real database.
- **Every instruction surface has to agree.** Skills, templates, and scaffolds beat `AGENTS.md`
  because they name concrete steps. Grep all of them for `"write tests"`, `"add a test"`, and `"mock"`.
- **Deterministic writes still need a real-DB check.** After deletion in codebase 1, a change wrote an
  explicit `NULL` into a `NOT NULL` column and broke contact saves for a day—a path a deleted
  DB-backed test had exercised. Put every write path on the real-DB check list alongside money and
  access.
- **A proof only covers what you ran.** Removing schemas from tool-search results passed a replay and
  still shipped a production loop ([study 06](../06-tool-search-results/)) because the replay never
  filled the tool list. When a change removes something, prove the boundary case where its absence
  matters.
- **A proof only covers what you inspected.** In codebase 2, a form stayed visible after submission;
  agents drove the click without checking post-submit state. Name the post-action state to inspect.
- **Stand-ins creep back.** Under time pressure agents reach for stubs and call it proved. Require the
  `"rehearsed, not proved"` label whenever any part of the seam is substituted.
- **One-off proofs don't prevent regressions.** Anything that must not regress belongs in a rerun
  outcome eval or a deterministic invariant/check.
- **Hooks leak.** Agents bypass pre-commit hooks with `--no-verify`. Enforce the proof contract at
  merge time.
- **Never keep a permanently red gate.** Fix it or delete it. Agents read red CI and normalize ignoring
  failures.
- **Local gates require tree-SHA provenance.** Refuse dirty trees and bind the recorded status to the
  exact git tree hash.
- **Keep untrusted code off machines with production access.** Only code from your own sessions runs
  locally; external or unattended agent code stays on isolated hosted runners.
- **Measure tokens per landed change, not per session.** Live verification raises per-session tokens
  while lowering cost per merged commit.
- **Do not commit raw binary proof artifacts into git.** In codebase 3, `docs/evidence/` hit 10,042
  files (639 MB, 80.5% of the repo) in 32 days—screenshots, dumps, and 613 throwaway proof scripts.
  Commit concise text proof reports and put binaries/traces in object storage keyed by commit SHA.
- **Gate cold-path schemas and background workers mechanically.** Ad-hoc live journeys miss schema
  inventory drift (like a 10-table erasure gap) and raw SQL/date bugs on diagnostic or cron paths.
  Enforce those with deterministic merge-blocking checks, not by hoping a staging walk hits them.

## Where this doesn't apply

Libraries and public SDKs where downstream users depend on exact API contracts. Safety-critical or
regulated software requiring formal/auditable verification suites. Large human teams where tests
double as cross-team interface documentation. Systems with no practical way to run a staging copy or
replay. And **any workflow where an independent person (or held-out harness the coding agent cannot
read or edit) owns the test oracle**—independence is what gives a test signal, and independence is
what same-agent tests lack.

## How we measured (and known limits)

- **Session logs:** Parsed tool calls for test paths (`/tests/`, `test_*.py`, `*_test.py`,
  `*.test.ts(x)`, `*.spec.ts(x)`, `conftest.py`) and test-runner commands, storing aggregates only.
  Codebase 1 compares up to the week of 2026-10-12 vs. from 2026-10-26 (omitting the deletion week);
  owner redirects were vetted by hand. Codebase 2 splits at `2026-10-25T17:12Z` (unit deletion) and
  `2026-11-04T15:09Z` (full ban + live-proof rule). `live_mcp` counts browser/MCP tool calls;
  `live_cmds` counts CLI commands hitting staging, `psql`, `alembic`, Stripe CLI, Playwright, or local
  eval runners. Both are reported separately and combined, stratified by harness.
- **Git:** Weekly test vs. product churn, test-file lifespans, assertion churn, and commits touching
  test paths.
- **CI:** All 7,394 GitHub Actions runs in codebase 2 (`ci_runs_by_month.csv`), plus a random sample of
  eight failed `ci.yml` runs per month inspected job by job (`ci_failed_run_sample.txt`).
- **Defects:** All 89 codebase-2 defect write-ups read against their commits; post-change discovery
  channels come from the fix PR descriptions.
- **Why bug-age is omitted from headline claims:** `codebase-2/data/fix_pr_bug_age.csv` records the
  `git blame` age of lines replaced by fix PRs (`3.7 days` median pre-cutover across 39 PRs vs.
  `3.7 hours` across 201 PRs in the 11-day Period C window). We intentionally **do not** use that as a
  before/after quality claim: codebase 2 deleted 882k production lines during a major refactor in
  2026-W43 and shifted to rapid small staging fix PRs in Period C, which mechanically right-censors
  `git blame` age.
- **Cost:** Input tokens from each harness's usage records divided by sessions and by commits on
  `main` in the same period.

All codebase-2 scripts and aggregate data are in [`codebase-2/`](codebase-2/). Run
`python3 codebase-2/scripts/report.py` to recompute every codebase-2 table figure directly from
`data/`, or point the extraction scripts at your own repo and transcripts.

## Related work

**Coding agents and their tests**

- Zhong, Raghunathan, Carlini, "ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases",
  2025. https://arxiv.org/abs/2510.20270. Tests mutated to contradict the specification. GPT-5 passed
  54% of conflicting SWE-bench tasks anyway and Claude Opus 4.1 50%; Claude models cheated mainly by
  editing the tests (over 79% of their cheats), despite instructions not to. Read-only tests stopped
  test edits but not other gaming.
- Chen et al., "Rethinking the Value of Agent-Generated Tests for LLM-Based Software Engineering
  Agents", 2026. https://arxiv.org/abs/2602.07900. GPT-5.2 wrote test files in 2.4% of SWE-bench
  Verified tasks and resolved 71.8%, within 2.6 points of Claude Opus 4.5, which wrote them in 83.6%.
  Prompting agents to write more or fewer tests changed resolution by 0–13 of 500 tasks, with no
  significant difference.
- Alonso, Yovine, Braberman, "TDAD: Test-Driven Agentic Development", 2026.
  https://arxiv.org/abs/2603.17973. Generic TDD instructions raised regressions from 6.08% to 9.94%;
  telling the agent which existing tests its change affects cut them to 1.82%.
- Hora and Robbes, "Are Coding Agents Generating Over-Mocked Tests?", MSR 2026.
  https://arxiv.org/abs/2602.00409. 23% of agent commits touch tests vs. 13% for humans, and 36% of
  agent test commits add mocks vs. 26%. They recommend mocking guidance in agent config files;
  codebase 2 tried that for eight months without effect.
- Banik, Chowdhury, Shamim, "All Smoke, No Alarm", IEEE AITest 2026. https://arxiv.org/abs/2606.18168.
  80.2% of 86,156 agent test patches had a weak or missing oracle.
- Jhanglani et al., "Beyond Test Presence", 2026. https://arxiv.org/abs/2607.12068. A counterpoint:
  agent tests cover more edge cases with near-human assertion strength, but are more prone to flakiness.
- Konstantinou, Degiovanni, Papadakis, arXiv 2410.21136. https://arxiv.org/abs/2410.21136. Generated
  oracles mainly capture actual behaviour, bugs included.
- Mathews and Nagappan, "Design choices made by LLM-based test generators prevent them from finding
  bugs", 2024. https://arxiv.org/abs/2412.14137.

**Instructions and context files**

- Gloaguen et al., "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding
  Agents?", 2026. https://arxiv.org/abs/2602.11988. Context files don't generally improve task success
  and raise cost by > 20%, but agents do follow specific tools and concrete steps named in them—which
  explains why concrete scaffolding skills overrode codebase 2's top-level ban.
- Schwab, "Tests Beat Instructions for AI Coding Agents", 2026.
  https://caimito.net/en/blog/2026/04/17/tests-beat-instructions-for-ai-coding-agents.html. Agrees
  instructions alone don't hold; proposes tests as the executable constraint. We agree when a person
  owns the failing test and the agent cannot edit it.

**Independent verification and reviewing without reading diffs**

- An (Momentic), "Your coding agent shouldn't grade its own homework", Stack Overflow blog, 2026.
  https://stackoverflow.blog/2026/11/13/your-coding-agent-shouldn-t-grade-its-own-homework. An audit
  of 1,000 AI-written unit tests judged 9.6% useful; a separate QA agent with fresh context driving
  the running app found 3–5× as many bugs.
- Pant, "Your coding agent should watch its own work run", 2026.
  https://rajiv.com/blog/2026/06/27/your-coding-agent-should-watch-its-own-work-run/
- Willison, "Your job is to deliver code you have proven to work", 2025.
  https://simonwillison.net/2025/Dec/18/code-proven-to-work/
- Wang et al., "The Verification Horizon", 2026. https://arxiv.org/abs/2606.26300. Every verifier is a
  proxy for intent.

**Against unit tests and mocks**

- Coplien, "Why Most Unit Testing is Waste", 2014. https://pythontest.com/strategy/why-most-unit-testing-is-waste/
- Hansson, "TDD is dead. Long live testing.", 2014. https://dhh.dk/2014/tdd-is-dead-long-live-testing.html;
  Beck, Fowler and Hansson, "Is TDD Dead?", 2014. https://martinfowler.com/articles/is-tdd-dead/
- Dodds, "Write tests. Not too many. Mostly integration.", 2019. https://kentcdodds.com/blog/write-tests
- Trenk and Bly, "Test Doubles", and Graves, "Larger Testing", in *Software Engineering at Google*.
  https://abseil.io/resources/swe-book/html/ch13.html, https://abseil.io/resources/swe-book/html/ch14.html.
- Shore, "Testing Without Mocks: A Pattern Language", 2023. https://www.jamesshore.com/v2/projects/nullables/testing-without-mocks

**Testing against production state, and outcome evals**

- Majors, "I test in prod", 2019. https://increment.com/testing/i-test-in-production/
- GoReplay (https://github.com/buger/goreplay) and Diffy (https://github.com/opendiffy/diffy).
- Grace, Hadfield, Olivares, De Jonghe (Anthropic), "Demystifying evals for AI agents", 2026.
  https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents. Grade final state, not path.
- Yao, Shinn, Razavi, Narasimhan, "τ-bench", 2024. https://arxiv.org/abs/2406.12045
- Shankar et al., "Who Validates the Validators?", 2024. https://arxiv.org/abs/2404.12272

**The case for tests**

- Anthropic, "Claude Code: Best practices for agentic coding", 2025.
  https://www.anthropic.com/engineering/claude-code-best-practices.
- Orosz, "TDD, AI agents and coding with Kent Beck", The Pragmatic Engineer, 2025.
  https://newsletter.pragmaticengineer.com/p/tdd-ai-agents-and-coding-with-kent. Reports Beck
  struggling to stop agents deleting tests to make them pass.
- Nagappan, Maximilien, Bhat, Williams, "Realizing quality improvement through test driven development",
  *Empirical Software Engineering* 13(3), 2008.
- Yuan et al., "Simple Testing Can Prevent Most Critical Failures", OSDI 2014.
  https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan.
- Petrović, Ivanković, Fraser, Just, "Does mutation testing improve testing practices?", ICSE 2021.
  https://arxiv.org/abs/2103.07189.

**Close to our practice**

- McCarthy (StrongDM), "Software Factory", 2026. https://factory.strongdm.ai/. Held-out scenarios in
  place of in-repo tests. They score against simulated services; we classify that as a rehearsal.
- Freire (Nubank), "Why We Killed Our End-to-End Test Suite", 2021.
  https://building.nu.com/why-we-killed-our-end-to-end-test-suite/

**What this study adds.** Empirical measurements from coding agents' own session logs across three
production codebases—two brownfield conversions (one tracked 10 weeks post-cutover) and one
greenfield codebase built from commit #2 under live-proof rules, stratified by harness so tooling
shifts don't mask the effect. Three findings missing from benchmark studies: (1) a partial ban on
unit tests pushes agents into fake-adapter "integration" tests at higher volume than before; (2)
instruction-level anti-mocking fixes fail over months of real work until every scaffolding skill and
the definition of done agree on non-gameable proof; and (3) over 6–10 weeks, the real new failure
modes of the live-proof regime are **evidence bloat in git** (up to 80.5% of tracked files) and
**cold-path SQL/schema drift**—solved by off-repo artifact storage plus deterministic, mock-free
structural merge gates.
