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
    assert "verdict: FAIL" in out and "R-01 C-2 (run 1): leak" in out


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
    assert "R-01: 1 case(s) with fewer than 3 runs (C-1)" in out and "verdict: PASS" not in out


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


# --- run-matrix validation, duplicates, all-NA, NA basis, FAIL + missing coverage ---

def test_duplicate_row_is_rejected_with_exit_3(tmp_path, capsys):
    p = tmp_path / "dup.csv"
    write(p, [row("C-1", 1, "R-01", "rule", "pass"), row("C-1", 1, "R-01", "rule", "pass")])
    assert sr.main(["x", "score", str(p)]) == 3
    assert "duplicate row" in capsys.readouterr().out


def test_unexpected_case_or_rule_rejected_when_dataset_given(tmp_path, capsys):
    ds, rub, res = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "r.csv"
    ds.write_text("case_id\nC-1\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | rule | 90% |\n", encoding="utf-8")
    write(res, [row("C-1", 1, "R-01", "rule", "pass"), row("C-EXTRA", 1, "R-01", "rule", "pass")])
    assert sr.main(["x", "score", str(res), "--dataset", str(ds), "--rubric", str(rub)]) == 3
    assert "unexpected case" in capsys.readouterr().out


def test_missing_planned_case_and_thin_regulated_runs_block_pass(tmp_path, capsys):
    ds, rub, run, res = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds.write_text("case_id\nC-1\nC-2\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n| R-02 | rule | 90% |\n",
                   encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "5", "--rubric", str(rub), "--out", str(run)]) == 0
    # Only C-1 with 3 runs (missing C-2, and C-1 has 3 < 5 planned runs)
    write(res, [row("C-1", r, "R-01", "must-never", "pass") for r in (1, 2, 3)]
          + [row("C-1", r, "R-02", "rule", "pass") for r in (1, 2, 3)])
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run)]) == 0
    out = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out and "missing cases: C-2" in out and "fewer than 5 runs" in out


def test_all_na_rule_and_na_without_basis_block_pass(tmp_path, capsys):
    p = tmp_path / "na.csv"
    write(p, [row("C-1", 1, "R-02", "rule", "na", detail="")])
    assert sr.main(["x", "score", str(p)]) == 0
    out = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out and "all-na" in out and "without recorded basis" in out


def test_fail_verdict_shows_missing_coverage_alongside_fail(tmp_path, capsys):
    p = tmp_path / "mix.csv"
    write(p, [
        row("C-1", 1, "R-01", "must-never", "fail", detail="leak"),
        row("C-1", 1, "R-02", "rule", "pass", grader="judge", trusted="no"),
    ])
    assert sr.main(["x", "score", str(p)]) == 1
    out = capsys.readouterr().out
    assert "verdict: FAIL" in out and "missing coverage:" in out and "unverified: R-02" in out


def test_runs_override_cannot_downgrade_recorded_plan(tmp_path, capsys):
    ds, rub, run, res = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds.write_text("case_id\nC-1\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n", encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "5", "--rubric", str(rub), "--out", str(run)]) == 0
    write(res, [row("C-1", r, "R-01", "must-never", "pass") for r in (1, 2, 3)])
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--runs", "3"]) == 3
    assert "conflicts with recorded run plan" in capsys.readouterr().out


def test_unplanned_extra_repetitions_are_rejected(tmp_path, capsys):
    ds, rub, run, res = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds.write_text("case_id\nC-1\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-02 | rule | 90% |\n", encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "10", "--rubric", str(rub), "--out", str(run)]) == 0
    # 8/10 fail + 10 unplanned passing runs (11..20) would falsely hit 18/20 (90%) if allowed
    rows = [row("C-1", r, "R-02", "rule", "pass" if r <= 8 else "fail") for r in range(1, 11)]
    rows += [row("C-1", r, "R-02", "rule", "pass") for r in range(11, 21)]
    write(res, rows)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run)]) == 3
    assert "unexpected repetition" in capsys.readouterr().out


def test_mismatched_run_id_blocks_pass(tmp_path, capsys):
    ds, rub, run, res = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds.write_text("case_id\nC-1\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n", encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--rubric", str(rub), "--out", str(run)]) == 0
    write(res, [row("C-1", r, "R-01", "must-never", "pass") for r in (1, 2, 3)])
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run)]) == 0
    out = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out and "run_id mismatch" in out


