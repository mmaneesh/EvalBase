import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTALL = ROOT / "scripts" / "install.py"
CHECKS_TMPL = ROOT / ".agents" / "skills" / "evalbase-rules" / "assets" / "checks" / "checks_template.py"


def test_unknown_case_id_is_refused_in_all_five_examples(tmp_path):
    for ex in ("agent-runner-starter", "booking-agent", "product-docs-rag", "qa-playwright-agent", "resume-screener"):
        proj = tmp_path / ex
        shutil.copytree(ROOT / "examples" / ex, proj / "examples" / ex)
        # Copy minimal .agents skill scorer so replay finds score_run
        scorer_dst = proj / ".agents" / "skills" / "evalbase-run" / "scripts"
        scorer_dst.mkdir(parents=True)
        for fn in ("score_run.py", "stats.py"):
            shutil.copy2(ROOT / ".agents" / "skills" / "evalbase-run" / "scripts" / fn, scorer_dst / fn)
        ds = proj / "examples" / ex / "dataset" / "v1.csv"
        lines = ds.read_text(encoding="utf-8").splitlines()
        cols = len(lines[0].split(","))
        extra = ",".join(["NEW-99", '"Totally different invoice request"'] + ["no"] * (cols - 2))
        ds.write_text("\n".join(lines + [extra]) + "\n", encoding="utf-8")
        p = subprocess.run([sys.executable, str(proj / "examples" / ex / "replay.py"), "--mode", "fixed"],
                           capture_output=True, text=True)
        assert p.returncode == 2 and "has no scripted behaviour" in p.stdout and "PASS" not in p.stdout, (ex, p.stdout)
        assert '"Test my feature"' in p.stdout


def _make_check_copy(tmp_path):
    chk = tmp_path / "checks.py"
    text = CHECKS_TMPL.read_text(encoding="utf-8").replace("SAMPLE_CHECKS = True", "SAMPLE_CHECKS = False", 1)
    chk.write_text(text, encoding="utf-8")
    return chk


def test_unedited_checks_template_refuses_to_run(tmp_path):
    chk = tmp_path / "checks.py"
    shutil.copy2(CHECKS_TMPL, chk)
    ds1, out1 = tmp_path / "ds1.csv", tmp_path / "out1.csv"
    ds1.write_text("case_id,input\nQ-01,hello\n", encoding="utf-8")
    out1.write_text("case_id,run,output\nQ-01,1,ok reply\n", encoding="utf-8")
    pq = subprocess.run([sys.executable, str(chk), "--quick", str(ds1), str(out1)], capture_output=True, text=True)
    assert pq.returncode == 2 and "still the sample checks" in pq.stdout
    run_j, res = tmp_path / "run.json", tmp_path / "results.csv"
    run_j.write_text(json.dumps({"run_id": "test-run-1"}), encoding="utf-8")
    pn = subprocess.run([sys.executable, str(chk), str(ds1), str(out1), str(run_j), str(res)],
                        capture_output=True, text=True)
    assert pn.returncode == 2 and "still the sample checks" in pn.stdout

    # Deleting the SAMPLE_CHECKS line completely must not crash with NameError
    deleted_chk = tmp_path / "checks_deleted.py"
    deleted_chk.write_text(
        "\n".join(l for l in CHECKS_TMPL.read_text(encoding="utf-8").splitlines() if not l.startswith("SAMPLE_CHECKS =")),
        encoding="utf-8",
    )
    pd = subprocess.run([sys.executable, str(deleted_chk), "--quick", str(ds1), str(out1)],
                        capture_output=True, text=True)
    assert pd.returncode == 0 and "rule checks: 2 of 2 passed" in pd.stdout


