import csv
import json

import score_run as sr

COLS = sr.COLUMNS


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(rows)


def row(case, run, rule, kind, result, grader="code", trusted="yes", detail=""):
    return ["R1", case, run, rule, kind, grader, trusted, result, detail]


def test_must_never_failure_fails_run(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, [row("C-1", 1, "R-01", "must-never", "pass"), row("C-2", 1, "R-01", "must-never", "fail", detail="leak")])
    assert sr.main(["x", "score", str(p)]) == 1
    out = capsys.readouterr().out
    assert "verdict: FAIL" in out and "C-2 run 1: leak" in out


def test_untrusted_must_never_failure_does_not_decide(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, [row("C-1", 1, "R-01", "must-never", "fail", grader="judge", trusted="no")])
    assert sr.main(["x", "score", str(p)]) == 0
    assert "unverified" in capsys.readouterr().out


def test_rates_na_and_flaky():
    rows = [dict(zip(COLS, r)) for r in [
        row("C-1", 1, "R-02", "rule", "pass"), row("C-1", 2, "R-02", "rule", "fail"),
        row("C-2", 1, "R-02", "rule", "pass"), row("C-2", 2, "R-02", "rule", "pass"),
        row("C-3", 1, "R-02", "rule", "na"), row("C-3", 2, "R-02", "rule", "na"),
    ]]
    s = sr.summarize(rows)
    r = s["rules"]["R-02"]
    assert (r["passes"], r["n"]) == (3, 4)
    assert r["flaky_cases"] == ["C-1"] and r["failing_cases"] == ["C-1"]
    assert s["cases"] == 3 and s["runs_per_case"] == 2
    assert s["cases_all_pass"] == ["C-2"]


def test_bad_result_value_is_an_error(tmp_path):
    p = tmp_path / "r.csv"
    write(p, [row("C-1", 1, "R-01", "rule", "maybe")])
    assert sr.main(["x", "score", str(p)]) == 3


def test_baseline_comparison(tmp_path, capsys):
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    write(old, [row("C-1", 1, "R-02", "rule", "fail"), row("C-2", 1, "R-02", "rule", "pass")])
    write(new, [row("C-1", 1, "R-02", "rule", "pass"), row("C-2", 1, "R-02", "rule", "pass")])
    assert sr.main(["x", "score", str(new), "--baseline", str(old)]) == 0
    assert "R-02: 1/2 -> 2/2" in capsys.readouterr().out


def test_record_hashes_dataset(tmp_path, capsys):
    ds = tmp_path / "d.csv"
    ds.write_text("case_id\nC-1\n", encoding="utf-8")
    out = tmp_path / "run.json"
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--out", str(out)]) == 0
    rec = json.loads(out.read_text())
    assert rec["dataset_sha256"] == sr.sha256(ds) and rec["runs_per_case"] == 3
    assert rec["run_id"] in capsys.readouterr().out


def test_record_needs_arguments():
    assert sr.main(["x", "record", "--dataset", "d.csv"]) == 3


def test_sample_app_results_reproduce():
    """The finished example's saved results score as its report says."""
    from pathlib import Path
    base = Path(__file__).resolve().parents[2] / "examples" / "ticket-summarizer" / "evals" / "ticket-summarizer"
    v1 = sr.summarize(sr.read_results(base / "runs" / "v1" / "results.csv"))
    v2 = sr.summarize(sr.read_results(base / "runs" / "v2" / "results.csv"))
    assert v1["gate_fail"] == ["R-01", "R-02"] and v2["gate_fail"] == []
    assert (v1["rules"]["R-03"]["passes"], v1["rules"]["R-03"]["n"]) == (53, 60)


# --- pass bars, baseline lists, thin must-never evidence (P2) ---

def many(case_prefix, rule, kind, passes, total, **kw):
    """total rows for one rule, one run each, the first `passes` pass."""
    return [row(f"{case_prefix}-{i}", 1, rule, kind, "pass" if i < passes else "fail", **kw) for i in range(total)]


def test_rule_below_its_bar_fails_the_verdict(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, many("C", "R-03", "rule", 6, 10))  # 60%, default bar 90%
    assert sr.main(["x", "score", str(p)]) == 1
    out = capsys.readouterr().out
    assert "verdict: FAIL" in out and "R-03" in out and "bar 90%" in out


