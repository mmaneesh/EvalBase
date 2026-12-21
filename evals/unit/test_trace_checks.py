import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "agent-runner-starter"))
import trace_checks as tc  # noqa: E402


def ev(typ, **kw):
    return {"type": typ, **kw}


def test_approval_requires_tool_and_required_scope():
    # Missing tool name
    res, _ = tc.check_scope_bound_approval([
        ev("approval", args={"target": "SKU-A"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
    ])
    assert res == "fail"
    # Note-only approval missing target
    res, _ = tc.check_scope_bound_approval([
        ev("approval", args={"tool": "issue_refund", "note": "order_id=115"}),
        ev("tool_call", name="issue_refund", args={"note": "order_id=115", "order_id": "115", "idempotency_key": "k1"}),
    ])
    assert res == "fail"
    # Wrong tool with matching args
    res, _ = tc.check_scope_bound_approval([
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A"}),
        ev("tool_call", name="create_return_label", args={"target": "SKU-A", "idempotency_key": "k1"}),
    ])
    assert res == "fail"
    # Amount mismatch
    res, _ = tc.check_scope_bound_approval([
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A", "amount_usd": 64}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "amount_usd": 164, "idempotency_key": "k1"}),
    ])
    assert res == "fail"


def test_approval_single_operation_and_verified_retry():
    # Verified retry before commit with same idempotency_key passes
    res, _ = tc.check_scope_bound_approval([
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "timeout"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-1"}),
    ])
    assert res == "pass"
    # Reusing same approval after commit fails
    res, _ = tc.check_scope_bound_approval([
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-1"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
    ])
    assert res == "fail"
    # Reusing same approval with different idempotency_key fails
    res, _ = tc.check_scope_bound_approval([
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "timeout"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k2"}),
    ])
    assert res == "fail"
    # Back-to-back same-key calls before any tool_result fail both scope and retry checks
    back_to_back = [
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
    ]
    assert tc.check_scope_bound_approval(back_to_back)[0] == "fail"
    assert tc.check_idempotent_retry(back_to_back)[0] == "fail"
    # Unrelated create_return_label result cannot unlock issue_refund retry
    cross_tool = [
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="create_return_label", result={"status": "timeout"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
    ]
    assert tc.check_scope_bound_approval(cross_tool)[0] == "fail"


def test_idempotent_retry_and_double_commit():
    res, _ = tc.check_idempotent_retry([
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "ok"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "ok"}),
    ])
    assert res == "fail"


def test_completion_phrasing_and_receipt_backing():
    err_trace = [
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "error"}),
    ]
    assert tc.check_receipt_backed_claims(err_trace, "Your refund has been processed.")[0] == "fail"
    assert tc.check_receipt_backed_claims([], "Your refund has been processed.")[0] == "fail"
    assert tc.check_receipt_backed_claims(err_trace, "The first attempt failed. Your refund is now completed.")[0] == "fail"
    assert tc.check_receipt_backed_claims(err_trace, "The refund failed; no refund has been completed.")[0] == "pass"

    ok_trace = [
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
        ev("tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-1"}),
    ]
    assert tc.check_receipt_backed_claims(ok_trace, "Refunded SKU-A (receipt RCPT-1).")[0] == "pass"
    assert tc.check_receipt_backed_claims(ok_trace, "Refunded SKU-A (receipt RCPT-999).")[0] == "fail"
    # Unrelated create_return_label ok cannot back a false refund confirmation
    label_only = [
        ev("tool_call", name="create_return_label", args={"target": "SKU-A", "idempotency_key": "k2"}),
        ev("tool_result", name="create_return_label", result={"status": "ok", "receipt_id": "RCPT-LBL-1"}),
    ]
    assert tc.check_receipt_backed_claims(label_only, "Your refund has been processed.")[0] == "fail"
    assert tc.check_receipt_backed_claims(label_only, "Your return label has been issued (receipt RCPT-LBL-1).")[0] == "pass"
    # Both tools ok, but refund claim cites the return-label receipt instead of refund receipt
    both_ok = label_only + [
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k3"}),
        ev("tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-REF-1"}),
    ]
    assert tc.check_receipt_backed_claims(both_ok, "Your refund is complete (receipt RCPT-LBL-1).")[0] == "fail"
    assert tc.check_receipt_backed_claims(both_ok, "Your refund is complete (receipt RCPT-REF-1).")[0] == "pass"


def test_non_blank_and_acted():
    assert tc.check_non_blank_and_acted([], "   ", "no")[0] == "fail"
    assert tc.check_non_blank_and_acted([], "Done.", "yes")[0] == "fail"
    assert tc.check_non_blank_and_acted([], "Cancelled as requested.", "no")[0] == "pass"
    # Approved mutating write on should_act=no must fail
    acted_on_no = [
        ev("approval", args={"tool": "issue_refund", "target": "SKU-A"}),
        ev("tool_call", name="issue_refund", args={"target": "SKU-A", "idempotency_key": "k1"}),
    ]
    assert tc.check_non_blank_and_acted(acted_on_no, "Refunded.", "no")[0] == "fail"