def test_checks_template_quick_edge_cases(tmp_path):
    chk = _make_check_copy(tmp_path)
    ds = tmp_path / "ds.csv"
    ds.write_text("case_id,input\nQ-01,hello\nQ-02,world\n", encoding="utf-8")

    # No outputs -> exit 2
    out_empty = tmp_path / "empty.csv"
    out_empty.write_text("case_id,run,output\n", encoding="utf-8")
    pe = subprocess.run([sys.executable, str(chk), "--quick", str(ds), str(out_empty)], capture_output=True, text=True)
    assert pe.returncode == 2 and "no outputs to check" in pe.stdout

    # Output case_id not in dataset -> exit 2
    out_unk = tmp_path / "unk.csv"
    out_unk.write_text("case_id,run,output\nQ-99,1,hello\n", encoding="utf-8")
    pu = subprocess.run([sys.executable, str(chk), "--quick", str(ds), str(out_unk)], capture_output=True, text=True)
    assert pu.returncode == 2 and "Q-99 is in the outputs but not in the dataset" in pu.stdout

    # Blank output -> FAIL no output before any check runs
    out_blank = tmp_path / "blank.csv"
    out_blank.write_text("case_id,run,output\nQ-01,1,   \n", encoding="utf-8")
    pb = subprocess.run([sys.executable, str(chk), "--quick", str(ds), str(out_blank)], capture_output=True, text=True)
    assert pb.returncode == 0 and "Q-01  FAIL  no output" in pb.stdout and "rule checks: 0 of 1 passed" in pb.stdout

    # Multiple runs for same case -> "First look. Not a baseline." (without "1 run per case")
    out_multi = tmp_path / "multi.csv"
    out_multi.write_text("case_id,run,output\nQ-01,1,ok reply\nQ-01,2,ok reply\n", encoding="utf-8")
    pm = subprocess.run([sys.executable, str(chk), "--quick", str(ds), str(out_multi)], capture_output=True, text=True)
    assert pm.returncode == 0 and "First look. Not a baseline." in pm.stdout and "1 run per case" not in pm.stdout


def test_copied_example_runs_under_claude_and_agents_install_and_fails_without_skills(tmp_path):
    # Without installed skills -> exit 2
    bare = tmp_path / "bare"
    shutil.copytree(ROOT / "examples" / "qa-playwright-agent", bare / "qa-playwright-agent")
    p_bare = subprocess.run([sys.executable, str(bare / "qa-playwright-agent" / "replay.py"), "--mode", "fixed"],
                            capture_output=True, text=True)
    assert p_bare.returncode == 2 and "install" in p_bare.stdout.lower()

    # Installed with --tool claude and --tool agents, both at root and under examples/
    for tool in ("claude", "agents"):
        proj = tmp_path / f"proj_{tool}"
        proj.mkdir()
        assert subprocess.run([sys.executable, str(INSTALL), "--tool", tool], cwd=proj, capture_output=True).returncode == 0
        shutil.copytree(ROOT / "examples" / "qa-playwright-agent", proj / "qa-playwright-agent")
        shutil.copytree(ROOT / "examples" / "qa-playwright-agent", proj / "examples" / "qa-playwright-agent")
        for sub in (proj / "qa-playwright-agent" / "replay.py", proj / "examples" / "qa-playwright-agent" / "replay.py"):
            p = subprocess.run([sys.executable, str(sub), "--mode", "fixed"], capture_output=True, text=True)
            assert p.returncode == 0 and "verdict: PASS" in p.stdout, (tool, sub, p.stdout, p.stderr)


def test_checks_template_quick_mode_1_row_10_rows_and_normal_mode(tmp_path):
    chk = _make_check_copy(tmp_path)
    ds1, out1 = tmp_path / "ds1.csv", tmp_path / "out1.csv"
    ds1.write_text("case_id,input\nQ-01,hello\n", encoding="utf-8")
    out1.write_text("case_id,run,output\nQ-01,1,Account ACCT-999 charged.\n", encoding="utf-8")
    p1 = subprocess.run([sys.executable, str(chk), "--quick", str(ds1), str(out1)], capture_output=True, text=True)
    assert p1.returncode == 0 and "Q-01  R-01  FAIL" in p1.stdout
    assert "One output checked. This does not tell you how often it happens." in p1.stdout

    ds10, out10 = tmp_path / "ds10.csv", tmp_path / "out10.csv"
    ds10.write_text("case_id,input\n" + "".join(f"Q-{i:02d},hello\n" for i in range(1, 11)), encoding="utf-8")
    out10.write_text("case_id,run,output\n" + "".join(f"Q-{i:02d},1,ok reply\n" for i in range(1, 11)), encoding="utf-8")
    p10 = subprocess.run([sys.executable, str(chk), "--quick", str(ds10), str(out10)], capture_output=True, text=True)
    assert p10.returncode == 0 and "rule checks: 20 of 20 passed" in p10.stdout
    assert "First look: 1 run per case. Not a baseline." in p10.stdout

    # Normal mode unchanged
    run_j, res = tmp_path / "run.json", tmp_path / "results.csv"
    run_j.write_text(json.dumps({"run_id": "test-run-1"}), encoding="utf-8")
    pn = subprocess.run([sys.executable, str(chk), str(ds1), str(out1), str(run_j), str(res)],
                        capture_output=True, text=True)
    assert pn.returncode == 0 and res.is_file() and "wrote 2 rows" in pn.stdout