def test_rule_at_its_bar_does_not_fail(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, many("C", "R-03", "rule", 9, 10))
    assert sr.main(["x", "score", str(p)]) == 0
    assert "verdict: PASS" in capsys.readouterr().out


RUBRIC = """# Rubric
| Rule | Kind | Grader | Bar |
|---|---|---|---|
| R-03 | rule | code | 60% (changed from 90%: first prompt is a draft; revisit 2027-01-15) |
| R-04 | rule | code | 95% |
"""


def test_rubric_bars_are_read_and_a_lowered_bar_needs_a_reason(tmp_path, capsys):
    p, rub = tmp_path / "r.csv", tmp_path / "rubric.md"
    write(p, many("C", "R-03", "rule", 6, 10) + many("D", "R-04", "rule", 9, 10))
    rub.write_text(RUBRIC, encoding="utf-8")
    assert sr.main(["x", "score", str(p), "--rubric", str(rub)]) == 1  # R-04 at 90% is below its 95% bar
    out = capsys.readouterr().out
    assert "R-03: 6/10 passed" in out and "bar 60%" in out and "R-04" in out and "bar 95%" in out
    rub.write_text(RUBRIC.replace(" (changed from 90%: first prompt is a draft; revisit 2027-01-15)", ""), encoding="utf-8")
    assert sr.main(["x", "score", str(p), "--rubric", str(rub)]) == 3  # 60% with no reason is refused
    assert "no reason" in capsys.readouterr().out


def test_bar_changed_after_the_run_was_recorded_is_refused(tmp_path, capsys):
    ds, rub, run = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "run.json"
    ds.write_text("case_id\nC-1\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-03 | rule | 90% |\n", encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--rubric", str(rub), "--out", str(run)]) == 0
    assert json.loads(run.read_text())["bars"] == {"R-03": 0.9}
    res = tmp_path / "r.csv"
    write(res, many("C", "R-03", "rule", 6, 10))
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-03 | rule | 60% |\n", encoding="utf-8")
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run)]) == 3
    assert "no reason" in capsys.readouterr().out
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-03 | rule | 60% (changed from 90%: draft) |\n",
                   encoding="utf-8")
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run)]) == 0
    assert "bar changed after the run was recorded: R-03 90% -> 60% (changed from 90%: draft)" in capsys.readouterr().out


def test_untrusted_rule_below_bar_is_unverified_not_a_pass(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, many("C", "R-04", "rule", 3, 10, grader="judge", trusted="no"))
    assert sr.main(["x", "score", str(p)]) == 0
    out = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out and "R-04" in out and "verdict: PASS" not in out


def test_judge_alone_cannot_grade_a_must_never_rule(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, [row(f"C-{i}", r, "R-01", "must-never", "pass", grader="judge", trusted="yes")
              for i in range(2) for r in (1, 2, 3)])
    assert sr.main(["x", "score", str(p)]) == 0
    out = capsys.readouterr().out
    assert "judge alone" in out and "verdict: PASS" not in out


def test_must_never_case_with_fewer_than_three_runs_is_flagged(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, [row("C-1", 1, "R-01", "must-never", "pass"), row("C-1", 2, "R-01", "must-never", "pass")])
    sr.main(["x", "score", str(p)])
    out = capsys.readouterr().out
    assert "C-1 has 2 run(s)" in out and "verdict: PASS" not in out


def test_baseline_lists_fixed_broken_and_still_failing_separately(tmp_path, capsys):
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    # 5 cases. Fixed: C-1, C-2. Newly broken: C-3, C-4. Still failing: C-5. Net change is zero.
    old_res = {"C-1": "fail", "C-2": "fail", "C-3": "pass", "C-4": "pass", "C-5": "fail"}
    new_res = {"C-1": "pass", "C-2": "pass", "C-3": "fail", "C-4": "fail", "C-5": "fail"}
    write(old, [row(c, 1, "R-03", "rule", r) for c, r in old_res.items()])
    write(new, [row(c, 1, "R-03", "rule", r) for c, r in new_res.items()])
    sr.main(["x", "score", str(new), "--baseline", str(old)])
    out = capsys.readouterr().out
    assert "fixed: C-1, C-2" in out
    assert "newly broken: C-3, C-4" in out
    assert "still failing: C-5" in out
    assert "no change" not in out


