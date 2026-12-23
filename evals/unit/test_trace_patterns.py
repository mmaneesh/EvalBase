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


def test_load_traces_missing_field_message(tmp_path):
    p = tmp_path / "foreign.jsonl"
    p.write_text(json.dumps({"session_id": "s1", "event_type": "tool_call"}) + "\n", encoding="utf-8")
    try:
        load_traces(p)
        assert False, "expected ValueError"
    except ValueError as exc:
        msg = str(exc)
        assert "run_id" in msg and "trace-event.schema.json" in msg


def test_no_write_before_approval_with_id_key():
    # Matching approval_id passes
    good = [
        ev(0, "approval", stage="archive", args={"approval_id": "APR-1"}),
        call(1, "ticket_store__create_case", args={"approval_id": "APR-1"}),
    ]
    assert no_write_before_approval(good, W, id_key="approval_id") == []

    # Approval in result also passes
    good_res = [
        ev(0, "approval", stage="archive", result={"approval_id": "APR-2"}),
        call(1, "ticket_store__create_case", args={"approval_id": "APR-2"}),
    ]
    assert no_write_before_approval(good_res, W, id_key="approval_id") == []

    # Wrong approval_id fails
    wrong_id = [
        ev(0, "approval", stage="archive", args={"approval_id": "APR-1"}),
        call(1, "ticket_store__create_case", args={"approval_id": "APR-OTHER"}),
    ]
    assert no_write_before_approval(wrong_id, W, id_key="approval_id") == [wrong_id[1]]

    # Pending-only (tool_result, not approval) fails
    pending_only = [
        ev(0, "tool_result", name="prepare", result={"approval_id": "APR-1"}),
        call(1, "ticket_store__create_case", args={"approval_id": "APR-1"}),
    ]
    assert no_write_before_approval(pending_only, W, id_key="approval_id") == [pending_only[1]]