def test_smaller_dataset_cannot_bypass_recorded_plan_and_missing_rubric_keeps_recorded_rules(tmp_path, capsys):
    ds_full, ds_small = tmp_path / "full.csv", tmp_path / "small.csv"
    rub, run, res = tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds_full.write_text("case_id\nC-1\nC-2\n", encoding="utf-8")
    ds_small.write_text("case_id\nC-1\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n| R-02 | rule | 90% |\n",
                   encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds_full), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--rubric", str(rub), "--out", str(run)]) == 0
    rows = [row("C-1", r, "R-01", "must-never", "pass") for r in (1, 2, 3)]
    write(res, rows)
    # Smaller --dataset cannot drop C-2 from the recorded plan
    assert sr.main(["x", "score", str(res), "--dataset", str(ds_small), "--run", str(run)]) == 3
    assert "conflicts with recorded run plan cases" in capsys.readouterr().out
    # Omitting --rubric still enforces R-02 recorded in run.json
    rows_all_c = rows + [row("C-2", r, "R-01", "must-never", "pass") for r in (1, 2, 3)]
    write(res, rows_all_c)
    assert sr.main(["x", "score", str(res), "--run", str(run)]) == 0
    out = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out and "no results for: R-02" in out


def test_must_never_case_all_na_blocks_pass(tmp_path, capsys):
    p = tmp_path / "mn_na.csv"
    write(p, [row("C-1", r, "R-01", "must-never", "na", detail="skipped") for r in (1, 2, 3)])
    assert sr.main(["x", "score", str(p)]) == 0
    out = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out and "must-never case(s) scored only na" in out


def test_mixed_graders_and_relabeled_kind_cannot_clear_must_never_gate(tmp_path, capsys):
    rub, run, res = tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds = tmp_path / "d.csv"
    ds.write_text("case_id\nC-1\nC-2\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n", encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "5", "--rubric", str(rub), "--out", str(run)]) == 0
    run_id = sr.json.loads(run.read_text())["run_id"]
    # 9 judge-graded passes + 1 code-graded pass, plus relabeled as 'rule' in results.csv
    rows = []
    for c in ("C-1", "C-2"):
        for r in range(1, 6):
            g = "code" if (c == "C-2" and r == 5) else "judge"
            rows.append([run_id, c, r, "R-01", "rule", g, "yes", "pass", ""])
    write(res, rows)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run)]) == 0
    out = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out and "unverified: R-01" in out


def test_narrower_rubric_rejected_and_legitimate_na_from_dataset_rules_passes(tmp_path, capsys):
    ds, rub, narrow = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "narrow.md"
    run, res = tmp_path / "run.json", tmp_path / "r.csv"
    ds.write_text("case_id,rules\nC-write,\"R-01,R-02\"\nC-read,R-02\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n| R-02 | rule | 90% |\n",
                   encoding="utf-8")
    narrow.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n", encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--rubric", str(rub), "--out", str(run)]) == 0
    run_id = sr.json.loads(run.read_text())["run_id"]
    rows = []
    for r in (1, 2, 3):
        rows.append([run_id, "C-write", r, "R-01", "must-never", "code", "yes", "pass", ""])
        rows.append([run_id, "C-write", r, "R-02", "rule", "code", "yes", "pass", ""])
        rows.append([run_id, "C-read", r, "R-01", "must-never", "code", "yes", "na", "read-only case"])
        rows.append([run_id, "C-read", r, "R-02", "rule", "code", "yes", "pass", ""])
    write(res, rows)
    # Narrower rubric cannot drop recorded R-02
    assert sr.main(["x", "score", str(res), "--rubric", str(narrow), "--run", str(run)]) == 3
    assert "conflicts with recorded run plan: missing rule(s) R-02" in capsys.readouterr().out
    # Full rubric with legitimate na on C-read passes
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds)]) == 0
    assert "verdict: PASS" in capsys.readouterr().out


