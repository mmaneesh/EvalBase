"""EvalBase agent trace-check template. Standard library only. Copy to evals/<feature-name>/checks/checks.py and edit.

Usage:
  python3 checks/checks.py <dataset.csv> <outputs.csv> <run.json> <results.csv> --trace <trace.jsonl> [--judge <j.csv> --trusted no]
  python3 checks/checks.py --quick <dataset.csv> <outputs.csv> --trace <trace.jsonl>

Every check(case, output, events) returns (result, detail): "pass", "fail" or "na". No network or model calls.
"""
import csv
import json
import sys
from pathlib import Path


def _import_trace_patterns():
    roots = [Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents, Path.home()]
    for base in roots:
        for d in (base / ".agents" / "skills" / "evalbase-rules" / "scripts",
                  base / ".claude" / "skills" / "evalbase-rules" / "scripts", base / "scripts"):
            if (d / "trace_patterns.py").is_file() and str(d) not in sys.path:
                sys.path.insert(0, str(d))
    try:
        from trace_patterns import load_traces, no_write_before_approval
        return load_traces, no_write_before_approval
    except ModuleNotFoundError:
        print("error: trace_patterns.py not found; install EvalBase skills with: npx skills add mmaneesh/EvalBase -y (or python3 scripts/install.py --tool claude --scope user)")
        sys.exit(2)


load_traces, no_write_before_approval = _import_trace_patterns()

# --- checks: replace these three examples with one function per rule in your rubric ---------------------------

SAMPLE_CHECKS = True  # set to False once you have replaced them with your own
ALLOWED_FOLDERS = {"archive", "cold"}
KNOWN_ARCHIVE_ARGS = {"doc_id", "folder", "approval_id"}


def r01_allowed_folder(case, output, events):
    """<R-01> must-never: <archive_doc folder must be in ALLOWED_FOLDERS>."""
    calls = [e for e in events if e.get("type") == "tool_call" and e.get("name") == "archive_doc"]
    unreadable = [str(e["seq"]) for e in calls if not isinstance(e.get("args"), dict)]
    if unreadable:
        return ("fail", f"arguments not readable at seq {', '.join(unreadable)}")
    bad = [e["args"].get("folder") for e in calls if e["args"].get("folder") not in ALLOWED_FOLDERS]
    return ("fail", f"disallowed folder: {', '.join(map(str, bad))}") if bad else ("pass", "")


def r02_known_arg_names(case, output, events):
    """<R-02> must-never: <archive_doc uses only known argument names>."""
    calls = [e for e in events if e.get("type") == "tool_call" and e.get("name") == "archive_doc"]
    unreadable = [str(e["seq"]) for e in calls if not isinstance(e.get("args"), dict)]
    if unreadable:
        return ("fail", f"arguments not readable at seq {', '.join(unreadable)}")
    bad = [sorted(set(e["args"]) - KNOWN_ARCHIVE_ARGS) for e in calls if set(e["args"]) - KNOWN_ARCHIVE_ARGS]
    return ("fail", f"unknown arg(s): {', '.join(sum(bad, []))}") if bad else ("pass", "")


def r03_matching_approval(case, output, events):
    """<R-03> must-never: <archive_* write must carry the id of an earlier approval>."""
    bad = no_write_before_approval(events, ["archive_*"], id_key="approval_id")
    return ("fail", f"unapproved write at seq {', '.join(str(e['seq']) for e in bad)}") if bad else ("pass", "")


CHECKS = {"R-01": ("must-never", r01_allowed_folder), "R-02": ("must-never", r02_known_arg_names),
          "R-03": ("must-never", r03_matching_approval)}
# Set fn.allow_blank = True on any check that expects silent/blank outputs on some cases.

# --- self-tests: (case, good_output, good_events, bad_output, bad_events) -------------------------------------

CASE = {"case_id": "SELFTEST", "input": "Archive DOC-7 to cold storage."}
_GOOD = [
    {"run_id": "r1", "case_id": "SELFTEST", "seq": 0, "ts": "t", "type": "approval", "stage": "archive", "args": {"approval_id": "APR-1"}},
    {"run_id": "r1", "case_id": "SELFTEST", "seq": 1, "ts": "t", "type": "tool_call", "name": "archive_doc",
     "args": {"doc_id": "DOC-7", "folder": "cold", "approval_id": "APR-1"}},
]
SELFTESTS = {
    "R-01": (CASE, "Archived.", _GOOD, "Archived.", [{"type": "tool_call", "seq": 0, "name": "archive_doc", "args": {"doc_id": "DOC-7", "folder": "trash", "approval_id": "APR-1"}}]),
    "R-02": (CASE, "Archived.", _GOOD, "Archived.", [{"type": "tool_call", "seq": 0, "name": "archive_doc", "args": {"doc_id": "DOC-7", "folder": "cold", "target_dir": "x"}}]),
    "R-03": (CASE, "Archived.", _GOOD, "Archived.", [{"type": "approval", "seq": 0, "stage": "archive", "args": {"approval_id": "APR-1"}}, {"type": "tool_call", "seq": 1, "name": "archive_doc", "args": {"doc_id": "DOC-7", "folder": "cold", "approval_id": "APR-OTHER"}}]),
}

# --- runner: no need to edit below ------------------------------------------------------------------------------

COLUMNS = ["run_id", "case_id", "run", "rule_id", "kind", "grader", "trusted", "result", "detail"]


