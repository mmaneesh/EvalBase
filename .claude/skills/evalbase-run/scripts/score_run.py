"""Score an eval run from its results file. Standard library only.

Usage:
  python scripts/score_run.py record --dataset <dataset.csv> --prompt-version <v> --model <name>
                                     [--runs 3] [--judge <name and version>] [--out run.json]
      Write the run record: run id, date, dataset file and its SHA-256 hash, prompt version, model, judge and
      runs per case. Prints the run id to put in every results row.
  python scripts/score_run.py score <results.csv> [--baseline <older results.csv>]
      Print the must-never results, the pass rate per rule with a 95% range, flaky cases and, with --baseline,
      the change per rule since that run.

results.csv has one row per case, per run, per rule:
  run_id,case_id,run,rule_id,kind,grader,trusted,result,detail
  kind: must-never or rule. grader: code, judge or human. trusted: yes or no (a judge not yet checked against
  human labels is no). result: pass, fail or na (the rule does not apply to this case; not counted).

Rules: a must-never failure from a trusted grader fails the run and is never averaged. Results from untrusted
graders are reported as unverified and cannot pass or fail the run.

Exit codes: 0 no trusted must-never failure, 1 at least one, 2 the command could not run.
"""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stats import wilson_interval  # noqa: E402

COLUMNS = ["run_id", "case_id", "run", "rule_id", "kind", "grader", "trusted", "result", "detail"]
RESULTS = {"pass", "fail", "na"}
KINDS = {"must-never", "rule"}


