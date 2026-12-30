# 07 · Fixing Self-Hosted Agent Search: Engine Mixes and SearXNG's Silent Date-Filter Drop

*Taking an infra-first position on agent web search: why bad search results are usually silent
metasearch bugs rather than prompting problems, how fixing an unmeasured engine mix cut off-topic
hits from `26.1%` to `1.7%`, and how SearXNG's `time_range` parameter silently drops engines
without reporting them.*

---

## My position on self-hosted agent web search

When a research agent brings back garbage web results, teams almost always reach for the LLM layer
first, rewriting search prompts, adding query-expansion steps, or blaming the model for weak
research judgment.

> **Bad agent web search is usually a silent metasearch-infrastructure failure, not a prompting
> failure. Stock SearXNG general search collapses within 20 minutes on light traffic, lets
> quote-dropping engines hijack top results when peers rate-limit, and silently skips engines on
> `time_range` without writing a single line to `unresponsive_engines`. Audit engine survival from
> your real deployment IP, enforce a three-engine quorum, down-weight quote-droppers, and never
> forward `time_range` to general web search.**

Over three months running a production research agent on SearXNG, **two metasearch fixes mattered
more than every prompt tweak combined**:

1. **Measuring engine survival and down-weighting quote-droppers** cut off-topic top-5 hits from
   **`26.1%` to `1.7%`** across 36 named-company searches.
2. **Removing `time_range` from general web search** stopped SearXNG from silently collapsing
   3-engine mixes to 1 or 0 engines, where on-topic query-term overlap had plummeted from **`78.6%`
   to `22.7%`**.

Everything in the second half is reproducible at **`$0` LLM spend** against any stock SearXNG
Docker container using [`mix.py`](mix.py) (`560` cached live queries across 14 engine mixes).

---

## 1. The silent skip in SearXNG's source code

Before querying each enabled engine, SearXNG asks its `EngineProcessor` for request parameters. That
method returns `None` in three cases: page 2+ on a non-paging engine, a page past an engine's limit,
and a `time_range` on an engine lacking `time_range_support`:

```mermaid
flowchart LR
    Q["Agent sends query + time_range=month"] --> GP["SearXNG EngineProcessor.get_params()"]
    GP -->|"time_range_support = false (bing, ddg web, qwant, wiki)"| NONE["Returns None -> Engine Silently Skipped"]
    NONE -->|"NOT logged to unresponsive_engines"| OUT["JSON Response: 0 results, unresponsive_engines empty"]
    GP -->|"time_range_support = true (yandex, google cse)"| HTTP["Runs HTTP Request (Often Rate-Limited / Single Engine)"]
    HTTP --> OUT2["1-Engine Result (No Quorum) or Empty"]
    OUT --> AGENT["Agent Concludes: 'Nothing Exists on the Web'"]
```

```python
# searx/search/processors/abstract.py, EngineProcessor.get_params()
if search_query.time_range and not self.engine.time_range_support:
    return None
```

