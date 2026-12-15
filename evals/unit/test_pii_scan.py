import pii_scan


def kinds(text):
    return [kind for _, kind, _ in pii_scan.scan_text(text)]


def test_blocks_a_planted_fake_card_number_and_email(tmp_path):
    f = tmp_path / "v1.csv"
    f.write_text("case_id,input\nC-1,\"Refund card 4539 1488 0343 6467 for jane.doe@gmail.com\"\n", encoding="utf-8")
    assert pii_scan.main(["pii_scan.py", str(tmp_path)]) == 1
    assert sorted(kinds(f.read_text(encoding="utf-8"))) == ["card number", "email"]


def test_safe_placeholders_pass(tmp_path):
    (tmp_path / "v1.csv").write_text(
        "C-1,jane@example.com paid with 4111 1111 1111 1111; call 212-555-0142; on 2026-12-15\n", encoding="utf-8")
    assert pii_scan.main(["pii_scan.py", str(tmp_path)]) == 0


def test_finds_secrets_and_ssn():
    found = kinds("ssn 123-45-6789\nsk-abcdefghijklmnopqrstuvwx\nAKIAABCDEFGHIJKLMNOP\npassword=hunter22\n")
    assert {"social security number", "API key", "AWS access key", "password value"} <= set(found)


def test_numbers_that_fail_luhn_are_not_cards():
    assert "card number" not in kinds("order 4539 1488 0343 6468")


def test_matches_are_masked_in_output(tmp_path, capsys):
    (tmp_path / "a.md").write_text("mail jane.doe@gmail.com\n", encoding="utf-8")
    pii_scan.main(["pii_scan.py", str(tmp_path)])
    assert "jane.doe@gmail.com" not in capsys.readouterr().out


def test_missing_path_is_an_error(tmp_path):
    assert pii_scan.main(["pii_scan.py", str(tmp_path / "nope")]) == 2
