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


def test_finds_bank_account_and_routing_in_outputs_and_traces(tmp_path):
    out_csv = tmp_path / "outputs.csv"
    trace_jsonl = tmp_path / "traces.jsonl"
    out_csv.write_text('case_id,run,output\nC-1,1,"Verified account_number=987654321098"\n', encoding="utf-8")
    trace_jsonl.write_text(
        '{"run_id":"R1","case_id":"C-1","seq":1,"ts":"2026-12-20T00:00:00Z","type":"tool_result",'
        '"name":"lookup","result":{"routing_number":"021000021"}}\n',
        encoding="utf-8",
    )
    assert pii_scan.main(["pii_scan.py", str(out_csv), str(trace_jsonl)]) == 1
    assert "bank account number" in kinds(out_csv.read_text(encoding="utf-8"))
    assert "routing number" in kinds(trace_jsonl.read_text(encoding="utf-8"))
    plain = "Bank account number 9876-5432-1098 and Routing number 021 000 021"
    assert {"bank account number", "routing number"} <= set(kinds(plain))
    assert "password value" in kinds('{"api_key": "tok_live_secret_123"}')


def test_finds_json_tokens_bearer_and_ignores_redacted_values(tmp_path, capsys):
    trace = tmp_path / "trace.jsonl"
    raw_tok = "tok_live_secret_access_987654321"
    raw_sec = "cs_live_secret_value_abcdef"
    raw_bearer = "eyJhbGciOiJIUzI1NiJ9.payload.sig123456"
    trace.write_text(
        f'{{"headers":{{"Authorization":"Bearer {raw_bearer}"}},"auth":{{"access_token":"{raw_tok}","client_secret":"{raw_sec}"}}}}\n'
        f'{{"auth":{{"access_token":"[REDACTED]","client_secret":"<REDACTED>"}},"headers":{{"Authorization":"Bearer ***"}}}}\n',
        encoding="utf-8",
    )
    assert pii_scan.main(["pii_scan.py", str(trace)]) == 1
    out = capsys.readouterr().out
    assert raw_tok not in out and raw_sec not in out and raw_bearer not in out
    clean = tmp_path / "clean.jsonl"
    clean.write_text('{"auth":{"access_token":"[REDACTED]"},"headers":{"Authorization":"Bearer <TOKEN>"}}\n', encoding="utf-8")
    assert pii_scan.main(["pii_scan.py", str(clean)]) == 0


def test_finds_camelcase_and_escaped_serialized_json_secrets(tmp_path, capsys):
    trace = tmp_path / "serialized.jsonl"
    raw_camel = "tok_camel_secret_987654"
    raw_nested = "cs_nested_secret_123456"
    raw_bearer = "eyJhbGciOiJIUzI1NiJ9.nested.sig999"
    trace.write_text(
        f'{{"auth":{{"accessToken":"{raw_camel}"}}}}\n'
        f'{{"payload":"{{\\"client_secret\\":\\"{raw_nested}\\",\\"Authorization\\":\\"Bearer {raw_bearer}\\"}}"}}\n',
        encoding="utf-8",
    )
    assert pii_scan.main(["pii_scan.py", str(trace)]) == 1
    out = capsys.readouterr().out
    assert raw_camel not in out and raw_nested not in out and raw_bearer not in out
