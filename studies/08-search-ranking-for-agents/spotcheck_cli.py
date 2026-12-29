#!/usr/bin/env python3
"""Interactive blind human audit for Study 08 judge labels.

Reads the 43 blind (request, listing) pairs from data/spotcheck.json without showing either
GLM 5.3's label or the second-model audit's grade, prompts a human to grade each pair 0-3,
and saves incrementally to data/spotcheck_human.json. Safe to Ctrl-C and resume anytime.

Usage: python3 spotcheck_cli.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SRC = DATA / "spotcheck.json"
OUT = DATA / "spotcheck_human.json"

RUBRIC = """Grade scale (judge strictly from the listing text):
  3 = clearly what was asked for; every stated must-have is evidenced
  2 = right kind of thing, but a stated preference is not evidenced or only partly met
  1 = loosely related, not what was asked for
  0 = not relevant, or violates an explicit exclusion
Commands: 0/1/2/3 to grade | s to skip | q to save & quit"""


def main() -> None:
    src = json.loads(SRC.read_text())["rows"]
    if OUT.exists():
        data = json.loads(OUT.read_text())
        rows = data["rows"]
    else:
        rows = [
            {
                "qid": r["qid"],
                "request": r["request"],
                "cid": r["cid"],
                "text": r["text"],
                "mine": None,
                "note": "",
            }
            for r in src
        ]
        data = {
            "method": (
                "Same 43 pairs as data/spotcheck.json (15+5 English queries drawn with seeds 7 and 8; "
                "one listing per grade the judge used). Graded blind by a human from listing text alone."
            ),
            "rows": rows,
        }

    done = sum(r["mine"] is not None for r in rows)
    print(f"\nStudy 08 blind human spot-check ({done}/{len(rows)} graded)\n")
    print(RUBRIC)

    for idx, row in enumerate(rows, 1):
        if row["mine"] is not None:
            continue
        print("\n" + "=" * 76)
        print(f"[{idx}/{len(rows)}] {row['qid']}  |  listing {row['cid']}")
        print(f"REQUEST: {row['request']}")
        print("-" * 76)
        print(row["text"])
        print("-" * 76)
        while True:
            ans = input("Grade (0/1/2/3, s=skip, q=quit): ").strip().lower()
            if ans == "q":
                OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
                print(f"Saved progress ({sum(r['mine'] is not None for r in rows)}/{len(rows)}) to {OUT}.")
                return
            if ans == "s":
                break
            if ans in ("0", "1", "2", "3"):
                note = input("Optional short note (Enter to skip): ").strip()
                row["mine"] = int(ans)
                row["note"] = note
                OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
                break
            print("Enter 0, 1, 2, 3, s, or q.")

    done = sum(r["mine"] is not None for r in rows)
    print(f"\nComplete: {done}/{len(rows)} graded and saved to {OUT}.")
    print("Run `python3 run.py report` to compute human-vs-judge agreement and Cohen's kappa.")


if __name__ == "__main__":
    main()
