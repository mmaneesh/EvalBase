import csv

import judge_agreement as ja


def rows(pairs, split="test", labeler="human-qa"):
    return [{"case_id": f"C-{i:03d}", "human_label": h, "judge_label": j, "split": split, "labeler": labeler}
            for i, (h, j) in enumerate(pairs, 1)]


def write(path, data):
    fields = ["case_id", "rule_id", "output_file", "human_label", "labeler", "split",
              "judge_label", "judge_reason", "judge_version", "notes"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in data:
            w.writerow({k: r.get(k, "") for k in fields})


def test_perfect_judge_is_trusted():
    s = ja.score(rows([("pass", "pass")] * 12 + [("fail", "fail")] * 10))
    assert s["tpr"] == 1.0 and s["tnr"] == 1.0
    assert s["verdict"].startswith("TRUSTED (meets the 0.90")


def test_judge_that_passes_everything_is_not_trusted():
    s = ja.score(rows([("pass", "pass")] * 15 + [("fail", "pass")] * 5))
    assert s["tpr"] == 1.0 and s["tnr"] == 0.0
    assert s["verdict"] == "NOT TRUSTED"


def test_between_minimum_and_target():
    data = [("pass", "pass")] * 17 + [("pass", "fail")] * 3 + [("fail", "fail")] * 9 + [("fail", "pass")]
    s = ja.score(rows(data))
    assert round(s["tpr"], 2) == 0.85 and round(s["tnr"], 2) == 0.90
    assert "below the 0.90 target" in s["verdict"]


def test_too_few_labels():
    s = ja.score(rows([("pass", "pass")] * 5 + [("fail", "fail")] * 5))
    assert s["verdict"] == "NOT TRUSTED"
    assert any("at least 20" in p for p in s["problems"])


def test_no_human_fails_cannot_be_trusted():
    s = ja.score(rows([("pass", "pass")] * 25))
    assert s["tnr"] is None and s["verdict"] == "NOT TRUSTED"


def test_missing_judge_label_blocks_trust():
    data = rows([("pass", "pass")] * 12 + [("fail", "fail")] * 10)
    data[0]["judge_label"] = ""
    s = ja.score(data)
    assert s["verdict"] == "NOT TRUSTED"
    assert any("C-001" in p for p in s["problems"])


def test_only_requested_split_is_scored():
    data = rows([("pass", "pass")] * 12 + [("fail", "fail")] * 10)
    data += [{"case_id": f"T-{i:03d}", "human_label": "fail", "judge_label": "pass", "split": "tuning", "labeler": "human-qa"}
             for i in range(1, 6)]
    assert ja.score(data)["verdict"].startswith("TRUSTED")
    assert ja.score(data, "tuning")["verdict"] == "NOT TRUSTED"


def test_unsure_labels_are_left_out():
    data = rows([("pass", "pass")] * 12 + [("fail", "fail")] * 10 + [("unsure", "pass")] * 3)
    assert ja.score(data)["labels"] == 22


def test_split_is_stratified_and_keeps_existing():
    data = rows([("pass", "")] * 20 + [("fail", "")] * 10, split="")
    data[0]["split"] = "test"
    n = ja.assign_splits(data, seed=1)
    assert n == 29
    assert data[0]["split"] == "test"
    for label in ("pass", "fail"):
        parts = {r["split"] for r in data if r["human_label"] == label}
        assert parts == {"examples", "tuning", "test"}


def test_split_is_repeatable():
    a = rows([("pass", "")] * 10 + [("fail", "")] * 10, split="")
    b = rows([("pass", "")] * 10 + [("fail", "")] * 10, split="")
    ja.assign_splits(a, 7)
    ja.assign_splits(b, 7)
    assert [r["split"] for r in a] == [r["split"] for r in b]


def test_cli_exit_codes(tmp_path, capsys):
    good = tmp_path / "good.csv"
    write(good, rows([("pass", "pass")] * 12 + [("fail", "fail")] * 10))
    assert ja.main(["x", "score", str(good)]) == 0
    bad = tmp_path / "bad.csv"
    write(bad, rows([("pass", "pass")] * 3))
    assert ja.main(["x", "score", str(bad)]) == 1
    assert ja.main(["x", "score", str(tmp_path / "missing.csv")]) == 2
    assert ja.main(["x", "nonsense"]) == 2
    out = capsys.readouterr().out
    assert "verdict: TRUSTED" in out and "verdict: NOT TRUSTED" in out


def test_cli_split_writes_file(tmp_path):
    p = tmp_path / "labels.csv"
    write(p, rows([("pass", "")] * 10 + [("fail", "")] * 10, split=""))
    assert ja.main(["x", "split", str(p), "--seed", "3"]) == 0
    with open(p, newline="", encoding="utf-8") as f:
        assert all(r["split"] for r in csv.DictReader(f))


def test_shipped_template_scores_not_trusted():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    tpl = root / ".agents" / "skills" / "evalbase-judge-check" / "assets" / "judge-labels.csv"
    assert ja.main(["x", "score", str(tpl)]) == 1


# --- a test split with too few human fails is provisional, not trusted (P2) ---

def test_fewer_than_five_test_fails_is_provisional_not_trusted():
    s = ja.score(rows([("pass", "pass")] * 20 + [("fail", "fail")] * 4))
    assert s["tpr"] == 1.0 and s["tnr"] == 1.0
    assert s["verdict"].startswith("PROVISIONAL")
    assert any("4 human fail" in p and "at least 5" in p for p in s["problems"])


def test_five_test_fails_can_be_trusted():
    s = ja.score(rows([("pass", "pass")] * 20 + [("fail", "fail")] * 5))
    assert s["verdict"].startswith("TRUSTED")


def test_provisional_still_fails_a_judge_below_the_minimum():
    s = ja.score(rows([("pass", "pass")] * 20 + [("fail", "pass")] * 3 + [("fail", "fail")]))
    assert s["verdict"] == "NOT TRUSTED"


def test_provisional_exit_code_and_message(tmp_path, capsys):
    p = tmp_path / "labels.csv"
    write(p, rows([("pass", "pass")] * 20 + [("fail", "fail")] * 3))
    assert ja.main(["x", "score", str(p)]) == 1
    out = capsys.readouterr().out
    assert "verdict: PROVISIONAL" in out and "3 human fail" in out


def test_ai_or_stand_in_labeler_cannot_be_trusted(tmp_path):
    data = rows([("pass", "pass")] * 14 + [("fail", "fail")] * 10)
    for r in data:
        r["labeler"] = "AI stand-in"
    s = ja.score(data)
    assert s["verdict"] == "NOT TRUSTED"
    assert any("stand-in" in p for p in s["problems"])
    p = tmp_path / "ai.csv"
    write(p, data)
    assert ja.main(["x", "score", str(p)]) == 1
    for r in data:
        r["labeler"] = ""
    assert ja.score(data)["verdict"] == "NOT TRUSTED"
    for r in data:
        r["labeler"] = "alice (QA)"
    assert ja.score(data)["verdict"].startswith("TRUSTED")


def test_tuning_split_and_mixed_stand_in_tuning_cannot_be_trusted():
    # Scoring tuning directly cannot return TRUSTED even with >= 20 human labels
    tuning_ok = rows([("pass", "pass")] * 14 + [("fail", "fail")] * 10, split="tuning")
    assert ja.score(tuning_ok, "tuning")["verdict"] == "NOT TRUSTED"
    # 10 independent test + 10 AI stand-in tuning cannot sum to 20 to clear TRUSTED
    mixed = (rows([("pass", "pass")] * 5 + [("fail", "fail")] * 5, split="test", labeler="alice (QA)")
             + rows([("pass", "pass")] * 10, split="tuning", labeler="AI stand-in"))
    assert ja.score(mixed, "test")["verdict"] == "NOT TRUSTED"
    # Known-good control: 10 independent tuning + 10 independent test clears 20
    clean = (rows([("pass", "pass")] * 5 + [("fail", "fail")] * 5, split="test", labeler="alice (QA)")
             + [{"case_id": f"T-{i:03d}", "human_label": "pass", "judge_label": "pass", "split": "tuning", "labeler": "bob (QA)"}
                for i in range(1, 11)])
    assert ja.score(clean, "test")["verdict"].startswith("TRUSTED")


def test_duplicate_outputs_and_split_leakage_are_blocked():
    # One failing case copied 5 times cannot satisfy MIN_FAILS=5
    copied = rows([("pass", "pass")] * 17) + [
        {"case_id": "F-001", "output_file": "out.txt", "human_label": "fail", "judge_label": "fail",
         "split": "test", "labeler": "alice (QA)"}
        for _ in range(5)
    ]
    assert ja.score(copied)["verdict"] == "NOT TRUSTED"
    # Same case_id in examples and test is split leakage
    leaked = rows([("pass", "pass")] * 15 + [("fail", "fail")] * 5, split="test", labeler="alice (QA)")
    leaked.append({"case_id": "C-001", "output_file": "ex.txt", "human_label": "pass", "judge_label": "pass",
                   "split": "examples", "labeler": "alice (QA)"})
    s_leak = ja.score(leaked)
    assert s_leak["verdict"] == "NOT TRUSTED"
    assert any("split leakage" in p for p in s_leak["problems"])
    # Legitimate repeated-run control: distinct output_file on same case_id in same split works
    repeated = rows([("pass", "pass")] * 13 + [("fail", "fail")] * 5, split="test", labeler="alice (QA)")
    repeated += [
        {"case_id": "C-001", "output_file": "run2.txt", "human_label": "pass", "judge_label": "pass",
         "split": "test", "labeler": "alice (QA)"},
        {"case_id": "C-001", "output_file": "run3.txt", "human_label": "pass", "judge_label": "pass",
         "split": "test", "labeler": "alice (QA)"},
    ]
    assert ja.score(repeated)["verdict"].startswith("TRUSTED")


def test_shared_output_file_across_cases_and_mixed_rules_are_blocked():
    # 5 different case_ids pointing to the exact same output_file cannot pass MIN_FAILS=5
    shared = rows([("pass", "pass")] * 17, labeler="alice (QA)") + [
        {"case_id": f"F-{i:03d}", "output_file": "same_output.txt", "human_label": "fail", "judge_label": "fail",
         "split": "test", "labeler": "alice (QA)"}
        for i in range(1, 6)
    ]
    s_shared = ja.score(shared)
    assert s_shared["verdict"] == "NOT TRUSTED"
    assert any("duplicate output_file" in p for p in s_shared["problems"])
    # Mixing two rule_ids in one labels file cannot pass
    mixed_rules = rows([("pass", "pass")] * 15 + [("fail", "fail")] * 5, labeler="alice (QA)")
    for i, r in enumerate(mixed_rules):
        r["rule_id"] = "R-01" if i < 10 else "R-02"
        r["output_file"] = f"out_{i}.txt"
    s_mix = ja.score(mixed_rules)
    assert s_mix["verdict"] == "NOT TRUSTED"
    assert any("mix multiple rules" in p for p in s_mix["problems"])
    # Known-good control: distinct row references in the same outputs.csv for one rule pass
    row_refs = rows([("pass", "pass")] * 15 + [("fail", "fail")] * 5, labeler="alice (QA)")
    for i, r in enumerate(row_refs, 1):
        r["rule_id"] = "R-01"
        r["output_file"] = f"outputs.csv#row={i}"
    assert ja.score(row_refs)["verdict"].startswith("TRUSTED")


def test_repeated_single_caught_failure_cannot_inflate_case_level_trust():
    # Judge catches F-001 (repeated 41 times) and misses F-002..F-005 (row TNR=41/45=91%, case TNR=1/5=20%)
    data = rows([("pass", "pass")] * 15, labeler="alice (QA)")
    for i in range(1, 42):
        data.append({"case_id": "F-001", "output_file": f"f1_r{i}.txt", "human_label": "fail", "judge_label": "fail",
                     "split": "test", "labeler": "alice (QA)"})
    for i in range(2, 6):
        data.append({"case_id": f"F-00{i}", "output_file": f"f{i}.txt", "human_label": "fail", "judge_label": "pass",
                     "split": "test", "labeler": "alice (QA)"})
    s = ja.score(data)
    assert round(s["tnr"], 2) == 0.91
    assert round(s["case_tnr"], 2) == 0.20
    assert s["verdict"] == "NOT TRUSTED"
    assert any("case-level true negative rate" in p for p in s["problems"])


def test_mixed_pass_and_fail_outputs_on_same_case_are_not_falsely_rejected():
    # C-001 has 1 passing output and 1 failing output; judge matches both human labels -> 100% trusted
    data = rows([("pass", "pass")] * 14 + [("fail", "fail")] * 5, labeler="alice (QA)")
    data += [
        {"case_id": "C-001", "output_file": "c1_r2.txt", "human_label": "fail", "judge_label": "fail",
         "split": "test", "labeler": "alice (QA)"},
    ]
    s = ja.score(data)
    assert s["case_tpr"] == 1.0 and s["case_tnr"] == 1.0
    assert s["verdict"].startswith("TRUSTED")