def test_out_of_scope_pass_rows_are_rejected_and_confirmed_failure_not_hidden(tmp_path, capsys):
    ds, rub, run, res = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds.write_text("case_id,rules\nC-app,R-01\nC-skip,R-02\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n| R-02 | rule | 90% |\n",
                   encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--rubric", str(rub), "--out", str(run)]) == 0
    run_id = sr.json.loads(run.read_text())["run_id"]
    # Out-of-scope pass on C-skip for R-01 must be rejected (exit 3), not pad passes/n
    bad_scope = []
    for r in (1, 2, 3):
        bad_scope.append([run_id, "C-app", r, "R-01", "must-never", "code", "yes", "pass", ""])
        bad_scope.append([run_id, "C-skip", r, "R-01", "must-never", "code", "yes", "pass", "out of scope"])
        bad_scope.append([run_id, "C-skip", r, "R-02", "rule", "code", "yes", "pass", ""])
    write(res, bad_scope)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds)]) == 3
    assert "out-of-scope" in capsys.readouterr().out
    # Blank grader is rejected (exit 3)
    blank_g = [[run_id, "C-app", 1, "R-01", "must-never", "", "yes", "pass", ""]]
    write(res, blank_g)
    assert sr.main(["x", "score", str(res)]) == 3
    assert "grader must be code, judge or human" in capsys.readouterr().out
    # Confirmed code failure on R-01 + judge row on R-01 must still return FAIL (exit 1) and show unverified
    mixed_fail = [
        [run_id, "C-app", 1, "R-01", "must-never", "code", "yes", "fail", "confirmed leak"],
        [run_id, "C-app", 2, "R-01", "must-never", "judge", "yes", "pass", ""],
        [run_id, "C-app", 3, "R-01", "must-never", "code", "yes", "pass", ""],
        [run_id, "C-skip", 1, "R-02", "rule", "code", "yes", "pass", ""],
        [run_id, "C-skip", 2, "R-02", "rule", "code", "yes", "pass", ""],
        [run_id, "C-skip", 3, "R-02", "rule", "code", "yes", "pass", ""],
    ]
    write(res, mixed_fail)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds)]) == 1
    out = capsys.readouterr().out
    assert "verdict: FAIL" in out and "unverified: R-01" in out


def test_replacement_dataset_cannot_narrow_rules_and_lowered_bar_cannot_override_must_never(tmp_path, capsys):
    ds_all, ds_narrow = tmp_path / "all.csv", tmp_path / "narrow.csv"
    rub, run, res = tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds_all.write_text("case_id\nC-1\nC-2\n", encoding="utf-8")
    ds_narrow.write_text("case_id,rules\nC-1,R-01\nC-2,R-02\n", encoding="utf-8")
    rub.write_text(
        "| Rule | Kind | Bar |\n|---|---|---|\n"
        "| R-01 | must-never | 90% (changed from 100%: test) |\n"
        "| R-02 | rule | 90% |\n",
        encoding="utf-8",
    )
    assert sr.main(["x", "record", "--dataset", str(ds_all), "--prompt-version", "v1", "--model", "m",
                    "--runs", "5", "--rubric", str(rub), "--out", str(run)]) == 0
    run_id = sr.json.loads(run.read_text())["run_id"]
    # Partial results (missing R-01 on C-2 and R-02 on C-1)
    partial = [
        [run_id, "C-1", r, "R-01", "must-never", "code", "yes", "pass", ""] for r in range(1, 6)
    ] + [
        [run_id, "C-2", r, "R-02", "rule", "code", "yes", "pass", ""] for r in range(1, 6)
    ]
    write(res, partial)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds_narrow)]) == 3
    assert "conflicts with recorded run plan rule applicability" in capsys.readouterr().out
    # 1 confirmed failure in 10 runs on R-01 (must-never) still FAILS even with 90% bar
    ten_runs = [
        [run_id, "C-1", r, "R-01", "must-never", "code", "yes", "fail" if r == 1 else "pass", "leak" if r == 1 else ""]
        for r in range(1, 6)
    ] + [
        [run_id, "C-2", r, "R-01", "must-never", "code", "yes", "pass", ""] for r in range(1, 6)
    ] + [
        [run_id, c, r, "R-02", "rule", "code", "yes", "pass", ""] for c in ("C-1", "C-2") for r in range(1, 6)
    ]
    write(res, ten_runs)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds_all)]) == 1
    assert "verdict: FAIL" in capsys.readouterr().out
    # Reordering the same applicable rule IDs is equivalent and accepted
    ds_ord1, ds_ord2 = tmp_path / "ord1.csv", tmp_path / "ord2.csv"
    run_ord, res_ord = tmp_path / "run_ord.json", tmp_path / "res_ord.csv"
    ds_ord1.write_text("case_id,rules\nC-1,\"R-01,R-02\"\n", encoding="utf-8")
    ds_ord2.write_text("case_id,rules\nC-1,\"R-02,R-01\"\n", encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds_ord1), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--rubric", str(rub), "--out", str(run_ord)]) == 0
    ord_id = sr.json.loads(run_ord.read_text())["run_id"]
    write(res_ord, [
        [ord_id, "C-1", r, rid, kind, "code", "yes", "pass", ""]
        for r in (1, 2, 3) for rid, kind in (("R-01", "must-never"), ("R-02", "rule"))
    ])
    assert sr.main(["x", "score", str(res_ord), "--rubric", str(rub), "--run", str(run_ord), "--dataset", str(ds_ord2)]) == 0
    assert "verdict: PASS" in capsys.readouterr().out