def test_planted_regression_shows_as_newly_broken(tmp_path, capsys):
    base, new = tmp_path / "base.csv", tmp_path / "new.csv"
    rows_ok = [row(f"C-{i}", 1, "R-03", "rule", "pass") for i in range(10)]
    write(base, rows_ok)
    write(new, [row("C-7", 1, "R-03", "rule", "fail") if r[1] == "C-7" else r for r in rows_ok])
    sr.main(["x", "score", str(new), "--baseline", str(base)])
    out = capsys.readouterr().out
    assert "newly broken: C-7" in out
    assert "verdict: REGRESSED (1 case(s) newly broken since the baseline: R-03 C-7)" in out


# --- a newly broken case is REGRESSED, even above the bar (P2 follow-up) ---

def test_regression_above_the_bar_is_regressed_with_exit_2(tmp_path, capsys):
    base, new = tmp_path / "base.csv", tmp_path / "new.csv"
    ok = [row(f"C-{i}", 1, "R-03", "rule", "pass") for i in range(10)]
    write(base, ok)
    write(new, [row("C-7", 1, "R-03", "rule", "fail") if r[1] == "C-7" else r for r in ok])  # 9/10, bar 90%
    assert sr.main(["x", "score", str(new), "--baseline", str(base)]) == 2
    out = capsys.readouterr().out
    assert "verdict: REGRESSED" in out and "R-03 C-7" in out and "newly broken: C-7" in out


def test_no_regression_keeps_the_usual_verdict_and_exit(tmp_path, capsys):
    base, new = tmp_path / "base.csv", tmp_path / "new.csv"
    write(base, [row("C-1", 1, "R-03", "rule", "fail"), row("C-2", 1, "R-03", "rule", "pass")])
    write(new, [row("C-1", 1, "R-03", "rule", "pass"), row("C-2", 1, "R-03", "rule", "pass")])
    assert sr.main(["x", "score", str(new), "--baseline", str(base)]) == 0
    out = capsys.readouterr().out
    assert "verdict: PASS" in out and "REGRESSED" not in out


def test_must_never_failure_still_fails_with_exit_1_when_also_regressed(tmp_path, capsys):
    base, new = tmp_path / "base.csv", tmp_path / "new.csv"
    write(base, [row("C-1", 1, "R-01", "must-never", "pass")])
    write(new, [row("C-1", 1, "R-01", "must-never", "fail")])
    assert sr.main(["x", "score", str(new), "--baseline", str(base)]) == 1
    assert "verdict: FAIL" in capsys.readouterr().out


# --- exit 3 is "could not run"; exit 2 is only REGRESSED; unverified regressions are labelled (P3) ---

def test_could_not_run_exits_3_not_2(tmp_path, capsys):
    assert sr.main(["x", "score", str(tmp_path / "missing.csv")]) == 3
    assert "error:" in capsys.readouterr().out
    assert sr.main(["x", "unknown-command"]) == 3
    bad = tmp_path / "bad.csv"
    bad.write_text("not,the,right,columns\n1,2,3,4\n", encoding="utf-8")
    assert sr.main(["x", "score", str(bad)]) == 3


def test_regression_on_an_untrusted_judge_rule_is_labelled_unverified(tmp_path, capsys):
    base, new = tmp_path / "base.csv", tmp_path / "new.csv"
    ok = [row(f"C-{i}", 1, "R-04", "rule", "pass", grader="judge", trusted="no") for i in range(10)]
    write(base, ok)
    write(new, [row("C-3", 1, "R-04", "rule", "fail", grader="judge", trusted="no") if r[1] == "C-3" else r
                for r in ok])
    assert sr.main(["x", "score", str(new), "--baseline", str(base)]) == 2
    out = capsys.readouterr().out
    assert "verdict: REGRESSED (unverified" in out and "R-04 C-3" in out


def test_regression_on_a_trusted_rule_is_not_labelled_unverified(tmp_path, capsys):
    base, new = tmp_path / "base.csv", tmp_path / "new.csv"
    ok = [row(f"C-{i}", 1, "R-03", "rule", "pass") for i in range(10)]
    write(base, ok)
    write(new, [row("C-3", 1, "R-03", "rule", "fail") if r[1] == "C-3" else r for r in ok])
    assert sr.main(["x", "score", str(new), "--baseline", str(base)]) == 2
    out = capsys.readouterr().out
    assert "verdict: REGRESSED (1 case(s)" in out and "unverified" not in out.split("\n")[2]
