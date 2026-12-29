"""Recompute every Codebase-2 summary table in Study 02 directly from data/.

Usage: python3 scripts/report.py
Standard library only; reads data/ relative to this script's parent directory.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
PHASES = ("A_unit+ci", "B_integration", "C_live_proof")


def _sum_dicts(dicts: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for d in dicts:
        for k, v in d.items():
            if isinstance(v, (int, float)):
                out[k] = out.get(k, 0) + int(v)
    return out


def _metrics(c: dict[str, int]) -> dict:
    tc = c.get("tool_calls", 0)
    ed = c.get("edits", 0)
    oc = c.get("out_chars", 0)
    sess = c.get("sessions", 0)
    pft = c.get("post_fail_edit_test", 0)
    pfp = c.get("post_fail_edit_prod", 0)
    pf = pft + pfp
    test_out = c.get("test_run_out_chars", 0) + c.get("test_read_out_chars", 0)
    live_mcp = c.get("live_mcp", 0)
    live_cmds = c.get("live_cmds", 0)
    return {
        "sessions": sess,
        "tool_calls": tc,
        "edits": ed,
        "test_edits": c.get("test_edits", 0),
        "test_edit_pct": round(100 * c.get("test_edits", 0) / ed, 1) if ed else 0.0,
        "test_out_pct": round(100 * test_out / oc, 1) if oc else 0.0,
        "test_runs_per_1k": round(1000 * c.get("test_runs", 0) / tc, 1) if tc else 0.0,
        "test_reads_per_1k": round(1000 * c.get("test_reads", 0) / tc, 1) if tc else 0.0,
        "live_mcp_per_1k": round(1000 * live_mcp / tc, 1) if tc else 0.0,
        "live_cmds_per_1k": round(1000 * live_cmds / tc, 1) if tc else 0.0,
        "live_total_per_1k": round(1000 * (live_mcp + live_cmds) / tc, 1) if tc else 0.0,
        "post_fail_edit_test": pft,
        "post_fail_total": pf,
        "post_fail_test_pct": round(100 * pft / pf, 1) if pf else None,
        "tokens_in_m_per_sess": round((c.get("tokens_in", 0) / 1e6) / sess, 2) if sess else 0.0,
        "tool_calls_per_sess": round(tc / sess, 1) if sess else 0.0,
    }


def main() -> None:
    activity = json.loads((DATA / "agent_activity_by_phase.json").read_text())

    print("=== AGENT ACTIVITY BY PHASE (POOLED) ===")
    for p in PHASES:
        rows = [activity[k] for k in activity if k.startswith(p + "/")]
        m = _metrics(_sum_dicts(rows))
        pf_s = f"{m['post_fail_edit_test']}/{m['post_fail_total']} ({m['post_fail_test_pct']}%)" if m["post_fail_total"] else "n/a"
        print(
            f"{p:14s} sess={m['sessions']:4d} tc={m['tool_calls']:6d} | "
            f"test_ed={m['test_edits']}/{m['edits']} ({m['test_edit_pct']}%) | "
            f"test_out={m['test_out_pct']}% | trun/1k={m['test_runs_per_1k']} tread/1k={m['test_reads_per_1k']} | "
            f"mcp/1k={m['live_mcp_per_1k']} cmd/1k={m['live_cmds_per_1k']} live_tot/1k={m['live_total_per_1k']} | "
            f"post_fail_test={pf_s} | tok/sess={m['tokens_in_m_per_sess']}M tc/sess={m['tool_calls_per_sess']}"
        )

    print("\n=== AGENT ACTIVITY BY PHASE (CLAUDE CODE ONLY) ===")
    for p in PHASES:
        m = _metrics(activity[f"{p}/claude"])
        pf_s = f"{m['post_fail_edit_test']}/{m['post_fail_total']} ({m['post_fail_test_pct']}%)" if m["post_fail_total"] else "n/a"
        print(
            f"{p:14s} sess={m['sessions']:4d} tc={m['tool_calls']:6d} | "
            f"test_ed={m['test_edits']}/{m['edits']} ({m['test_edit_pct']}%) | "
            f"test_out={m['test_out_pct']}% | trun/1k={m['test_runs_per_1k']} tread/1k={m['test_reads_per_1k']} | "
            f"mcp/1k={m['live_mcp_per_1k']} cmd/1k={m['live_cmds_per_1k']} live_tot/1k={m['live_total_per_1k']} | "
            f"post_fail_test={pf_s} | tok/sess={m['tokens_in_m_per_sess']}M tc/sess={m['tool_calls_per_sess']}"
        )

    print("\n=== AGENT ACTIVITY BY PHASE (CODEX ONLY) ===")
    for p in PHASES:
        m = _metrics(activity[f"{p}/codex"])
        pf_s = f"{m['post_fail_edit_test']}/{m['post_fail_total']} ({m['post_fail_test_pct']}%)" if m["post_fail_total"] else "n/a"
        print(
            f"{p:14s} sess={m['sessions']:4d} tc={m['tool_calls']:6d} | "
            f"test_ed={m['test_edits']}/{m['edits']} ({m['test_edit_pct']}%) | "
            f"test_out={m['test_out_pct']}% | trun/1k={m['test_runs_per_1k']} tread/1k={m['test_reads_per_1k']} | "
            f"mcp/1k={m['live_mcp_per_1k']} cmd/1k={m['live_cmds_per_1k']} live_tot/1k={m['live_total_per_1k']} | "
            f"post_fail_test={pf_s} | tok/sess={m['tokens_in_m_per_sess']}M tc/sess={m['tool_calls_per_sess']}"
        )

    print("\n=== GIT WEEKLY CHURN (LAST 6 WEEKS) ===")
    with (DATA / "git_weekly.csv").open() as f:
        grows = list(csv.DictReader(f))
    for r in grows[-6:]:
        c = int(r["commits"])
        t = int(r["test_only_commits"]) + int(r["mixed_commits"])
        pct = round(100 * t / c, 1) if c else 0.0
        print(
            f"{r['week']} commits={c:3d} touch_test={t:3d} ({pct:4.1f}%) "
            f"test_churn_share={float(r['test_share_of_churn'])*100:4.1f}% "
            f"prod=+{r['prod_add']}/-{r['prod_del']} test=+{r['test_add']}/-{r['test_del']}"
        )

    print("\n=== HOSTED CI SUMMARY ===")
    with (DATA / "ci_runs_by_month.csv").open() as f:
        crows = list(csv.DictReader(f))
    total_all = sum(int(r["runs"]) for r in crows)
    ci_mo = [r for r in crows if r["workflow"] == "ci.yml" and "2026-03" <= r["month"] <= "2026-10"]
    ci_all = [r for r in crows if r["workflow"] == "ci.yml"]
    nightly = [r for r in crows if r["workflow"] == "nightly.yml"]
    print(f"All workflows total runs: {total_all}")
    print(
        f"ci.yml (Mar-Oct 2026): {sum(int(r['success']) for r in ci_mo)} succeeded / "
        f"{sum(int(r['runs']) for r in ci_mo)} runs ({sum(int(r['failure']) for r in ci_mo)} failed)"
    )
    print(
        f"ci.yml (all months):   {sum(int(r['success']) for r in ci_all)} succeeded / "
        f"{sum(int(r['runs']) for r in ci_all)} runs"
    )
    print(
        f"nightly.yml:           {sum(int(r['success']) for r in nightly)} succeeded / "
        f"{sum(int(r['runs']) for r in nightly)} runs ({sum(int(r['failure']) for r in nightly)} failed)"
    )


if __name__ == "__main__":
    main()
