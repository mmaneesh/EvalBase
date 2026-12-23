import csv
import importlib.util
import json
from pathlib import Path

TEMPLATE = (Path(__file__).resolve().parents[2] / ".agents" / "skills" / "evalbase-rules" / "assets" / "checks"
            / "checks_template.py")


def load():
    spec = importlib.util.spec_from_file_location("checks_template", TEMPLATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.SAMPLE_CHECKS = False
    return mod


def files(tmp_path):
    ds = tmp_path / "dataset.csv"
    ds.write_text("case_id,input\nC-1,ticket\nC-2,ticket ACCT-1\n", encoding="utf-8")
    out = tmp_path / "outputs.csv"
    out.write_text("case_id,run,output\nC-1,1,short\nC-2,1,has ACCT-99\n", encoding="utf-8")
    rec = tmp_path / "run.json"
    rec.write_text(json.dumps({"run_id": "R1"}), encoding="utf-8")
    return ds, out, rec, tmp_path / "results.csv"


def test_template_self_tests_pass():
    assert load().selftest() == []


def test_template_writes_results_rows(tmp_path):
    ds, out, rec, res = files(tmp_path)
    assert load().main(["x", str(ds), str(out), str(rec), str(res)]) == 0
    rows = list(csv.DictReader(open(res, encoding="utf-8")))
    assert len(rows) == 4
    assert {r["run_id"] for r in rows} == {"R1"}
    bad = [r for r in rows if r["case_id"] == "C-2" and r["rule_id"] == "R-01"][0]
    assert bad["result"] == "fail" and bad["kind"] == "must-never"


def test_check_without_self_test_scores_nothing(tmp_path):
    mod = load()
    mod.CHECKS["R-03"] = ("rule", lambda case, output: ("pass", ""))
    ds, out, rec, res = files(tmp_path)
    assert mod.main(["x", str(ds), str(out), str(rec), str(res)]) == 1
    assert not res.exists()


def test_check_that_cannot_fail_is_refused(tmp_path):
    mod = load()
    mod.CHECKS["R-03"] = ("rule", lambda case, output: ("pass", ""))
    mod.SELFTESTS["R-03"] = (mod.CASE, "good", "bad")
    assert mod.selftest() == ["R-03"]


def test_judge_rows_copied_untrusted(tmp_path):
    ds, out, rec, res = files(tmp_path)
    judge = tmp_path / "judge.csv"
    judge.write_text("case_id,run,rule_id,verdict,reason\nC-1,1,R-09,PASS,ok\n", encoding="utf-8")
    assert load().main(["x", str(ds), str(out), str(rec), str(res), "--judge", str(judge)]) == 0
    row = [r for r in csv.DictReader(open(res, encoding="utf-8")) if r["rule_id"] == "R-09"][0]
    assert row["trusted"] == "no" and row["result"] == "pass" and row["grader"] == "judge"
