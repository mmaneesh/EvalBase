import count_failures as cf

HEADER = "case_id,input_summary,output_summary,output_file,note,first_failure,failure_type,severity,decision\n"


def write(tmp_path, rows):
    p = tmp_path / "failure-log.csv"
    p.write_text(HEADER + "".join(rows), encoding="utf-8")
    return str(p)


def test_counts_types_largest_first(tmp_path, capsys):
    p = write(tmp_path, ["C-1,,,,bad,x,invented,high,eval\n", "C-2,,,,bad,x,invented,high,eval\n",
                         "C-3,,,,weak,x,weak-assertion,medium,eval\n", "C-4,,,,no problem found,,none,,\n"])
    assert cf.main(["count_failures.py", p]) == 0
    out = capsys.readouterr().out
    assert "examples read: 4" in out and "invented: 2" in out
    assert out.index("invented: 2") < out.index("weak-assertion: 1")
    assert "eval: 3" in out


def test_rows_without_a_note_mean_not_done(tmp_path, capsys):
    p = write(tmp_path, ["C-1,,,,bad,x,invented,high,eval\n", "C-2,,,,,,,,\n"])
    assert cf.main(["count_failures.py", p]) == 1
    assert "examples with no note yet: 1 (C-2)" in capsys.readouterr().out


def test_missing_column_is_an_error(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text("case_id,note\nC-1,x\n", encoding="utf-8")
    assert cf.main(["count_failures.py", str(p)]) == 2


def test_template_example_counts(capsys):
    assert cf.main(["count_failures.py", str(cf.__file__).replace("scripts/count_failures.py",
                                                                    "assets/failure-log.csv")]) == 0