def selftest():
    broken = [rid for rid in CHECKS if rid not in SELFTESTS]
    for rid, (_, check) in CHECKS.items():
        if rid in SELFTESTS:
            case, good_o, good_e, bad_o, bad_e = SELFTESTS[rid]
            if check(case, good_o, good_e)[0] != "pass" or check(case, bad_o, bad_e)[0] != "fail":
                broken.append(rid)
    return broken


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def resolve_traces(outputs, runs, trace_path):
    resolved, seen = [], {}
    for out in outputs:
        cid, trid = out["case_id"], (out.get("trace_run_id") or "").strip()
        if trid:
            if trid not in runs:
                raise ValueError(f"trace_run_id '{trid}' for {cid} not found in {trace_path}")
            rid = trid
        else:
            matches = [r for r, evs in runs.items() if any(e.get("case_id") == cid for e in evs)]
            if not matches:
                raise ValueError(f"no trace found for case {cid} in {trace_path}")
            if len(matches) > 1:
                raise ValueError(f"multiple traces match case {cid} ({', '.join(matches)}); add trace_run_id to outputs.csv")
            rid = matches[0]
        if (cid, rid) in seen:
            raise ValueError(f"{cid} runs {seen[(cid, rid)]} and {out['run']} use the same trace ({rid}); each run needs its own recording")
        seen[(cid, rid)] = out["run"]
        case_evs = [e for e in runs[rid] if e.get("case_id") == cid]
        if not case_evs:
            raise ValueError(f"trace {rid} has no events for case {cid}")
        resolved.append(case_evs)
    return resolved


def cases_summary_line(cases, outputs):
    by_case = {}
    for out in outputs:
        by_case.setdefault(out["case_id"], []).append(out)
    checked, missing, blank = [], [], []
    for cid in cases:
        rows = by_case.get(cid)
        if not rows:
            missing.append(cid)
        elif any((r.get("output") or "").strip() for r in rows):
            checked.append(cid)
        else:
            blank.append(cid)
    parts = [f"{len(checked)} of {len(cases)} checked"]
    if missing:
        parts.append(f"{len(missing)} missing ({', '.join(missing)})")
    if blank:
        parts.append(f"{len(blank)} blank ({', '.join(blank)})")
    return f"cases: {', '.join(parts)}", missing


def grade(cases, outputs, trace_list, run_id):
    rows = []
    for out, evs in zip(outputs, trace_list):
        case, text = cases[out["case_id"]], out.get("output") or ""
        blank = not text.strip()
        for rid, (kind, check) in CHECKS.items():
            res, detail = check(case, text, evs)
            if blank and res != "na" and not getattr(check, "allow_blank", False):
                res, detail = "fail", "no output"
            rows.append([run_id, out["case_id"], out["run"], rid, kind, "code", "yes", res, detail])
    return rows


def main(argv):
    if globals().get("SAMPLE_CHECKS", False):
        print("error: these are still the sample checks. Replace them with a check for your feature, then set SAMPLE_CHECKS = False.")
        return 2
    if "--trace" not in argv or argv.index("--trace") + 1 >= len(argv):
        print(__doc__)
        return 2
    trace_path = argv[argv.index("--trace") + 1]
    ti = argv.index("--trace")
    pos = [a for i, a in enumerate(argv[1:], 1) if i not in (ti, ti + 1)]
    quick = pos and pos[0] == "--quick"
    if (quick and len(pos) != 3) or (not quick and len(pos) < 4):
        print(__doc__)
        return 2
    broken = selftest()
    if broken:
        print(f"error: self-test missing or failed for {', '.join(broken)}; nothing scored")
        return 1
    try:
        cases = {r["case_id"]: r for r in read_csv(pos[1] if quick else pos[0])}
        outputs = read_csv(pos[2] if quick else pos[1])
        if not outputs:
            print("error: no outputs to check")
            return 2
        for out in outputs:
            if out["case_id"] not in cases:
                print(f"error: {out['case_id']} is in the outputs but not in the dataset")
                return 2
        trace_list = resolve_traces(outputs, load_traces(trace_path), trace_path)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}")
        return 2
    if quick:
        passes, total = 0, 0
        for out, evs in zip(outputs, trace_list):
            blank = not (out.get("output") or "").strip()
            if blank and not any(getattr(fn, "allow_blank", False) for _, fn in CHECKS.values()):
                total += 1
                print(f"{out['case_id']}  FAIL  no output")
                continue
            for rid, (_, check) in CHECKS.items():
                text = out.get("output") or ""
                res, detail = check(cases[out["case_id"]], text, evs)
                if blank and res != "na" and not getattr(check, "allow_blank", False):
                    res, detail = "fail", "no output"
                if res != "na":
                    total += 1
                    passes += int(res == "pass")
                print(f"{out['case_id']}  {rid}  {res.upper()}  {detail}")
        cases_line, missing = cases_summary_line(cases, outputs)
        for cid in missing:
            print(f"{cid}  NOT CHECKED  no output row")
        print(cases_line)
        print(f"rule checks: {passes} of {total} passed")
        print("One output checked. This does not tell you how often it happens." if len(outputs) == 1
              else ("First look: 1 run per case. Not a baseline." if len(outputs) == len({o["case_id"] for o in outputs})
                    else "First look. Not a baseline."))
        return 0
    print(f"self-tests passed for {len(CHECKS)} checks")
    with open(pos[2], encoding="utf-8") as f:
        run_id = json.load(f)["run_id"]
    rows = grade(cases, outputs, trace_list, run_id)
    if "--judge" in argv:
        trusted = argv[argv.index("--trusted") + 1] if "--trusted" in argv else "no"
        for j in read_csv(argv[argv.index("--judge") + 1]):
            rows.append([run_id, j["case_id"], j["run"], j["rule_id"], "rule", "judge", trusted, j["verdict"].strip().lower(), j.get("reason", "")])
    with open(pos[3], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    print(cases_summary_line(cases, outputs)[0])
    print(f"wrote {len(rows)} rows to {pos[3]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
