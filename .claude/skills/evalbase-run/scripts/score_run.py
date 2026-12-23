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

Exit codes: 0 PASS (or INCOMPLETE without --strict), 1 FAIL (or INCOMPLETE with --strict), 2 REGRESSED, 3 could not run.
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
GRADERS = {"code", "judge", "human"}
DEFAULT_BARS = {"must-never": 1.0, "rule": 0.9}
MIN_MUST_NEVER_RUNS = 3


def read_dataset_plan(path):
    """Read unique case_id values and optional per-case applicable rules from a .csv or .jsonl dataset."""
    p = Path(path)
    cases = []
    case_rules = {}

    def _parse_rules(val):
        raw = (val or "").strip()
        if not raw or raw.lower() == "all":
            return None
        return [tok for tok in re.split(r"[,;\s]+", raw) if tok]

    if p.suffix.lower() == ".jsonl":
        for i, line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), start=1):
            if not line.strip():
                continue
            obj = json.loads(line)
            cid = str(obj.get("case_id", "")).strip()
            if not cid:
                raise ValueError(f"{path} line {i}: missing case_id")
            if cid not in cases:
                cases.append(cid)
            rlist = obj.get("rules")
            if isinstance(rlist, list) and rlist:
                case_rules[cid] = [str(x).strip() for x in rlist if str(x).strip()]
            elif isinstance(rlist, str):
                parsed = _parse_rules(rlist)
                if parsed is not None:
                    case_rules[cid] = parsed
    else:
        with open(p, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if "case_id" not in (reader.fieldnames or []):
                raise ValueError(f"{path} lacks column: case_id")
            for i, r in enumerate(reader, start=2):
                cid = (r.get("case_id") or "").strip()
                if not cid:
                    raise ValueError(f"{path} line {i}: empty case_id")
                if cid not in cases:
                    cases.append(cid)
                parsed = _parse_rules(r.get("rules"))
                if parsed is not None:
                    case_rules[cid] = parsed
    return cases, case_rules


def read_dataset_cases(path):
    """Read unique case_id values from a .csv or .jsonl dataset."""
    return read_dataset_plan(path)[0]


def read_dataset_sources(path):
    """Read optional {case_id: source} from a .csv or .jsonl dataset."""
    p = Path(path)
    sources = {}
    if p.suffix.lower() == ".jsonl":
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            cid = str(obj.get("case_id", "")).strip()
            src = str(obj.get("source", "")).strip().lower()
            if cid and src:
                sources[cid] = src
    else:
        with open(p, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if "source" not in (reader.fieldnames or []):
                return {}
            for r in reader:
                cid = (r.get("case_id") or "").strip()
                src = (r.get("source") or "").strip().lower()
                if cid and src:
                    sources[cid] = src
    return sources


def read_results(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = set(COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} lacks column(s): {', '.join(sorted(missing))}")
        rows = []
        seen = set()
        for i, r in enumerate(reader, start=2):
            r = {k: (v or "").strip() for k, v in r.items() if k}
            r["result"], r["kind"], r["grader"], r["trusted"] = (
                r["result"].lower(), r["kind"].lower(), r["grader"].lower(), r["trusted"].lower()
            )
            if r["result"] not in RESULTS:
                raise ValueError(f"{path} line {i}: result must be pass, fail or na, not '{r['result']}'")
            if r["kind"] not in KINDS:
                raise ValueError(f"{path} line {i}: kind must be must-never or rule, not '{r['kind']}'")
            if r["grader"] not in GRADERS:
                raise ValueError(f"{path} line {i}: grader must be code, judge or human, not '{r['grader']}'")
            key = (r["case_id"], r["run"], r["rule_id"])
            if key in seen:
                raise ValueError(f"{path} line {i}: duplicate row for {r['case_id']} run {r['run']} {r['rule_id']}")
            seen.add(key)
            rows.append(r)
    if not rows:
        raise ValueError(f"{path} has no result rows")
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


def parse_kinds(path):
    """Read the Kind column of the rubric's rule table if present. Returns {rule_id: kind}."""
    kinds, header = {}, None
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if not line.lstrip().startswith("|"):
            header = None if kinds or header else header
            continue
        cells = [c.strip().strip("<>").strip() for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "rule" in low and "kind" in low:
            header = (low.index("rule"), low.index("kind"))
            continue
        if header and len(cells) > max(header) and not set(line) <= set("|-: "):
            k = cells[header[1]].lower()
            if k in KINDS:
                kinds[cells[header[0]]] = k
    return kinds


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


def summarize(rows, rubric_bars=None, recorded=None, planned_cases=None, planned_runs=None,
              strict_unexpected=False, expected_run_id=None, rubric_kinds=None, planned_case_rules=None,
              planned_case_runs=None, case_sources=None, has_run=False):
    """Per rule: counts, range, failing cases, flaky cases, bar. Plus run facts and the verdict."""
    case_rules = planned_case_rules or {}

    def rule_applies(cid, rid):
        return not case_rules or cid not in case_rules or rid in case_rules[cid]

    by_rule = defaultdict(list)
    for r in rows:
        if r["result"] != "na" and not rule_applies(r["case_id"], r["rule_id"]):
            raise ValueError(f"out-of-scope {r['result']} row for {r['case_id']} {r['rule_id']} (not in planned rules)")
        by_rule[r["rule_id"]].append(r)
    rules = {}
    effective_kinds = dict(rubric_kinds or {})
    for rule_id in sorted(by_rule):
        rr = by_rule[rule_id]
        kind = effective_kinds.get(rule_id) or rr[0]["kind"]
        scored = [r for r in rr if r["result"] != "na"]
        passes = sum(1 for r in scored if r["result"] == "pass")
        n = len(scored)
        lo, hi = wilson_interval(passes, n) if n else (None, None)
        per_case = defaultdict(set)
        for r in scored:
            per_case[r["case_id"]].add(r["result"])
        failing = sorted({r["case_id"] for r in scored if r["result"] == "fail"})
        flaky = sorted(c for c, res in per_case.items() if len(res) > 1)
        judge_on_must_never = kind == "must-never" and any(r["grader"] == "judge" for r in (scored or rr))
        confirmed_fails = [
            r for r in scored
            if r["result"] == "fail" and r["trusted"] == "yes"
            and not (kind == "must-never" and r["grader"] == "judge")
        ]
        rules[rule_id] = {
            "kind": kind, "grader": rr[0]["grader"], "judge_on_must_never": judge_on_must_never,
            "trusted": all(r["trusted"] == "yes" for r in rr) and not judge_on_must_never,
            "confirmed_fails": len(confirmed_fails),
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
    gate_fail = [rid for rid, s in rules.items()
                 if s["kind"] == "must-never" and (s["confirmed_fails"] > 0 or (s["trusted"] and s["passes"] < s["n"]))]
    bars = resolve_bars(rules, rubric_bars or {}, recorded)
    for rid, s in rules.items():
        s["bar"] = bars[rid]
        s["rate"] = s["passes"] / s["n"] if s["n"] else None
        must_never_failed = s["kind"] == "must-never" and (s["confirmed_fails"] > 0 or (s["trusted"] and s["passes"] < s["n"]))
        confirmed_bound_fail = bool(s["n"]) and (
            must_never_failed or ((s["n"] - s["confirmed_fails"]) / s["n"] + 1e-9 < s["bar"])
        )
        s["below_bar"] = bool(s["n"]) and (
            must_never_failed or (s["rate"] + 1e-9 < s["bar"] if s["trusted"] else confirmed_bound_fail)
        )
    below_bar = [rid for rid, s in rules.items() if s["below_bar"] and (s["trusted"] or s["confirmed_fails"] > 0)]
    unverified = [rid for rid, s in rules.items() if not s["trusted"]]
    all_na = sorted(rid for rid, s in rules.items() if s["n"] == 0)
    na_without_basis = [(r["case_id"], r["run"], r["rule_id"]) for r in rows if r["result"] == "na" and not r["detail"]]
    runs = defaultdict(set)
    must_never_runs = defaultdict(set)
    cells = {(r["case_id"], r["run"], r["rule_id"]) for r in rows}
    for r in rows:
        runs[r["case_id"]].add(r["run"])
        r_kind = effective_kinds.get(r["rule_id"], r["kind"])
        if r_kind == "must-never" and r["result"] != "na":
            must_never_runs[(r["rule_id"], r["case_id"])].add(r["run"])
    min_mn_runs = max(MIN_MUST_NEVER_RUNS, planned_runs or 0)
    thin = sorted((rid, c, len(v)) for (rid, c), v in must_never_runs.items() if len(v) < min_mn_runs)
    must_never_all_na = sorted(
        (rid, c)
        for rid, s in rules.items()
        if s["kind"] == "must-never"
        for c in (planned_cases if planned_cases else sorted(runs))
        if rule_applies(c, rid)
        and any(r["rule_id"] == rid and r["case_id"] == c for r in rows)
        and not must_never_runs.get((rid, c))
    )
    missing = sorted(set(rubric_bars or {}) - set(rules))
    unexpected_rules = sorted(set(rules) - set(rubric_bars)) if rubric_bars else []
    missing_cases = sorted(set(planned_cases) - {r["case_id"] for r in rows}) if planned_cases else []
    unexpected_cases = sorted({r["case_id"] for r in rows} - set(planned_cases)) if planned_cases else []
    if strict_unexpected and unexpected_cases:
        raise ValueError(f"unexpected case(s) not in planned dataset: {', '.join(unexpected_cases)}")
    if strict_unexpected and unexpected_rules:
        raise ValueError(f"unexpected rule(s) not in rubric: {', '.join(unexpected_rules)}")
    thin_cases = []
    if planned_runs or planned_case_runs:
        target_cases = planned_cases if planned_cases else sorted(runs)
        for c in target_cases:
            c_target = (planned_case_runs or {}).get(c, planned_runs)
            if not c_target:
                continue
            valid_runs = {str(i) for i in range(1, c_target + 1)}
            bad_runs = sorted(rn for rn in runs.get(c, set()) if rn not in valid_runs)
            if bad_runs:
                raise ValueError(f"unexpected repetition(s) outside planned 1..{c_target}: {c} run {bad_runs[0]}")
            if len(runs.get(c, set())) < c_target:
                thin_cases.append((c, len(runs.get(c, set()))))
        if not planned_cases and planned_runs:
            valid_runs = {str(i) for i in range(1, planned_runs + 1)}
            unexpected_runs = sorted({(r["case_id"], r["run"]) for r in rows if r["run"] not in valid_runs})
            if unexpected_runs:
                bad = ", ".join(f"{c} run {rn}" for c, rn in unexpected_runs[:5])
                raise ValueError(f"unexpected repetition(s) outside planned 1..{planned_runs}: {bad}")
        thin_cases.sort()
    missing_cells = 0
    if planned_cases or planned_runs or planned_case_runs:
        expected_cases = planned_cases if planned_cases else sorted(runs)
        expected_rules = sorted(rubric_bars) if rubric_bars else sorted(rules)
        for c in expected_cases:
            c_target = (planned_case_runs or {}).get(c, planned_runs)
            c_runs = [str(i) for i in range(1, c_target + 1)] if c_target else sorted(runs.get(c, set()))
            c_rules = [rid for rid in expected_rules if rule_applies(c, rid)]
            for rn in c_runs:
                for rid in c_rules:
                    if (c, rn, rid) not in cells:
                        missing_cells += 1
    run_ids = sorted({r["run_id"] for r in rows})
    run_id_mismatch = bool(expected_run_id) and run_ids != [expected_run_id]
    sources_present = set((case_sources or {}).values())
    all_synthetic = bool(sources_present) and "real" not in sources_present
    source_split = {}
    if "real" in sources_present and "synthetic" in sources_present:
        for rid in sorted(by_rule):
            real_rows = [r for r in by_rule[rid] if r["result"] != "na" and case_sources.get(r["case_id"]) == "real"]
            syn_rows = [r for r in by_rule[rid] if r["result"] != "na" and case_sources.get(r["case_id"]) == "synthetic"]
            source_split[rid] = (
                sum(1 for r in real_rows if r["result"] == "pass"), len(real_rows),
                sum(1 for r in syn_rows if r["result"] == "pass"), len(syn_rows),
            )
    return {
        "run_ids": run_ids,
        "run_id_mismatch": run_id_mismatch,
        "expected_run_id": expected_run_id,
        "cases": len({r["case_id"] for r in rows}),
        "runs_per_case": len({(r["case_id"], r["run"]) for r in rows}) // max(1, len({r["case_id"] for r in rows})),
        "runs_min": min((len(v) for v in runs.values()), default=0),
        "runs_max": max((len(v) for v in runs.values()), default=0),
        "rules": rules, "cases_all_pass": all_pass, "gate_fail": gate_fail,
        "below_bar": below_bar, "unverified": unverified, "thin_must_never": thin,
        "min_must_never_runs": min_mn_runs, "must_never_all_na": must_never_all_na, "rubric_missing": missing,
        "all_na": all_na, "na_without_basis": na_without_basis,
        "missing_cases": missing_cases, "unexpected_cases": unexpected_cases,
        "unexpected_rules": unexpected_rules, "thin_cases": thin_cases, "missing_cells": missing_cells,
        "all_synthetic": all_synthetic, "source_split": source_split,
        "source_unverified": bool(case_sources) and not expected_run_id,
        "has_run": has_run or bool(expected_run_id),
    }


def pct(x):
    return f"{100 * x:.0f}%"


def coverage_gaps(s):
    gaps = []
    if s["unverified"]:
        gaps.append(f"unverified: {', '.join(s['unverified'])}")
    if s["thin_must_never"]:
        gaps.append(f"{len(s['thin_must_never'])} must-never case(s) with fewer than {s['min_must_never_runs']} runs")
    if s.get("must_never_all_na"):
        gaps.append(f"{len(s['must_never_all_na'])} must-never case(s) scored only na")
    if s["thin_cases"]:
        gaps.append(f"{len(s['thin_cases'])} case(s) below planned runs")
    if s["missing_cases"]:
        gaps.append(f"missing cases: {', '.join(s['missing_cases'])}")
    if s["unexpected_cases"]:
        gaps.append(f"unexpected cases: {', '.join(s['unexpected_cases'])}")
    if s["unexpected_rules"]:
        gaps.append(f"unexpected rules: {', '.join(s['unexpected_rules'])}")
    if s["rubric_missing"]:
        gaps.append(f"no results for: {', '.join(s['rubric_missing'])}")
    if s["all_na"]:
        gaps.append(f"all-na (no scored outputs): {', '.join(s['all_na'])}")
    if s["missing_cells"]:
        gaps.append(f"{s['missing_cells']} missing case/run/rule cell(s)")
    if s["na_without_basis"]:
        gaps.append(f"{len(s['na_without_basis'])} na row(s) without recorded basis")
    if s.get("run_id_mismatch"):
        gaps.append(f"run_id mismatch (expected {s['expected_run_id']})")
    return gaps


def verdict_line(s, diff=None):
    broken = sorted({(rid, c) for rid, d in (diff or {}).items() for c in d["broken"]})
    note = f"; {len(broken)} case(s) newly broken since the baseline, listed below" if broken else ""
    gaps = coverage_gaps(s)
    gap_note = f"; missing coverage: {'; '.join(gaps)}" if gaps else ""
    if broken and not s["below_bar"]:
        cases = ", ".join(f"{rid} {c}" for rid, c in broken)
        if all(not s["rules"][rid]["trusted"] for rid, _ in broken):
            return f"REGRESSED (unverified: {len(broken)} case(s) newly broken, grader not trusted: {cases}{gap_note})"
        return f"REGRESSED ({len(broken)} case(s) newly broken since the baseline: {cases}{gap_note})"
    if s["below_bar"]:
        parts = [f"{rid} {s['rules'][rid]['passes']}/{s['rules'][rid]['n']}, bar {pct(s['rules'][rid]['bar'])}"
                 f"{' (must-never)' if s['rules'][rid]['kind'] == 'must-never' else ''}" for rid in s["below_bar"]]
        return f"FAIL (below bar: {'; '.join(parts)}{note}{gap_note})"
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


def _print_failure_rows(heading, failures):
    if not failures:
        return
    print(heading)
    for rid, frows in failures:
        by_case = defaultdict(list)
        for row in frows:
            by_case[row["case_id"]].append(row)
        for cid, crows in by_case.items():
            runs_s = ", ".join(row["run"] for row in crows)
            label = f"run {runs_s}" if len(crows) == 1 else f"runs {runs_s}"
            details = "; ".join(dict.fromkeys(row["detail"] for row in crows if row["detail"])) or "failed"
            print(f"  {rid} {cid} ({label}): {details}")


def print_summary(s, base=None, strict=False):
    """Print the report and return the exit code: 1 FAIL (or INCOMPLETE with --strict), 2 REGRESSED, 0 otherwise."""
    print(f"run id(s): {', '.join(s['run_ids'])}")
    runs = str(s["runs_min"]) if s["runs_min"] == s["runs_max"] else f"{s['runs_min']} to {s['runs_max']}"
    print(f"cases: {s['cases']}; runs per case: {runs}")
    diff = compare(s, base) if base else None
    line = verdict_line(s, diff)
    print(f"verdict: {line}")
    trusted_failures, unverified_failures = [], []
    for rid, r in s["rules"].items():
        if not r["fail_rows"]:
            continue
        t_rows = [row for row in r["fail_rows"]
                  if row["trusted"] == "yes" and not (r["kind"] == "must-never" and row["grader"] == "judge")]
        u_rows = [row for row in r["fail_rows"]
                  if not (row["trusted"] == "yes" and not (r["kind"] == "must-never" and row["grader"] == "judge"))]
        if t_rows:
            trusted_failures.append((rid, t_rows))
        if u_rows:
            unverified_failures.append((rid, u_rows))
    _print_failure_rows("failures seen", trusted_failures)
    _print_failure_rows("reported by an unverified grader (check by hand)", unverified_failures)
    thin_by_rule = defaultdict(list)
    for rid, case, _n in s["thin_must_never"]:
        thin_by_rule[rid].append(case)
    if thin_by_rule or s["thin_cases"] or s["na_without_basis"]:
        print("coverage gaps")
        for rid, cases in thin_by_rule.items():
            print(f"  {rid}: {len(cases)} case(s) with fewer than {s['min_must_never_runs']} runs ({', '.join(cases)})")
        for case, n in s["thin_cases"]:
            print(f"  warning: case {case} has {n} run(s), below planned runs")
        if s["na_without_basis"]:
            print(f"  warning: {len(s['na_without_basis'])} na row(s) have no recorded basis in detail")
    if s["runs_min"] == 1 and s["runs_max"] == 1:
        if trusted_failures:
            print("Each case ran once. Failures above were observed. Passes are not yet proof.")
        else:
            print("Each case ran once. Passes are not yet proof.")
    if s.get("source_unverified"):
        print("warning: source labels are unverified without --run")
    if not s.get("has_run"):
        print("note: missing cases are not checked without --run")
    print()
    print("must-never rules")
    for rid, r in s["rules"].items():
        if r["kind"] != "must-never":
            continue
        tag = "" if r["trusted"] else " [unverified: grader not trusted]"
        if r["judge_on_must_never"]:
            tag = " [unverified: a judge alone cannot grade a must-never rule; every scored row needs code or human]"
        fails = r["n"] - r["passes"]
        print(f"  {rid}: {fails} failure(s) in {r['n']} outputs, bar {pct(r['bar'])}{tag}")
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
        thin = ""
        if (r["trusted"] and not r["below_bar"] and r["rate"] is not None
                and r["rate"] + 1e-9 >= r["bar"] and r["low"] is not None and r["low"] + 1e-9 < r["bar"]):
            thin = f", met, thin evidence (95% range starts at {pct(r['low'])})"
        print(f"  {rid}: {r['passes']}/{r['n']} passed, bar {pct(r['bar'])}{mark}, "
              f"range {pct(r['low'])} to {pct(r['high'])}{thin}{tag}")
    print()
    flaky = {rid: r["flaky_cases"] for rid, r in s["rules"].items() if r["flaky_cases"]}
    print("flaky (same case passed on one run and failed on another)")
    if not flaky:
        print("  none")
    for rid, cases in flaky.items():
        print(f"  {rid}: {', '.join(cases)}")
    print()
    print(f"cases passing every trusted rule on every run: {len(s['cases_all_pass'])} of {s['cases']}")
    if s.get("all_synthetic"):
        print("source split: all cases synthetic")
    elif s.get("source_split"):
        print("source split (real vs synthetic)")
        for rid, (rp, rn, sp, sn) in s["source_split"].items():
            print(f"  {rid}: real {rp}/{rn}, synthetic {sp}/{sn}")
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
    if s["below_bar"]:
        return 1
    if line.startswith("REGRESSED"):
        return 2
    if strict and line.startswith("INCOMPLETE"):
        return 1
    return 0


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
            ds_cases, ds_case_rules = read_dataset_plan(dataset)
            ds_case_sources = read_dataset_sources(dataset)
            runs_n = int(opt(opts, "--runs", "3"))
            other_runs_opt = opt(opts, "--other-runs")
            other_runs_n = int(other_runs_opt) if other_runs_opt is not None else runs_n
            record = {
                "run_id": f"{now:%Y%m%dT%H%M%SZ}-{version}-{digest[:8]}",
                "date": now.isoformat(timespec="seconds"),
                "dataset": dataset, "dataset_sha256": digest,
                "prompt_version": version, "model": model,
                "judge": opt(opts, "--judge", "none"),
                "runs_per_case": runs_n,
                "cases": ds_cases,
                "case_rules": ds_case_rules,
                "case_sources": ds_case_sources,
            }
            rubric = opt(opts, "--rubric")
            kinds = {}
            if rubric:
                record["bars"] = {rid: bar for rid, (bar, _) in parse_bars(rubric).items()}
                kinds = parse_kinds(rubric)
                if kinds:
                    record["kinds"] = kinds
            if other_runs_n != runs_n:
                if not rubric:
                    raise ValueError("--other-runs requires --rubric so must-never cases keep their required runs")
                mn_rules = {rid for rid, k in kinds.items() if k == "must-never"}
                case_runs = {}
                for cid in ds_cases:
                    c_rules = ds_case_rules.get(cid)
                    has_mn = (not c_rules and bool(mn_rules)) or bool(set(c_rules or []) & mn_rules)
                    case_runs[cid] = runs_n if has_mn else other_runs_n
                record["case_runs"] = case_runs
            out = opt(opts, "--out", "run.json")
            Path(out).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            print(record["run_id"])
            return 0
        if not opts:
            print("error: score needs a results file")
            return 3
        rubric, run = opt(opts, "--rubric"), opt(opts, "--run")
        dataset_arg, runs_arg = opt(opts, "--dataset"), opt(opts, "--runs")
        rubric_bars = parse_bars(rubric) if rubric else None
        rubric_kinds = parse_kinds(rubric) if rubric else {}
        run_meta = json.loads(Path(run).read_text(encoding="utf-8")) if run else {}
        recorded = run_meta.get("bars")
        recorded_kinds = run_meta.get("kinds") or {}
        if recorded and rubric_bars:
            dropped = sorted(set(recorded) - set(rubric_bars))
            if dropped:
                raise ValueError(f"--rubric conflicts with recorded run plan: missing rule(s) {', '.join(dropped)}")
        elif not rubric_bars and recorded:
            rubric_bars = {rid: (bar, "from run.json") for rid, bar in recorded.items()}
        for rid, k in recorded_kinds.items():
            if rid in rubric_kinds and rubric_kinds[rid] != k:
                raise ValueError(f"--rubric conflicts with recorded run plan kind for {rid}: {k} vs {rubric_kinds[rid]}")
        merged_kinds = {**recorded_kinds, **rubric_kinds}
        recorded_cases = run_meta.get("cases")
        recorded_case_rules = run_meta.get("case_rules")
        recorded_case_sources = run_meta.get("case_sources")
        if recorded_cases is not None and dataset_arg:
            ds_cases, ds_case_rules = read_dataset_plan(dataset_arg)
            if set(ds_cases) != set(recorded_cases):
                raise ValueError("--dataset conflicts with recorded run plan cases")
            expected_case_rules = recorded_case_rules if recorded_case_rules is not None else {}
            ds_sets = {c: set(rs) for c, rs in ds_case_rules.items()}
            exp_sets = {c: set(rs) for c, rs in expected_case_rules.items()}
            if ds_sets != exp_sets:
                raise ValueError("--dataset conflicts with recorded run plan rule applicability")
            ds_sources = read_dataset_sources(dataset_arg)
            if recorded_case_sources is not None and ds_sources != recorded_case_sources:
                raise ValueError("--dataset conflicts with recorded run plan case sources")
            planned_cases = ds_cases
            planned_case_rules = expected_case_rules
            case_sources = recorded_case_sources if recorded_case_sources is not None else ds_sources
        elif dataset_arg:
            planned_cases, planned_case_rules = read_dataset_plan(dataset_arg)
            case_sources = read_dataset_sources(dataset_arg)
        else:
            planned_cases, planned_case_rules = recorded_cases, recorded_case_rules
            case_sources = recorded_case_sources
        recorded_runs = run_meta.get("runs_per_case")
        recorded_case_runs = run_meta.get("case_runs")
        if recorded_runs is not None and runs_arg is not None and int(runs_arg) != int(recorded_runs):
            raise ValueError(f"--runs {runs_arg} conflicts with recorded run plan ({recorded_runs} runs per case)")
        planned_runs = recorded_runs if recorded_runs is not None else (int(runs_arg) if runs_arg else None)
        strict_unexpected = bool(dataset_arg)
        strict_ci = "--strict" in opts
        if strict_ci:
            if not run:
                raise ValueError("--strict requires --run <run.json>")
            if not run_meta.get("run_id") or not recorded_cases or not recorded_runs:
                raise ValueError("--strict requires a complete --run plan (run_id, cases, runs_per_case)")
            if not rubric_bars:
                raise ValueError("--strict requires rule bars from --run or --rubric")
        s = summarize(read_results(opts[0]), rubric_bars, recorded, planned_cases, planned_runs,
                      strict_unexpected, expected_run_id=run_meta.get("run_id"),
                      rubric_kinds=merged_kinds, planned_case_rules=planned_case_rules,
                      planned_case_runs=recorded_case_runs, case_sources=case_sources, has_run=bool(run))
        baseline = opt(opts, "--baseline")
        base = summarize(read_results(baseline), rubric_bars) if baseline else None
        if base is not None:
            has_overlap = any(
                set(r["scored_cases"]) & set(base["rules"][rid]["scored_cases"])
                for rid, r in s["rules"].items()
                if rid in base["rules"] and base["rules"][rid]["n"] and r["n"]
            )
            if not has_overlap:
                raise ValueError("--baseline has zero overlapping scored cases with the current run")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}")
        return 3
    return print_summary(s, base, strict=strict_ci)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
