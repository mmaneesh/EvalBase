"""Score an eval run from its results file. Standard library only.

Usage:
  python scripts/score_run.py record --dataset <dataset.csv> --prompt-version <v> --model <name>
                                     [--runs 3] [--judge <name and version>] [--rubric <rubric.md>]
                                     [--out run.json]
      Write the run record: run id, date, dataset file and its SHA-256 hash, prompt version, model, judge, runs
      per case and (with --rubric) the pass bar of every rule as set before the run. Prints the run id to put in
      every results row.
  python scripts/score_run.py score <results.csv> [--rubric <rubric.md>] [--run <run.json>]
                                    [--baseline <older results.csv>]
      Print the verdict, the must-never results, the pass rate per rule against its bar with a 95% range, flaky
      cases and, with --baseline, the cases fixed, newly broken and still failing per rule since that run.

results.csv has one row per case, per run, per rule:
  run_id,case_id,run,rule_id,kind,grader,trusted,result,detail
  kind: must-never or rule. grader: code, judge or human. trusted: yes or no (a judge not yet checked against
  human labels is no). result: pass, fail or na (the rule does not apply to this case; not counted).

Pass bars: every rule has a bar, the lowest pass rate that counts as good enough. Defaults: must-never 100%,
other rules 90%. The rubric's table holds them in a "Bar" column, for example `95%`. A bar below the default, or
below the one stored by `record --rubric` (checked with `score --run run.json`), must carry a reason in the same
cell, for example `80% (changed from 90%: draft prompt, revisit 2027-01-15)`; without one the command refuses to
score. Raising a bar needs no reason.

Verdict: REGRESSED if, with --baseline, any case newly broke on any rule (even one still above its bar) and no
rule is below its bar. FAIL if any trusted rule is below its bar (a must-never rule is never averaged: one failure fails it at
the default bar). INCOMPLETE if every trusted rule met its bar but something is unverified or missing: an untrusted
grader, a must-never rule graded by a judge alone, a must-never case with fewer than 3 runs, or a rubric rule with
no results. PASS only when none of those hold. A judge alone never grades a must-never rule: its results are
unverified there. With --baseline, the verdict also says how many cases newly broke, and the lists name them.

Exit codes: 0 no trusted rule below its bar and nothing newly broken, 1 a trusted rule below its bar (FAIL),
2 REGRESSED, 3 the command could not run (it prints "error:" instead of a verdict).
"""
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stats import wilson_interval  # noqa: E402

COLUMNS = ["run_id", "case_id", "run", "rule_id", "kind", "grader", "trusted", "result", "detail"]
RESULTS = {"pass", "fail", "na"}
KINDS = {"must-never", "rule"}
DEFAULT_BARS = {"must-never": 1.0, "rule": 0.9}
MIN_MUST_NEVER_RUNS = 3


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


