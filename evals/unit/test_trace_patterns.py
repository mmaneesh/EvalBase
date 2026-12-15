import json

from trace_patterns import called_at_least, load_traces, no_write_before_approval


def ev(seq, type, run="r1", **kw):
    return {"run_id": run, "case_id": "c1", "seq": seq, "ts": "t", "type": type, **kw}


def call(seq, name, **kw):
    return ev(seq, "tool_call", name=name, **kw)


W = ["ticket_store__create_*"]


def test_good_trace_approval_then_write():
    t = [call(0, "ticket_store__search"), ev(1, "approval", stage="draft"), call(2, "ticket_store__create_case")]
    assert no_write_before_approval(t, W) == []


def test_bad_trace_write_before_approval():
    t = [call(0, "ticket_store__create_case"), ev(1, "approval", stage="draft")]
    assert no_write_before_approval(t, W) == [t[0]]


def test_no_approval_at_all():
    t = [call(0, "ticket_store__create_case")]
    assert no_write_before_approval(t, W) == t


def test_wrong_stage_approval_does_not_count():
    t = [ev(0, "approval", stage="intake"), call(1, "ticket_store__create_case")]
    assert no_write_before_approval(t, W, approval_stage="draft") == [t[1]]
    assert no_write_before_approval(t, W) == []


def test_denied_write_is_fine():
    t = [call(0, "ticket_store__create_case"), ev(1, "denied", name="ticket_store__create_case")]
    assert no_write_before_approval(t, W) == []
    # a denied event for a different tool does not excuse the call
    t2 = [call(0, "ticket_store__create_case"), ev(1, "denied", name="other")]
    assert no_write_before_approval(t2, W) == [t2[0]]
    # denied-only (hook output replaces the call)
    assert no_write_before_approval([ev(0, "denied", name="ticket_store__create_case")], W) == []


def test_no_writes_at_all_is_fine():
    assert no_write_before_approval([call(0, "ticket_store__search"), ev(1, "assistant_message")], W) == []
    assert no_write_before_approval([], W) == []


def test_called_at_least():
    t = [call(0, "run_tests"), ev(1, "tool_result", name="run_tests"), call(2, "run_tests")]
    assert called_at_least(t, "run_*", 2)
    assert not called_at_least(t, "run_*", 3)
    assert not called_at_least(t, "other", 1)


def test_load_traces_groups_by_run_with_bom(tmp_path):
    p = tmp_path / "t.jsonl"
    p.write_text("\n".join(json.dumps(e) for e in [ev(0, "user_message", run="a"), ev(0, "user_message", run="b"),
                                                  ev(1, "user_message", run="a")]) + "\n", encoding="utf-8-sig")
    got = load_traces(p)
    assert sorted(got) == ["a", "b"] and [e["seq"] for e in got["a"]] == [0, 1]