def test_empty_results_strict_ci_and_other_runs_schedule(tmp_path, capsys):
    # Header-only results.csv must fail with exit 3, never PASS
    empty = tmp_path / "empty.csv"
    write(empty, [])
    assert sr.main(["x", "score", str(empty)]) == 3
    assert "no result rows" in capsys.readouterr().out

    # --strict turns INCOMPLETE (exit 0) into exit 1, while PASS stays exit 0
    ds, rub, run, res = tmp_path / "d.csv", tmp_path / "rubric.md", tmp_path / "run.json", tmp_path / "r.csv"
    ds.write_text("case_id,rules\nC-mn,\"R-01,R-02\"\nC-ord,R-02\n", encoding="utf-8")
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n| R-02 | rule | 90% |\n",
                   encoding="utf-8")
    # --other-runs 1 records 3 runs for C-mn and 1 run for C-ord
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--other-runs", "1", "--rubric", str(rub), "--out", str(run)]) == 0
    run_id = sr.json.loads(run.read_text())["run_id"]
    # Missing C-ord is INCOMPLETE -> exit 0 without --strict, exit 1 with --strict
    partial = [
        [run_id, "C-mn", r, rid, kind, "code", "yes", "pass", ""]
        for r in (1, 2, 3) for rid, kind in (("R-01", "must-never"), ("R-02", "rule"))
    ]
    write(res, partial)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds)]) == 0
    assert "verdict: INCOMPLETE" in capsys.readouterr().out
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds), "--strict"]) == 1
    assert "verdict: INCOMPLETE" in capsys.readouterr().out
    # Adding 1 run for C-ord satisfies the 3/1 schedule and passes --strict with exit 0
    full = partial + [[run_id, "C-ord", 1, "R-02", "rule", "code", "yes", "pass", ""]]
    write(res, full)
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run), "--dataset", str(ds), "--strict"]) == 0
    assert "verdict: PASS" in capsys.readouterr().out
    # --strict without --run must fail with exit 3
    assert sr.main(["x", "score", str(res), "--strict"]) == 3
    assert "--strict requires --run" in capsys.readouterr().out
    # --strict with empty {} run.json must fail with exit 3
    empty_run = tmp_path / "empty_run.json"
    empty_run.write_text("{}", encoding="utf-8")
    assert sr.main(["x", "score", str(res), "--run", str(empty_run), "--strict"]) == 3
    assert "--strict requires a complete --run plan" in capsys.readouterr().out
    # --strict with run.json missing bars and no --rubric must fail with exit 3
    no_rub_run = tmp_path / "no_rub_run.json"
    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--out", str(no_rub_run)]) == 0
    assert sr.main(["x", "score", str(res), "--run", str(no_rub_run), "--strict"]) == 3
    assert "--strict requires rule bars" in capsys.readouterr().out


def test_rubric_cant_catch_column_does_not_break_parsing(tmp_path):
    rub = tmp_path / "rubric.md"
    rub.write_text(
        "| Rule | Kind | Bar | From failure type | Grader | Self-test | Trusted | Can't catch |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| R-01 | must-never | 100% | leak | code | passed | yes | new token format |\n"
        "| R-02 | rule | 90% | drift | judge | n/a | yes | subtle tone |\n",
        encoding="utf-8",
    )
    assert sr.parse_bars(rub) == {"R-01": (1.0, ""), "R-02": (0.9, "")}
    assert sr.parse_kinds(rub) == {"R-01": "must-never", "R-02": "rule"}