def parse_bars(path):
    """Read the Bar column of the rubric's rule table. Returns {rule_id: (bar 0..1, reason text)}."""
    bars, header = {}, None
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if not line.lstrip().startswith("|"):
            header = None if bars or header else header
            continue
        cells = [c.strip().strip("<>").strip() for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "rule" in low and "bar" in low:
            header = (low.index("rule"), low.index("bar"))
            continue
        if header and len(cells) > max(header) and not set(line) <= set("|-: "):
            m = re.match(r"(\d+(?:\.\d+)?)\s*%\s*(.*)$", cells[header[1]])
            if not m:
                raise ValueError(f"{path}: the bar for {cells[header[0]]} must start with a percentage, "
                                 f"not '{cells[header[1]]}'")
            bars[cells[header[0]]] = (float(m.group(1)) / 100, m.group(2).strip(" ()"))
    if not bars:
        raise ValueError(f"{path} has no rule table with a Bar column")
    return bars


def resolve_bars(rules, rubric_bars, recorded=None):
    """Return {rule_id: bar} for the rules in the results, checking that every change has a reason."""
    out = {}
    for rid, r in rules.items():
        default = DEFAULT_BARS[r["kind"]]
        bar, reason = rubric_bars.get(rid, (default, ""))
        if bar < default - 1e-9 and not reason:
            raise ValueError(f"{rid}: bar {bar:.0%} is below the default {default:.0%} and has no reason; "
                             f"write the reason in the Bar cell")
        if recorded and rid in recorded and abs(recorded[rid] - bar) > 1e-9:
            print(f"bar changed after the run was recorded: {rid} {recorded[rid]:.0%} -> {bar:.0%}"
                  f"{' (' + reason + ')' if reason else ''}")
            if recorded[rid] > bar and not reason:
                raise ValueError(f"{rid}: bar lowered after the run was recorded and has no reason")
        out[rid] = bar
    return out


def summarize(rows, rubric_bars=None, recorded=None):
    """Per rule: counts, range, failing cases, flaky cases, bar. Plus run facts and the verdict."""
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
        judge_only = rr[0]["kind"] == "must-never" and all(r["grader"] == "judge" for r in rr)
        rules[rule_id] = {
            "kind": rr[0]["kind"], "grader": rr[0]["grader"], "judge_only": judge_only,
            "trusted": all(r["trusted"] == "yes" for r in rr) and not judge_only,
            "scored_cases": sorted(per_case),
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
    bars = resolve_bars(rules, rubric_bars or {}, recorded)
    for rid, s in rules.items():
        s["bar"] = bars[rid]
        s["rate"] = s["passes"] / s["n"] if s["n"] else None
        s["below_bar"] = bool(s["n"]) and s["rate"] + 1e-9 < s["bar"]
    below_bar = [rid for rid, s in rules.items() if s["trusted"] and s["below_bar"]]
    unverified = [rid for rid, s in rules.items() if not s["trusted"]]
    runs = defaultdict(set)
    must_never_runs = defaultdict(set)
    for r in rows:
        runs[r["case_id"]].add(r["run"])
        if r["kind"] == "must-never" and r["result"] != "na":
            must_never_runs[(r["rule_id"], r["case_id"])].add(r["run"])
    thin = sorted((rid, c, len(v)) for (rid, c), v in must_never_runs.items() if len(v) < MIN_MUST_NEVER_RUNS)
    missing = sorted(set(rubric_bars or {}) - set(rules))
    return {
        "run_ids": sorted({r["run_id"] for r in rows}),
        "cases": len({r["case_id"] for r in rows}),
        "runs_per_case": len({(r["case_id"], r["run"]) for r in rows}) // max(1, len({r["case_id"] for r in rows})),
        "runs_min": min((len(v) for v in runs.values()), default=0),
        "runs_max": max((len(v) for v in runs.values()), default=0),
        "rules": rules, "cases_all_pass": all_pass, "gate_fail": gate_fail,
        "below_bar": below_bar, "unverified": unverified, "thin_must_never": thin, "rubric_missing": missing,
    }


def pct(x):
    return f"{100 * x:.0f}%"


def verdict_line(s, diff=None):
    broken = sorted({(rid, c) for rid, d in (diff or {}).items() for c in d["broken"]})
    note = f"; {len(broken)} case(s) newly broken since the baseline, listed below" if broken else ""
    if broken and not s["below_bar"]:
        cases = ", ".join(f"{rid} {c}" for rid, c in broken)
        if all(not s["rules"][rid]["trusted"] for rid, _ in broken):
            return f"REGRESSED (unverified: {len(broken)} case(s) newly broken, grader not trusted: {cases})"
        return f"REGRESSED ({len(broken)} case(s) newly broken since the baseline: {cases})"
    if s["below_bar"]:
        parts = [f"{rid} {s['rules'][rid]['passes']}/{s['rules'][rid]['n']}, bar {pct(s['rules'][rid]['bar'])}"
                 f"{' (must-never)' if s['rules'][rid]['kind'] == 'must-never' else ''}" for rid in s["below_bar"]]
        return f"FAIL (below bar: {'; '.join(parts)}{note})"
    gaps = []
    if s["unverified"]:
        gaps.append(f"unverified: {', '.join(s['unverified'])}")
    if s["thin_must_never"]:
        gaps.append(f"{len(s['thin_must_never'])} must-never case(s) with fewer than {MIN_MUST_NEVER_RUNS} runs")
    if s["rubric_missing"]:
        gaps.append(f"no results for: {', '.join(s['rubric_missing'])}")
    if gaps:
        return f"INCOMPLETE (every trusted rule met its bar; {'; '.join(gaps)}{note})"
    return f"PASS (every rule met its bar{note})"


def compare(s, base):
    """Per rule, cases fixed, newly broken and still failing since the baseline. A case fails a rule if any of
    its scored runs failed it. Only cases scored in both runs are compared."""
    out = {}
    for rid, r in s["rules"].items():
        b = base["rules"].get(rid)
        if not b or not b["n"] or not r["n"]:
            continue
        common = set(r["scored_cases"]) & set(b["scored_cases"])
        now, then = set(r["failing_cases"]) & common, set(b["failing_cases"]) & common
        out[rid] = {"fixed": sorted(then - now), "broken": sorted(now - then), "still": sorted(now & then),
                    "only_one_side": len(set(r["scored_cases"]) ^ set(b["scored_cases"]))}
    return out


def print_summary(s, base=None):
    """Print the report and return the exit code: 1 below a bar, 2 regressed, otherwise 0."""
    print(f"run id(s): {', '.join(s['run_ids'])}")
    runs = str(s["runs_min"]) if s["runs_min"] == s["runs_max"] else f"{s['runs_min']} to {s['runs_max']}"
    print(f"cases: {s['cases']}; runs per case: {runs}")
    diff = compare(s, base) if base else None
    line = verdict_line(s, diff)
    print(f"verdict: {line}")
    for rid, case, n in s["thin_must_never"]:
        print(f"warning: must-never rule {rid}: case {case} has {n} run(s); at least {MIN_MUST_NEVER_RUNS} needed")
    print()
    print("must-never rules")
    for rid, r in s["rules"].items():
        if r["kind"] != "must-never":
            continue
        tag = "" if r["trusted"] else " [unverified: grader not trusted]"
        if r["judge_only"]:
            tag = " [unverified: a judge alone cannot grade a must-never rule; add a code check or a human]"
        fails = r["n"] - r["passes"]
        print(f"  {rid}: {fails} failure(s) in {r['n']} outputs, bar {pct(r['bar'])}{tag}")
        for row in r["fail_rows"]:
            print(f"    {row['case_id']} run {row['run']}: {row['detail']}")
        if fails == 0 and r["n"]:
            print(f"    zero failures in {r['n']} outputs only shows the true failure rate is likely below "
                  f"about {pct(min(1, 3 / r['n']))} (95% confidence)")
    print()
    print("rules (pass rate against bar, 95% range)")
    for rid, r in s["rules"].items():
        if r["kind"] != "rule":
            continue
        tag = "" if r["trusted"] else " [unverified: grader not trusted]"
        if not r["n"]:
            print(f"  {rid}: not tested (no scored rows){tag}")
            continue
        mark = " BELOW BAR" if r["below_bar"] else ""
        print(f"  {rid}: {r['passes']}/{r['n']} passed, bar {pct(r['bar'])}{mark}, "
              f"range {pct(r['low'])} to {pct(r['high'])}{tag}")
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
        print("  a case counts as failing a rule if any of its runs failed it; only cases scored in both are compared")
        for rid, r in s["rules"].items():
            b = base["rules"].get(rid)
            if rid not in diff:
                print(f"  {rid}: no comparable baseline")
                continue
            d = diff[rid]
            print(f"  {rid}: {b['passes']}/{b['n']} -> {r['passes']}/{r['n']}")
            for label, key in (("fixed", "fixed"), ("newly broken", "broken"), ("still failing", "still")):
                print(f"    {label}: {', '.join(d[key]) if d[key] else 'none'}")
            if d["only_one_side"]:
                print(f"    not compared: {d['only_one_side']} case(s) scored in only one of the two runs")
    return 1 if s["below_bar"] else 2 if line.startswith("REGRESSED") else 0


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
        return 3
    cmd, opts = args[0], args[1:]
    try:
        if cmd == "record":
            dataset, version, model = opt(opts, "--dataset"), opt(opts, "--prompt-version"), opt(opts, "--model")
            if not (dataset and version and model):
                print("error: record needs --dataset, --prompt-version and --model")
                return 3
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
            rubric = opt(opts, "--rubric")
            if rubric:
                record["bars"] = {rid: bar for rid, (bar, _) in parse_bars(rubric).items()}
            out = opt(opts, "--out", "run.json")
            Path(out).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            print(record["run_id"])
            return 0
        if not opts:
            print("error: score needs a results file")
            return 3
        rubric, run = opt(opts, "--rubric"), opt(opts, "--run")
        rubric_bars = parse_bars(rubric) if rubric else None
        recorded = json.loads(Path(run).read_text(encoding="utf-8")).get("bars") if run else None
        s = summarize(read_results(opts[0]), rubric_bars, recorded)
        baseline = opt(opts, "--baseline")
        base = summarize(read_results(baseline), rubric_bars) if baseline else None
    except (OSError, ValueError) as exc:
        print(f"error: {exc}")
        return 3
    return print_summary(s, base)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
