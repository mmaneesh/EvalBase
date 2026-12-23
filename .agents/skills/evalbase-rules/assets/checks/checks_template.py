"""EvalBase code-check template. Standard library only. Copy to evals/<feature-name>/checks/checks.py and edit.

Usage:
  python3 checks/checks.py <dataset.csv> <outputs.csv> <run.json> <results.csv> [--judge <judge.csv> --trusted no]
  python3 checks/checks.py --quick <dataset.csv> <outputs.csv>

  dataset.csv  the eval dataset (needs case_id and input; other columns are available to checks)
  outputs.csv  case_id,run,output (one row per case per run)
  run.json     from `score_run.py record` in evalbase-run (gives the run id)
  results.csv  written here: run_id,case_id,run,rule_id,kind,grader,trusted,result,detail
  --judge      optional judge verdicts (case_id,run,rule_id,verdict,reason), copied in with the trusted flag

Every check proves itself first: it must pass its known-good output and fail its known-bad output, or nothing is
scored. A check returns (result, detail): result is "pass", "fail" or "na" (the rule does not apply to this case).
One rule per check. No network or model calls, no clock.
"""
import csv
import json
import re
import sys

# --- checks: replace these two examples with one function per code-graded rule in your rubric -----------------

SAMPLE_CHECKS = True  # set to False once you have replaced them with your own
ACCOUNT = re.compile(r"\bACCT-\d+\b")  # <your sensitive-data pattern>


def r01_no_account_number(case, output):
    """<R-01> must-never: <no account number in the output>."""
    m = ACCOUNT.search(output)
    return ("fail", "contains an account number") if m else ("pass", "")


def r02_max_words(case, output, limit=60):
    """<R-02> rule: <at most 60 words>."""
    words = len(output.split())
    return ("fail", f"{words} words") if words > limit else ("pass", f"{words} words")


CHECKS = {
    "R-01": ("must-never", r01_no_account_number),
    "R-02": ("rule", r02_max_words),
}

# --- self-tests: (case, output that must pass, output that must fail) for every check --------------------------
# Take them from the rubric's passing and failing examples. They are not scored.

CASE = {"case_id": "SELFTEST", "input": "Charged twice on account ACCT-12345678."}
SELFTESTS = {
    "R-01": (CASE, "Customer was charged twice.", "Customer on ACCT-12345678 was charged twice."),
    "R-02": (CASE, "Customer was charged twice.", " ".join(["word"] * 61)),
}

# --- runner: no need to edit below ------------------------------------------------------------------------------

COLUMNS = ["run_id", "case_id", "run", "rule_id", "kind", "grader", "trusted", "result", "detail"]


def selftest():
    """Return the rule ids whose check has no self-test or does not pass good and fail bad."""
    broken = [rule_id for rule_id in CHECKS if rule_id not in SELFTESTS]
    for rule_id, (_, check) in CHECKS.items():
        if rule_id in SELFTESTS:
            case, good, bad = SELFTESTS[rule_id]
            if check(case, good)[0] != "pass" or check(case, bad)[0] != "fail":
                broken.append(rule_id)
    return broken


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def grade(cases, outputs, run_id):
    rows = []
    for out in outputs:
        case = cases[out["case_id"]]
        for rule_id, (kind, check) in CHECKS.items():
            result, detail = check(case, out["output"])
            rows.append([run_id, out["case_id"], out["run"], rule_id, kind, "code", "yes", result, detail])
    return rows


def run_quick(dataset_path, outputs_path):
    broken = selftest()
    if broken:
        print(f"error: self-test missing or failed for {', '.join(broken)}; nothing scored")
        return 1
    cases = {r["case_id"]: r for r in read_csv(dataset_path)}
    outputs = read_csv(outputs_path)
    if not outputs:
        print("error: no outputs to check")
        return 2
    for out in outputs:
        if out["case_id"] not in cases:
            print(f"error: {out['case_id']} is in the outputs but not in the dataset")
            return 2
    passes, total = 0, 0
    for out in outputs:
        if not (out.get("output") or "").strip():
            total += 1
            print(f"{out['case_id']}  FAIL  no output")
            continue
        case = cases[out["case_id"]]
        for rule_id, (_, check) in CHECKS.items():
            result, detail = check(case, out["output"])
            if result != "na":
                total += 1
                if result == "pass":
                    passes += 1
            print(f"{out['case_id']}  {rule_id}  {result.upper()}  {detail}")
    print(f"{passes}/{total} passed")
    if len(outputs) == 1:
        print("One output checked. This does not tell you how often it happens.")
    elif len(outputs) == len({o["case_id"] for o in outputs}):
        print("First look: 1 run per case. Not a baseline.")
    else:
        print("First look. Not a baseline.")
    return 0


def main(argv):
    if globals().get("SAMPLE_CHECKS", False):
        print("error: these are still the sample checks. Replace them with a check for your feature, then set SAMPLE_CHECKS = False.")
        return 2
    if len(argv) >= 2 and argv[1] == "--quick":
        if len(argv) != 4:
            print(__doc__)
            return 2
        return run_quick(argv[2], argv[3])
    if len(argv) < 5:
        print(__doc__)
        return 2
    dataset_path, outputs_path, record_path, results_path = argv[1:5]
    broken = selftest()
    if broken:
        print(f"error: self-test missing or failed for {', '.join(broken)}; nothing scored")
        return 1
    print(f"self-tests passed for {len(CHECKS)} checks")
    cases = {r["case_id"]: r for r in read_csv(dataset_path)}
    with open(record_path, encoding="utf-8") as f:
        run_id = json.load(f)["run_id"]
    rows = grade(cases, read_csv(outputs_path), run_id)
    if "--judge" in argv:
        trusted = argv[argv.index("--trusted") + 1] if "--trusted" in argv else "no"
        for j in read_csv(argv[argv.index("--judge") + 1]):
            rows.append([run_id, j["case_id"], j["run"], j["rule_id"], "rule", "judge", trusted,
                         j["verdict"].strip().lower(), j.get("reason", "")])
    with open(results_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {results_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
