import csv

import judge_agreement as ja


def rows(pairs, split="test"):
    return [{"case_id": f"C-{i:03d}", "human_label": h, "judge_label": j, "split": split}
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
    data += rows([("fail", "pass")] * 5, split="tuning")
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
