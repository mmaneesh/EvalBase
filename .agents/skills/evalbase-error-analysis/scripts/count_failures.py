"""Count a failure log, so the numbers in error analysis come from the file. Standard library only.

Usage:
  python scripts/count_failures.py evals/<feature-name>/failure-log.csv

Prints how many examples were read, how many have no note yet, and the count per failure type and per decision,
largest first. A row with failure_type "none" is an example with no problem found.
Exit codes: 0 every row has a note, 1 some rows have no note (error analysis is not done), 2 the file could not be
read or lacks a column.
"""
import csv
import sys
from collections import Counter

REQUIRED = {"case_id", "note", "failure_type", "decision"}


def summarize(rows):
    missing = [r["case_id"] for r in rows if not (r.get("note") or "").strip()]
    types = Counter((r.get("failure_type") or "").strip() or "(no type yet)" for r in rows)
    decisions = Counter((r.get("decision") or "").strip() for r in rows
                        if (r.get("failure_type") or "").strip() not in ("", "none"))
    return missing, types, decisions


def main(argv):
    if len(argv) != 2:
        print("error: usage: count_failures.py <failure-log.csv>")
        return 2
    try:
        with open(argv[1], newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            absent = REQUIRED - set(reader.fieldnames or [])
            if absent:
                print(f"error: {argv[1]} lacks column(s): {', '.join(sorted(absent))}")
                return 2
            rows = list(reader)
    except OSError as exc:
        print(f"error: {exc}")
        return 2
    missing, types, decisions = summarize(rows)
    print(f"examples read: {len(rows)}")
    print(f"examples with no note yet: {len(missing)}" + (f" ({', '.join(missing)})" if missing else ""))
    print("failure types (examples per type):")
    for name, n in sorted(types.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {name}: {n}")
    if decisions:
        print("decisions (examples per decision, failures only):")
        for name, n in sorted(decisions.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"  {name or '(no decision yet)'}: {n}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