The caller skips any engine returning `None` and moves on. **Nothing is written to
`unresponsive_engines`, and no JSON field reports the skip.** The rationale is fair (undated results
shouldn't pollute a dated search), but the API response makes a zero-engine skip look identical to
*"the web has zero matching pages."* (SearXNG's API docs describe `time_range` as *"Time range of
search for engines which support it"*, which reads as if unsupported engines ignore the filter
rather than disappearing.)

On the tested version (`2026.10.17+3afd94926`), `bing`, `duckduckgo web`, `qwant`, `wikipedia`, and
`wikidata` declare `time_range_support = false`; `duckduckgo`, `google`, `google cse`, `brave`,
`yandex`, and `yahoo` declare `true`. Any instance relying on Bing + DuckDuckGo HTML (often the two
engines that actually survive residential/VPS rate limits) loses **both** on every dated search.

---

## 2. Production impact (three months)

The research agent queried a private SearXNG instance for named local companies, people, and recent
news, passing results plus answering-engine metadata back to the model.

### Fix 1: Measure the mix and weight down quote-droppers
On one morning, four runs made 144 searches: DuckDuckGo's API engine failed every call, Google CSE
suspended mid-run, and Bing was left answering alone, turning a search for a local insurance agency
into pages about a famous singer with the same surname (`57/58` Bing-only hits off-topic).

I turned off the permanently failing engine, set Bing's weight to `0.3` (so Bing fills gaps without
outranking pages two engines agree on), kept DuckDuckGo HTML, and added Yandex (the free engine
keeping quoted phrases in that day's checks). Measured across 36 named-company searches in three
interleaved bursts at production concurrency:

| Engine configuration | Off-topic in top 5 | Bing-only in top 5 | Always-failing engines |
|---|---:|---:|---:|
| Before | `47 / 180` (**26.1%**) | 72 | 1 |
| After | `3 / 180` (**1.7%**) | 3 | 0 |

### Fix 2: Stop sending `time_range` to general web search
The agent passed `time_range` on ~7% of general searches. After the mix fix, only Google CSE (until
removed for rate limits) and Yandex supported time ranges:

| Production window | Date-filtered general searches | Answered by 1 engine | Answered by 0 engines |
|---|---:|---:|---:|
| 2 weeks (with Google CSE) | 57 | 46 (Google CSE alone) | 10 (1 unrecorded) |
| 5 days (without Google CSE) | 29 | 21 (Yandex alone) | 8 |

In the 5-day window, the query's first distinctive word appeared in **`78.6%`** of unfiltered
results (`138` searches, `912` results) vs. **`22.7%`** of date-filtered results (`21` non-empty
searches, `154` results), producing basketball scores, police reports, and horoscope videos for
local company queries. Removing `time_range` from general search (keeping it only on `news`, where
Bing News supports it) restored 2–3 answering engines on all 9 dated general searches the following
week.

*Why post-filtering by date doesn't work:* across one full month of agent searches, only **157 of
8,051 results (`2.0%`)** carried a publication date at all.

---

## 3. Reproducible Docker benchmark (560 live queries)

[`mix.py`](mix.py) queries a stock `searxng/searxng` container (`2026.10.17+3afd94926`, JSON output
enabled, limiter off, residential IP, 2 s spacing, 2026-11-15) across **20 public queries**
([`queries.py`](queries.py): 8 quoted colliding org/product names, 6 technical questions, 6 recency
topics) and **14 engine mixes**, with `time_range=none` and `time_range=month`. Every response is
committed in `results/searches.jsonl` (`python3 mix.py report` runs offline).

### Single-engine survival from a residential IP (20 queries each)

| Engine | Non-empty / 20 | On-topic (top 5) | Reported failure |
|---|---:|---:|---|
| `bing` | 20 | **42%** (30% on quoted names) | none (always answers) |
| `google cse` | 20 | 95% | rate-limited 18 min later |
| `yandex` | 15 | 96% | timeout (5) |
| `duckduckgo` | 15 | 100% | CAPTCHA (5) |
| `duckduckgo web` | 12 | 100% | parsing error (8) |
| `google`, `brave`, `qwant`, `yahoo` | **0** | - | access denied / 429 / HTTP error (20 each) |
| `wikipedia` | 0 | - | infoboxes for bare entities only |

### Engine mixes with and without `time_range=month`

```mermaid
xychart-beta
    title "Mean Engines Answering per Query (20-Query Docker Benchmark)"
    x-axis ["3-Engine (none)", "3-Engine (month)", "Bing+DDG (none)", "Bing+DDG (month)", "Stock General"]
    y-axis "Mean Engines Answering" 0 --> 2.5
    bar [2.3, 0.7, 1.6, 0.0, 0.25]
```

| Mix | Date filter | Empty / 20 | Mean engines answering | Answered by 2+ | On-topic (top 5) | Silently skipped / 20 |
|---|---|---:|---:|---:|---:|---:|
| `bing + ddg web + yandex` | none | `0 / 20` | **2.3** | 18 | 91% | 0 |
| `bing + ddg web + yandex` | month | `6 / 20` | **0.7** | **0** | 93% | **20** |
| `bing + ddg web` | none | `0 / 20` | 1.6 | 12 | 88% | 0 |
| `bing + ddg web` | month | **`20 / 20`** | **0.0** | **0** | - | **20** |
| `ddg web + yandex` | none | `2 / 20` | 1.3 | 8 | 97% | 0 |
| `ddg web + yandex` | month | `6 / 20` | 0.7 | 0 | 94% | **20** |
| `stock general` (`ddg + google cse + brave`) | none | `15 / 20` | 0.25 | 0 | 100% | 0 |
| `stock general` | month | `15 / 20` | 0.25 | 0 | 96% | **20** |

Three takeaways jump straight out of that table:
- **Every dated search collapsed the 3-engine mix to ≤ 1 engine**, and turned `bing + ddg web` into
  **`20/20` empty searches with an empty `unresponsive_engines` list**, telling an agent the web has
  nothing from the last month on Firefox releases or the Linux kernel.
- **Stock SearXNG general search collapsed within 20 minutes of light traffic** (`15/20` empty):
  Brave was 429'd from call #1, DuckDuckGo hit CAPTCHAs on `15/20`, and SearXNG's borrowed public
  Google CSE key hit rate limits after 40 single-engine queries.
- **Relevance after filtering depends on whichever single engine survives.** On these public tech
  queries Yandex stayed on-topic (`93%`); on production's local US company names Yandex collapsed
  (`22.7%`). Across both, the universal failure is losing **cross-engine agreement**.

---

## 4. Practitioner checklist for self-hosted agent web search

1. **Measure engine survival from your actual deployment IP, and re-measure after image upgrades.**
   Half of candidate engines returned zero results from my IP; Startpage rejected SearXNG's HTTP
   client even when plain requests succeeded. Disable permanently dead engines so remaining failure
   entries carry signal.
2. **Keep at least three answering engines, with at least one preserving quoted phrases.**
   Cross-engine agreement is the cheapest relevance filter available; an engine that rewrites
   `"Mercury Insurance"` into the planet feeds confident bad leads to your agent.
3. **Down-weight high-availability, low-precision fallbacks.** Setting Bing to weight `0.3` lets it
   prevent empty results without outranking pages two other engines agree on.
4. **Expose `engines_answered` alongside `unresponsive_engines` in the tool output.** A 1-engine
   result is weak evidence, and an agent should know when quorum dropped.
5. **Do not forward `time_range` to general web search.** Put dates and years in query text, or
   route recency queries to `categories=news` (where Bing News supports `time_range`). If you must
   forward `time_range`, diff requested engines against `/config`'s `time_range_support` and report
   skipped engines explicitly. (Watch for the identical silent skip on **page 2+** for non-paging
   engines.)
6. **Never rely on borrowed keys.** SearXNG's stock Google CSE borrows a public key that rate-limits
   within minutes; bring your own key if you need Google results.

---

## Reproducing

```sh
cat > settings.yml <<'EOF'
use_default_settings: true
search:
  formats: [html, json]
server:
  secret_key: "local-only"
  limiter: false
EOF
docker run --rm -p 8888:8080 -v "$PWD/settings.yml:/etc/searxng/settings.yml:ro" searxng/searxng

python3 mix.py run --url http://localhost:8888    # 560 requests (~20 min); delete results/searches.jsonl to measure your own IP
python3 mix.py report                             # recomputes results/report.json offline
```

Files: [`queries.py`](queries.py), [`mix.py`](mix.py) (standard library only),
`results/searches.jsonl`, `results/config.json`, `results/report.json`.

---

## Related work

- **SearXNG docs & issues:** Search API `time_range` (https://docs.searxng.org/dev/search_api.html);
  Configured engines (https://docs.searxng.org/user/configured_engines.html); Engine overview
  `time_range_support` (https://docs.searxng.org/dev/engines/engine_overview.html); Issues #3243
  (https://github.com/searxng/searxng/issues/3243), #3400
  (https://github.com/searxng/searxng/issues/3400), #3115
  (https://github.com/searxng/searxng/issues/3115), #2698/#3358 (Bing time range), and Discussion
  #1559 (https://github.com/searxng/searxng/discussions/1559; the `return None` skip path); Open
  WebUI SearXNG guide
  (https://docs.openwebui.com/features/chat-conversations/web-search/providers/searxng/).
- **Metasearch & rank fusion:** Meng, Yu, Liu, *"Building efficient and effective metasearch
  engines"*, ACM Computing Surveys, 2002 (https://doi.org/10.1145/505282.505284); Dwork et al.,
  *"Rank aggregation methods for the Web"*, WWW 2001 (https://doi.org/10.1145/371920.372165);
  Lewandowski, 2014 (https://arxiv.org/abs/1405.2210).
