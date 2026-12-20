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
    assert sr.main(["x", "score", str(p)]) == 2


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
    assert sr.main(["x", "record", "--dataset", "d.csv"]) == 2


def test_sample_app_results_reproduce():
    """The finished example's saved results score as its report says."""
    from pathlib import Path
    base = Path(__file__).resolve().parents[2] / "examples" / "ticket-summarizer" / "evals" / "ticket-summarizer"
    v1 = sr.summarize(sr.read_results(base / "runs" / "v1" / "results.csv"))
    v2 = sr.summarize(sr.read_results(base / "runs" / "v2" / "results.csv"))
    assert v1["gate_fail"] == ["R-01", "R-02"] and v2["gate_fail"] == []
    assert (v1["rules"]["R-03"]["passes"], v1["rules"]["R-03"]["n"]) == (53, 60)