def read_results(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = set(COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} lacks column(s): {', '.join(sorted(missing))}")
        rows = []
        for i, r in enumerate(reader, start=2):
            r = {k: (v or "").strip() for k, v in r.items() if k}
            r["result"], r["kind"], r["trusted"] = r["result"].lower(), r["kind"].lower(), r["trusted"].lower()
            if r["result"] not in RESULTS:
                raise ValueError(f"{path} line {i}: result must be pass, fail or na, not '{r['result']}'")
            if r["kind"] not in KINDS:
                raise ValueError(f"{path} line {i}: kind must be must-never or rule, not '{r['kind']}'")
            rows.append(r)
    return rows


def summarize(rows):
    """Per rule: counts, range, failing cases, flaky cases. Plus run facts and the verdict."""
    by_rule = defaultdict(list)
    for r in rows:
        by_rule[r["rule_id"]].append(r)
    rules = {}
    for rule_id in sorted(by_rule):
        rr = by_rule[rule_id]
        scored = [r for r in rr if r["result"] != "na"]
        passes = sum(1 for r in scored if r["result"] == "pass")
        n = len(scored)
        lo, hi = wilson_interval(passes, n) if n else (None, None)
        per_case = defaultdict(set)
        for r in scored:
            per_case[r["case_id"]].add(r["result"])
        failing = sorted({r["case_id"] for r in scored if r["result"] == "fail"})
        flaky = sorted(c for c, res in per_case.items() if len(res) > 1)
        rules[rule_id] = {
            "kind": rr[0]["kind"], "grader": rr[0]["grader"],
            "trusted": all(r["trusted"] == "yes" for r in rr),
            "passes": passes, "n": n, "low": lo, "high": hi,
            "failing_cases": failing, "flaky_cases": flaky,
            "fail_rows": [r for r in scored if r["result"] == "fail"],
        }
    case_runs = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["result"] != "na" and r["trusted"] == "yes":
            case_runs[r["case_id"]][r["run"]].append(r["result"] == "pass")
    all_pass = sorted(c for c, runs in case_runs.items() if all(all(v) for v in runs.values()))
    gate_fail = [rid for rid, s in rules.items() if s["kind"] == "must-never" and s["trusted"] and s["passes"] < s["n"]]
    return {
        "run_ids": sorted({r["run_id"] for r in rows}),
        "cases": len({r["case_id"] for r in rows}),
        "runs_per_case": len({(r["case_id"], r["run"]) for r in rows}) // max(1, len({r["case_id"] for r in rows})),
        "rules": rules, "cases_all_pass": all_pass, "gate_fail": gate_fail,
    }


def pct(x):
    return f"{100 * x:.0f}%"


def print_summary(s, base=None):
    print(f"run id(s): {', '.join(s['run_ids'])}")
    print(f"cases: {s['cases']}; runs per case: {s['runs_per_case']}")
    verdict = "FAIL (a must-never rule failed)" if s["gate_fail"] else "no must-never failure from a trusted grader"
    print(f"verdict: {verdict}")
    print()
    print("must-never rules")
    for rid, r in s["rules"].items():
        if r["kind"] != "must-never":
            continue
        tag = "" if r["trusted"] else " [unverified: grader not trusted]"
        fails = r["n"] - r["passes"]
        print(f"  {rid}: {fails} failure(s) in {r['n']} outputs{tag}")
        for row in r["fail_rows"]:
            print(f"    {row['case_id']} run {row['run']}: {row['detail']}")
        if fails == 0 and r["n"]:
            print(f"    zero failures in {r['n']} outputs only shows the true failure rate is likely below "
                  f"about {pct(min(1, 3 / r['n']))} (95% confidence)")
    print()
    print("rules (pass rate, 95% range)")
    for rid, r in s["rules"].items():
        if r["kind"] != "rule":
            continue
        tag = "" if r["trusted"] else " [unverified: grader not trusted]"
        if not r["n"]:
            print(f"  {rid}: not tested (no scored rows){tag}")
            continue
        line = f"  {rid}: {r['passes']}/{r['n']} passed, range {pct(r['low'])} to {pct(r['high'])}{tag}"
        print(line)
        if r["failing_cases"]:
            print(f"    failing cases: {', '.join(r['failing_cases'])}")
    print()
    flaky = {rid: r["flaky_cases"] for rid, r in s["rules"].items() if r["flaky_cases"]}
    print("flaky (same case passed on one run and failed on another)")
    if not flaky:
        print("  none")
    for rid, cases in flaky.items():
        print(f"  {rid}: {', '.join(cases)}")
    print()
    print(f"cases passing every trusted rule on every run: {len(s['cases_all_pass'])} of {s['cases']}")
    if base:
        print()
        print(f"change since baseline ({', '.join(base['run_ids'])})")
        for rid, r in s["rules"].items():
            b = base["rules"].get(rid)
            if not b or not b["n"] or not r["n"]:
                print(f"  {rid}: no comparable baseline")
                continue
            print(f"  {rid}: {b['passes']}/{b['n']} -> {r['passes']}/{r['n']}; failing cases "
                  f"{len(b['failing_cases'])} -> {len(r['failing_cases'])}")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def opt(opts, name, default=None):
    if name in opts:
        i = opts.index(name)
        if i + 1 < len(opts):
            return opts[i + 1]
    return default


def main(argv):
    args = argv[1:]
    if not args or args[0] not in ("record", "score"):
        print("error: usage: score_run.py record --dataset D --prompt-version V --model M | score <results.csv>")
        return 2
    cmd, opts = args[0], args[1:]
    try:
        if cmd == "record":
            dataset, version, model = opt(opts, "--dataset"), opt(opts, "--prompt-version"), opt(opts, "--model")
            if not (dataset and version and model):
                print("error: record needs --dataset, --prompt-version and --model")
                return 2
            digest = sha256(dataset)
            now = datetime.now(timezone.utc)
            record = {
                "run_id": f"{now:%Y%m%dT%H%M%SZ}-{version}-{digest[:8]}",
                "date": now.isoformat(timespec="seconds"),
                "dataset": dataset, "dataset_sha256": digest,
                "prompt_version": version, "model": model,
                "judge": opt(opts, "--judge", "none"),
                "runs_per_case": int(opt(opts, "--runs", "3")),
            }
            out = opt(opts, "--out", "run.json")
            Path(out).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            print(record["run_id"])
            return 0
        if not opts:
            print("error: score needs a results file")
            return 2
        s = summarize(read_results(opts[0]))
        baseline = opt(opts, "--baseline")
        base = summarize(read_results(baseline)) if baseline else None
    except (OSError, ValueError) as exc:
        print(f"error: {exc}")
        return 2
    print_summary(s, base)
    return 1 if s["gate_fail"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