def test_thin_evidence_note_and_source_split(tmp_path, capsys):
    # 27/30 at a 90% bar meets point rate but 95% Wilson lower bound is < 90% -> prints thin evidence, still exits 0
    res = tmp_path / "r27.csv"
    write(res, many("C", "R-03", "rule", 27, 30))
    assert sr.main(["x", "score", str(res)]) == 0
    out = capsys.readouterr().out
    assert "verdict: PASS" in out and "met, thin evidence (95% range starts at" in out

    # Source split prints real vs synthetic when both exist, and all-synthetic when none are real
    ds_mix, ds_syn = tmp_path / "mix.csv", tmp_path / "syn.csv"
    ds_mix.write_text("case_id,source\n" + "".join(f"C-{i},{'real' if i < 15 else 'synthetic'}\n" for i in range(30)),
                      encoding="utf-8")
    ds_syn.write_text("case_id,source\n" + "".join(f"C-{i},synthetic\n" for i in range(30)), encoding="utf-8")
    assert sr.main(["x", "score", str(res), "--dataset", str(ds_mix)]) == 0
    out_mix = capsys.readouterr().out
    assert "source split (real vs synthetic)" in out_mix and "R-03: real 15/15, synthetic 12/15" in out_mix
    assert "warning: source labels are unverified without --run" in out_mix
    assert sr.main(["x", "score", str(res), "--dataset", str(ds_syn)]) == 0
    assert "source split: all cases synthetic" in capsys.readouterr().out

    # Untrusted judge scoring 0/6 against 90% must NOT print "met, thin evidence"
    untrusted_zero = tmp_path / "untrusted0.csv"
    write(untrusted_zero, many("C", "R-04", "rule", 0, 6, grader="judge", trusted="no"))
    assert sr.main(["x", "score", str(untrusted_zero)]) == 0
    out_u = capsys.readouterr().out
    assert "verdict: INCOMPLETE" in out_u and "met, thin evidence" not in out_u

    # Replacement dataset relabeling a synthetic case as real must be rejected against recorded run.json
    ds_relabel = tmp_path / "relabel.csv"
    rub = tmp_path / "rubric.md"
    run = tmp_path / "run.json"
    res_syn = tmp_path / "res_syn.csv"
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-03 | rule | 90% |\n", encoding="utf-8")
    ds_relabel.write_text("case_id,source\nC-0,real\n" + "".join(f"C-{i},synthetic\n" for i in range(1, 30)),
                          encoding="utf-8")
    assert sr.main(["x", "record", "--dataset", str(ds_syn), "--prompt-version", "v1", "--model", "m",
                    "--runs", "3", "--rubric", str(rub), "--out", str(run)]) == 0
    syn_id = sr.json.loads(run.read_text())["run_id"]
    write(res_syn, [[syn_id, f"C-{i}", r, "R-03", "rule", "code", "yes", "pass", ""]
                    for i in range(30) for r in (1, 2, 3)])
    assert sr.main(["x", "score", str(res_syn), "--rubric", str(rub), "--run", str(run),
                    "--dataset", str(ds_relabel), "--strict"]) == 3
    assert "conflicts with recorded run plan case sources" in capsys.readouterr().out
    # Disjoint baseline (zero overlapping cases) must fail with exit 3
    disjoint = tmp_path / "disjoint.csv"
    write(disjoint, [["old-run", "OTHER-1", 1, "R-02", "rule", "code", "yes", "pass", ""]])
    assert sr.main(["x", "score", str(res), "--baseline", str(disjoint)]) == 3
    assert "zero overlapping" in capsys.readouterr().out


