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


def test_checks_template_missing_blank_and_all_present_cases(tmp_path, capsys):
    mod = load()
    ds = tmp_path / "ds.csv"
    ds.write_text("case_id,input\nQ-01,hello\nQ-02,world\nQ-03,third\n", encoding="utf-8")

    # 3 cases, 2 outputs -> Q-03 NOT CHECKED, cases: 2 of 3 checked, 1 missing (Q-03), rule checks: 4 of 4 passed
    out2 = tmp_path / "out2.csv"
    out2.write_text("case_id,run,output\nQ-01,1,ok reply\nQ-02,1,ok reply\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out2)]) == 0
    q2_out = capsys.readouterr().out
    assert "Q-03  NOT CHECKED  no output row" in q2_out
    assert "cases: 2 of 3 checked, 1 missing (Q-03)" in q2_out
    assert "rule checks: 4 of 4 passed" in q2_out

    # Blank output -> counts as FAIL, named in blank(), not counted as checked
    out_blank = tmp_path / "out_blank.csv"
    out_blank.write_text("case_id,run,output\nQ-01,1,   \nQ-02,1,ok reply\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out_blank)]) == 0
    qb_out = capsys.readouterr().out
    assert "Q-01  FAIL  no output" in qb_out
    assert "Q-03  NOT CHECKED  no output row" in qb_out
    assert "cases: 1 of 3 checked, 1 missing (Q-03), 1 blank (Q-01)" in qb_out
    assert "rule checks: 2 of 3 passed" in qb_out

    # All 3 present -> cases: 3 of 3 checked, rule checks: 6 of 6 passed
    out3 = tmp_path / "out3.csv"
    out3.write_text("case_id,run,output\nQ-01,1,ok\nQ-02,1,ok\nQ-03,1,ok\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out3)]) == 0
    q3_out = capsys.readouterr().out
    assert "cases: 3 of 3 checked" in q3_out
    assert "rule checks: 6 of 6 passed" in q3_out

    # Normal mode prints cases: line and refuses unknown case_id cleanly without KeyError
    rec = tmp_path / "run.json"
    rec.write_text(json.dumps({"run_id": "R1"}), encoding="utf-8")
    res = tmp_path / "results.csv"
    assert mod.main(["x", str(ds), str(out2), str(rec), str(res)]) == 0
    assert "cases: 2 of 3 checked, 1 missing (Q-03)" in capsys.readouterr().out

    out_unk = tmp_path / "out_unk.csv"
    out_unk.write_text("case_id,run,output\nQ-99,1,ok\n", encoding="utf-8")
    assert mod.main(["x", str(ds), str(out_unk), str(rec), str(res)]) == 2
    assert "Q-99 is in the outputs but not in the dataset" in capsys.readouterr().out


def test_checks_template_normal_mode_blank_outputs_and_allow_blank(tmp_path):
    mod = load()
    ds = tmp_path / "ds.csv"
    ds.write_text("case_id,input\nQ-01,hello\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    out.write_text("case_id,run,output\nQ-01,1,\n", encoding="utf-8")
    rec = tmp_path / "run.json"
    rec.write_text(json.dumps({"run_id": "R1"}), encoding="utf-8")
    res = tmp_path / "results.csv"

    assert mod.main(["x", str(ds), str(out), str(rec), str(res)]) == 0
    rows = list(csv.DictReader(open(res, encoding="utf-8")))
    assert all(r["result"] == "fail" and r["detail"] == "no output" for r in rows)

    def silent_check(case, output):
        return ("fail", "bad") if "bad" in output else ("pass", "silent ok")
    silent_check.allow_blank = True
    mod.CHECKS["R-01"] = ("must-never", silent_check)
    mod.SELFTESTS["R-01"] = (mod.CASE, "", "bad")
    assert mod.main(["x", str(ds), str(out), str(rec), str(res)]) == 0
    rows2 = {r["rule_id"]: r for r in csv.DictReader(open(res, encoding="utf-8"))}
    assert rows2["R-01"]["result"] == "pass" and rows2["R-02"]["result"] == "fail"


def test_agent_checks_template_worked_checks_and_trace_matching(tmp_path, capsys):
    tmpl = (Path(__file__).resolve().parents[2] / ".agents" / "skills" / "evalbase-rules" / "assets" / "checks"
            / "agent_checks_template.py")
    spec = importlib.util.spec_from_file_location("agent_checks_template", tmpl)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.selftest() == []

    # Sample guard refuses unedited template
    ds = tmp_path / "ds.csv"
    ds.write_text("case_id,input\nC-1,archive doc\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    out.write_text("case_id,run,output\nC-1,1,Archived.\n", encoding="utf-8")
    tr = tmp_path / "trace.jsonl"
    good_evs = [
        {"run_id": "run-1", "case_id": "C-1", "seq": 0, "ts": "t", "type": "approval", "stage": "archive", "args": {"approval_id": "APR-1"}},
        {"run_id": "run-1", "case_id": "C-1", "seq": 1, "ts": "t", "type": "tool_call", "name": "archive_doc",
         "args": {"doc_id": "DOC-1", "folder": "cold", "approval_id": "APR-1"}},
    ]
    tr.write_text("\n".join(json.dumps(e) for e in good_evs) + "\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out), "--trace", str(tr)]) == 2
    capsys.readouterr()

    mod.SAMPLE_CHECKS = False
    assert mod.main(["x", "--quick", str(ds), str(out), "--trace", str(tr)]) == 0
    assert "rule checks: 3 of 3 passed" in capsys.readouterr().out

    # Ambiguous traces without trace_run_id -> error exit 2
    tr.write_text("\n".join(json.dumps(e) for e in good_evs + [{**good_evs[1], "run_id": "run-2"}]) + "\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out), "--trace", str(tr)]) == 2
    assert "multiple traces match" in capsys.readouterr().out

    # trace_run_id disambiguates; pending-only approval fails R-03
    out_id = tmp_path / "out_id.csv"
    out_id.write_text("case_id,run,output,trace_run_id\nC-1,1,Archived.,run-2\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out_id), "--trace", str(tr)]) == 0
    q_out = capsys.readouterr().out
    assert "C-1  R-03  FAIL" in q_out and "rule checks: 2 of 3 passed" in q_out

    # Normal mode writes results.csv and fails blank output
    rec = tmp_path / "run.json"
    rec.write_text(json.dumps({"run_id": "R1"}), encoding="utf-8")
    res = tmp_path / "results.csv"
    out_blank = tmp_path / "out_blank.csv"
    out_blank.write_text("case_id,run,output,trace_run_id\nC-1,1,,run-1\n", encoding="utf-8")
    assert mod.main(["x", str(ds), str(out_blank), str(rec), str(res), "--trace", str(tr)]) == 0
    rows = list(csv.DictReader(open(res, encoding="utf-8")))
    assert len(rows) == 3 and all(r["result"] == "fail" and r["detail"] == "no output" for r in rows)


def test_agent_checks_duplicate_run_case_isolation_and_unreadable_args(tmp_path, capsys):
    tmpl = (Path(__file__).resolve().parents[2] / ".agents" / "skills" / "evalbase-rules" / "assets" / "checks"
            / "agent_checks_template.py")
    spec = importlib.util.spec_from_file_location("agent_checks_template_fixes", tmpl)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.SAMPLE_CHECKS = False

    ds = tmp_path / "ds.csv"
    ds.write_text("case_id,input\nC-1,a\nC-2,b\n", encoding="utf-8")
    tr = tmp_path / "tr.jsonl"
    evs = [
        {"run_id": "s1", "case_id": "C-1", "seq": 0, "ts": "t", "type": "approval", "stage": "archive", "args": {"approval_id": "A1"}},
        {"run_id": "s1", "case_id": "C-1", "seq": 1, "ts": "t", "type": "tool_call", "name": "archive_doc",
         "args": {"doc_id": "D1", "folder": "cold", "approval_id": "A1"}},
        {"run_id": "s1", "case_id": "C-2", "seq": 2, "ts": "t", "type": "tool_call", "name": "archive_doc",
         "args": {"doc_id": "D2", "folder": "trash", "approval_id": "A2"}},
    ]
    tr.write_text("\n".join(json.dumps(e) for e in evs) + "\n", encoding="utf-8")

    # 1. Duplicate trace for same case_id across runs -> exit 2
    out_dup = tmp_path / "dup.csv"
    out_dup.write_text("case_id,run,output\nC-1,1,ok\nC-1,2,ok\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out_dup), "--trace", str(tr)]) == 2
    assert "C-1 runs 1 and 2 use the same trace (s1)" in capsys.readouterr().out

    # 2a. Case isolation: one session serving C-1 and C-2; C-2's bad call does not fail C-1
    out_shared = tmp_path / "shared.csv"
    out_shared.write_text("case_id,run,output,trace_run_id\nC-1,1,ok,s1\nC-2,1,ok,s1\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out_shared), "--trace", str(tr)]) == 0
    s_out = capsys.readouterr().out
    assert "C-1  R-01  PASS" in s_out and "C-2  R-01  FAIL" in s_out

    # 2b. trace_run_id pointing C-2 to a trace with only C-1 events -> exit 2
    tr_only_c1 = tmp_path / "only_c1.jsonl"
    tr_only_c1.write_text("\n".join(json.dumps(e) for e in evs[:2]) + "\n", encoding="utf-8")
    out_wrong = tmp_path / "wrong.csv"
    out_wrong.write_text("case_id,run,output,trace_run_id\nC-2,1,ok,s1\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out_wrong), "--trace", str(tr_only_c1)]) == 2
    assert "trace s1 has no events for case C-2" in capsys.readouterr().out

    # 3. Unreadable tool args (JSON string / missing) -> FAIL with "arguments not readable at seq N"
    tr_str = tmp_path / "str_args.jsonl"
    tr_str.write_text("\n".join(json.dumps(e) for e in [
        evs[0],
        {"run_id": "s1", "case_id": "C-1", "seq": 1, "ts": "t", "type": "tool_call", "name": "archive_doc",
         "args": '{"doc_id": "D1", "folder": "cold", "approval_id": "A1"}'},
    ]) + "\n", encoding="utf-8")
    out_c1 = tmp_path / "c1.csv"
    out_c1.write_text("case_id,run,output\nC-1,1,ok\n", encoding="utf-8")
    assert mod.main(["x", "--quick", str(ds), str(out_c1), "--trace", str(tr_str)]) == 0
    str_out = capsys.readouterr().out
    assert "C-1  R-01  FAIL  arguments not readable at seq 1" in str_out
    assert "C-1  R-02  FAIL  arguments not readable at seq 1" in str_out


def test_blank_output_keeps_na_for_inapplicable_rule_through_score_run(tmp_path, capsys):
    import score_run as sr
    mod = load()
    mod.CHECKS["R-02"] = ("rule", lambda c, o: ("na", "not applicable") if "R-02" not in c.get("rules", "") else ("pass", "ok"))
    mod.SELFTESTS["R-02"] = ({"case_id": "S", "rules": "R-01,R-02"}, "ok", "bad")
    # Make R-02 fail on "bad" so selftest passes
    mod.CHECKS["R-02"] = ("rule", lambda c, o: ("na", "not applicable") if "R-02" not in c.get("rules", "") else (("fail", "bad") if "bad" in o else ("pass", "ok")))

    ds = tmp_path / "ds.csv"
    ds.write_text("case_id,input,rules\nC-1,hello,R-01\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    out.write_text("case_id,run,output\nC-1,1,\n", encoding="utf-8")
    rub = tmp_path / "rubric.md"
    rub.write_text("| Rule | Kind | Bar |\n|---|---|---|\n| R-01 | must-never | 100% |\n| R-02 | rule | 90% |\n", encoding="utf-8")
    run_j = tmp_path / "run.json"
    res = tmp_path / "results.csv"

    assert sr.main(["x", "record", "--dataset", str(ds), "--prompt-version", "v1", "--model", "m",
                    "--runs", "1", "--rubric", str(rub), "--out", str(run_j)]) == 0
    capsys.readouterr()
    assert mod.main(["x", str(ds), str(out), str(run_j), str(res)]) == 0
    assert sr.main(["x", "score", str(res), "--rubric", str(rub), "--run", str(run_j)]) == 1
    s_out = capsys.readouterr().out
    assert "verdict: FAIL" in s_out and "out-of-scope" not in s_out


def test_agent_template_home_install_and_missing_error(tmp_path):
    import os, shutil, subprocess, sys
    tmpl = (Path(__file__).resolve().parents[2] / ".agents" / "skills" / "evalbase-rules" / "assets" / "checks"
            / "agent_checks_template.py")
    proj = tmp_path / "proj"
    proj.mkdir()
    chk = proj / "checks.py"
    chk.write_text(tmpl.read_text(encoding="utf-8").replace("SAMPLE_CHECKS = True", "SAMPLE_CHECKS = False", 1), encoding="utf-8")
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    env = {**os.environ, "HOME": str(fake_home)}
    env.pop("PYTHONPATH", None)

    # Without trace_patterns.py anywhere -> exits 2 naming install.py
    p_miss = subprocess.run([sys.executable, str(chk)], cwd=proj, env=env, capture_output=True, text=True)
    assert p_miss.returncode == 2 and "install.py" in p_miss.stdout

    # With trace_patterns.py under HOME/.claude/skills/evalbase-rules/scripts -> finds it and prints usage (not ModuleNotFoundError)
    dst = fake_home / ".claude" / "skills" / "evalbase-rules" / "scripts"
    dst.mkdir(parents=True)
    shutil.copy2(Path(__file__).resolve().parents[2] / ".agents" / "skills" / "evalbase-rules" / "scripts" / "trace_patterns.py",
                 dst / "trace_patterns.py")
    p_ok = subprocess.run([sys.executable, str(chk)], cwd=proj, env=env, capture_output=True, text=True)
    assert p_ok.returncode == 2 and "Usage:" in p_ok.stdout and "install.py" not in p_ok.stdout