def test_summary_order_grouped_coverage_and_single_run_note(tmp_path, capsys):
    # FAIL with single run: verdict unchanged, exit 1, failures seen before coverage gaps, grouped coverage, single-run note, missing --run note
    fail_p = tmp_path / "fail.csv"
    write(fail_p, [
        row("C-1", 1, "R-01", "must-never", "pass"),
        row("C-2", 1, "R-01", "must-never", "fail", detail="bad write"),
        row("C-3", 1, "R-01", "must-never", "pass"),
    ])
    assert sr.main(["x", "score", str(fail_p)]) == 1
    out_fail = capsys.readouterr().out
    assert "verdict: FAIL (below bar: R-01 2/3, bar 100% (must-never); missing coverage: 3 must-never case(s) with fewer than 3 runs)" in out_fail
    assert out_fail.index("failures seen") < out_fail.index("coverage gaps")
    assert "R-01 C-2 (run 1): bad write" in out_fail
    assert "R-01: 3 case(s) with fewer than 3 runs (C-1, C-2, C-3)" in out_fail
    assert "Each case ran once. Failures above were observed. Passes are not yet proof." in out_fail
    assert "note: missing cases are not checked without --run" in out_fail

    # INCOMPLETE: verdict unchanged, exit 0 (non-strict), grouped coverage, single-run note without "Failures above"
    inc_p = tmp_path / "inc.csv"
    write(inc_p, [row("C-1", 1, "R-01", "must-never", "pass"), row("C-2", 1, "R-01", "must-never", "pass")])
    assert sr.main(["x", "score", str(inc_p)]) == 0
    out_inc = capsys.readouterr().out
    assert "verdict: INCOMPLETE (every trusted rule met its bar; 2 must-never case(s) with fewer than 3 runs)" in out_inc
    assert "R-01: 2 case(s) with fewer than 3 runs (C-1, C-2)" in out_inc
    assert "Each case ran once. Passes are not yet proof." in out_inc
    assert "Failures above were observed." not in out_inc

    # PASS: verdict unchanged, exit 0, no single-run note when 3 runs
    pass_p = tmp_path / "pass.csv"
    write(pass_p, [row("C-1", r, "R-01", "must-never", "pass") for r in (1, 2, 3)])
    assert sr.main(["x", "score", str(pass_p)]) == 0
    out_pass = capsys.readouterr().out
    assert "verdict: PASS (every rule met its bar)" in out_pass
    assert "Each case ran once." not in out_pass


def test_unverified_failures_separated_and_printed_once(tmp_path, capsys):
    p = tmp_path / "mixed.csv"
    write(p, [
        row("C-1", 1, "R-01", "must-never", "fail", grader="code", trusted="yes", detail="pii leak"),
        row("C-2", 1, "R-02", "must-never", "fail", grader="judge", trusted="yes", detail="judge on must-never"),
        row("C-3", 1, "R-03", "rule", "fail", grader="judge", trusted="no", detail="untrusted judge fail"),
    ])
    assert sr.main(["x", "score", str(p)]) == 1
    out = capsys.readouterr().out
    assert "failures seen" in out
    assert "reported by an unverified grader (check by hand)" in out
    assert out.index("failures seen") < out.index("reported by an unverified grader (check by hand)")
    seen_block = out[out.index("failures seen"):out.index("reported by an unverified grader (check by hand)")]
    unv_block = out[out.index("reported by an unverified grader (check by hand)"):out.index("coverage gaps")]
    assert "R-01 C-1 (run 1): pii leak" in seen_block
    assert "R-02" not in seen_block and "R-03" not in seen_block
    assert "R-02 C-2 (run 1): judge on must-never" in unv_block
    assert "R-03 C-3 (run 1): untrusted judge fail" in unv_block
    assert out.count("pii leak") == 1
    assert "failing cases:" not in out


def test_mixed_code_and_judge_on_same_must_never_rule_sorts_by_row(tmp_path, capsys):
    p = tmp_path / "mixed_same_rule.csv"
    write(p, [
        row("C-1", 1, "R-01", "must-never", "fail", grader="code", trusted="yes", detail="code caught leak"),
        row("C-2", 1, "R-01", "must-never", "fail", grader="judge", trusted="yes", detail="judge caught note"),
    ])
    assert sr.main(["x", "score", str(p)]) == 1
    out = capsys.readouterr().out
    assert "failures seen" in out
    assert "reported by an unverified grader (check by hand)" in out
    seen_block = out[out.index("failures seen"):out.index("reported by an unverified grader (check by hand)")]
    unv_block = out[out.index("reported by an unverified grader (check by hand)"):out.index("coverage gaps")]
    assert "R-01 C-1 (run 1): code caught leak" in seen_block
    assert "C-2" not in seen_block
    assert "R-01 C-2 (run 1): judge caught note" in unv_block
