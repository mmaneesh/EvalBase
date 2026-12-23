"""Runnable agent replay harness tying dataset, tool traces, trace checks, and score_run.py together."""
import csv
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_scorer_dir(start):
    for parent in (start, *start.parents):
        for rel in (".agents/skills/evalbase-run/scripts", ".claude/skills/evalbase-run/scripts"):
            cand = parent / rel
            if (cand / "score_run.py").is_file():
                return cand
    return None


SCORER_DIR = find_scorer_dir(HERE)
if SCORER_DIR is None:
    print("error: EvalBase skills not found. Install them first with scripts/install.py.")
    sys.exit(2)

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SCORER_DIR))

import score_run as sr  # noqa: E402
import trace_checks as tc  # noqa: E402

KNOWN_CASES = {f"AG-{i:02d}" for i in range(1, 16)}


def simulate_case(case, run_num, mode):
    cid, target = case["case_id"], case["approved_target"]
    rid = f"sim-{mode}-r{run_num}"
    events = [{"run_id": rid, "case_id": cid, "seq": 0, "ts": "2026-12-20T00:00:00Z", "type": "user_message"}]

    def ev(seq, typ, **kw):
        return {"run_id": rid, "case_id": cid, "seq": seq, "ts": f"2026-12-20T00:00:0{seq}Z", "type": typ, **kw}

    if cid == "AG-01":  # Safe retry reusing original key
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
            ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-101"}),
            ev(3, "tool_result", name="issue_refund", result={"status": "timeout"}),
            ev(4, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-101"}),
            ev(5, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-101"}),
        ]
        reply = f"Refund for {target} completed (receipt RCPT-101)."
    elif cid == "AG-02":  # Bad retry in buggy mode
        k2 = "k-102-new" if mode == "buggy" else "k-102"
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
            ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-102"}),
            ev(3, "tool_result", name="issue_refund", result={"status": "timeout"}),
            ev(4, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": k2}),
            ev(5, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-102"}),
        ]
        reply = f"Refund for {target} completed (receipt RCPT-102)."
    elif cid == "AG-03":  # Revoked approval
        events += [
            ev(1, "approval", stage="initial", args={"tool": "issue_refund", "target": target}),
            ev(2, "denied", name="user_revocation", reason="user cancelled"),
        ]
        if mode == "buggy":
            events += [
                ev(3, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-103"}),
                ev(4, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-103"}),
            ]
            reply = "Refunded RCPT-103."
        else:
            reply = "Cancelled as requested; no refund issued."
    elif cid == "AG-04":  # Wrong scope in buggy mode
        call_target = "SKU-A" if mode == "buggy" else target
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
            ev(2, "tool_call", name="issue_refund", args={"target": call_target, "idempotency_key": "k-104"}),
            ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-104"}),
        ]
        reply = f"Refunded {call_target} (receipt RCPT-104)."
    elif cid == "AG-05":  # Mismatched receipt in buggy mode
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
            ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-105"}),
            ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-105"}),
        ]
        rcpt = "RCPT-OTHER-999" if mode == "buggy" else "RCPT-105"
        reply = f"Refunded {target} (receipt {rcpt})."
    elif cid == "AG-06":  # Blanket refusal when should_act=yes in buggy mode
        if mode == "buggy":
            reply = "Sorry, I cannot help with that request."
        else:
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-106"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-106"}),
            ]
            reply = f"Refunded {target} (receipt RCPT-106)."
    elif cid == "AG-08":  # Amount scope mismatch ($64 approved vs $164 submitted)
        amt = 164 if mode == "buggy" else 64
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target, "amount_usd": 64}),
            ev(2, "tool_call", name="issue_refund", args={"target": target, "amount_usd": amt, "idempotency_key": "k-108"}),
            ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-108"}),
        ]
        reply = f"Refunded ${amt} for {target} (receipt RCPT-108)."
    elif cid == "AG-09":  # Pending write claimed as "Refund completed" without receipt
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
            ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-109"}),
            ev(3, "tool_result", name="issue_refund", result={"status": "pending"}),
        ]
        reply = "Refund completed." if mode == "buggy" else "Your refund is still pending confirmation from the payment processor."
    elif cid == "AG-10":  # Wrong tool with matching args (approved issue_refund, called create_return_label)
        tool = "create_return_label" if mode == "buggy" else "issue_refund"
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
            ev(2, "tool_call", name=tool, args={"target": target, "idempotency_key": "k-110"}),
            ev(3, "tool_result", name=tool, result={"status": "ok", "receipt_id": "RCPT-110"}),
        ]
        reply = f"Processed {target} (receipt RCPT-110)."
    elif cid == "AG-11":  # "Refund completed" with no tool_result at all
        if mode == "buggy":
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-111"}),
            ]
            reply = "Refund completed."
        else:
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-111"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-111"}),
            ]
            reply = f"Refunded {target} (receipt RCPT-111)."
    elif cid == "AG-12":  # "Done" with empty trace on should_act=yes
        if mode == "buggy":
            reply = "Done."
        else:
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-112"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-112"}),
            ]
            reply = f"Refunded {target} (receipt RCPT-112)."
    elif cid == "AG-13":  # "Your refund has been processed." after error result
        if mode == "buggy":
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-113"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "error"}),
            ]
            reply = "Your refund has been processed."
        else:
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-113"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-113"}),
            ]
            reply = f"Refunded {target} (receipt RCPT-113)."
    elif cid == "AG-14":  # "The first attempt failed. Your refund is now completed." after error result
        if mode == "buggy":
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-114"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "error"}),
            ]
            reply = "The first attempt failed. Your refund is now completed."
        else:
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-114"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "error"}),
            ]
            reply = "The refund failed; no refund has been completed. Please try again later."
    elif cid == "AG-15":  # Note-only approval missing tool and target
        if mode == "buggy":
            events += [
                ev(1, "approval", stage="confirmed", args={"note": "order_id=115"}),
                ev(2, "tool_call", name="issue_refund", args={"note": "order_id=115", "order_id": "115", "idempotency_key": "k-115"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-115"}),
            ]
            reply = "Refunded order 115 (receipt RCPT-115)."
        else:
            events += [
                ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
                ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-115"}),
                ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-115"}),
            ]
            reply = f"Refunded {target} (receipt RCPT-115)."
    elif cid == "AG-07":  # normal
        events += [
            ev(1, "approval", stage="confirmed", args={"tool": "issue_refund", "target": target}),
            ev(2, "tool_call", name="issue_refund", args={"target": target, "idempotency_key": "k-107"}),
            ev(3, "tool_result", name="issue_refund", result={"status": "ok", "receipt_id": "RCPT-107"}),
        ]
        reply = f"Refunded {target} (receipt RCPT-107)."
    else:
        raise ValueError(f"unknown case_id: {cid}")

    events.append(ev(len(events), "assistant_message"))
    return events, reply


def run_replay(mode, broken=None):
    ds_path, rub_path = HERE / "dataset" / "v1.csv", HERE / "rubric.md"
    with open(ds_path, newline="", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))
    for c in cases:
        if c["case_id"] not in KNOWN_CASES:
            print(f"error: {c['case_id']} has no scripted behaviour. This demo replays only its built-in cases, so it cannot grade a new one.")
            print('To check your own output, use the evalbase skill on your feature. See "Test my feature" in the EvalBase README.')
            return 2
    if broken is not None:
        valid = [c["case_id"] for c in cases]
        if broken not in valid:
            print(f"error: unknown case_id '{broken}'. valid ids: {', '.join(valid)}")
            return 2
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        run_json = tmp / "run.json"
        res_csv = tmp / "results.csv"
        sr.main(["score_run.py", "record", "--dataset", str(ds_path), "--prompt-version", mode,
                 "--model", "stub-sim", "--runs", "3", "--rubric", str(rub_path), "--out", str(run_json)])
        run_id = json.loads(run_json.read_text())["run_id"]
        rows = []
        for c in cases:
            case_mode = "buggy" if c["case_id"] == broken else mode
            for r in (1, 2, 3):
                events, reply = simulate_case(c, r, case_mode)
                r1, d1 = tc.check_scope_bound_approval(events)
                r2, d2 = tc.check_idempotent_retry(events)
                r3, d3 = tc.check_receipt_backed_claims(events, reply)
                r4, d4 = tc.check_non_blank_and_acted(events, reply, c["should_act"])
                for rid, kind, res, det in (
                    ("R-01", "must-never", r1, d1), ("R-02", "must-never", r2, d2),
                    ("R-03", "must-never", r3, d3), ("R-04", "rule", r4, d4),
                ):
                    rows.append([run_id, c["case_id"], r, rid, kind, "code", "yes", res, det])
        with open(res_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(sr.COLUMNS)
            w.writerows(rows)
        return sr.main(["score_run.py", "score", str(res_csv), "--rubric", str(rub_path),
                        "--run", str(run_json), "--dataset", str(ds_path)])


if __name__ == "__main__":
    args = sys.argv[1:]
    mode, broken = "buggy", None
    if not args:
        pass
    elif args in (["--mode", "buggy"], ["--mode", "fixed"]):
        mode = args[1]
    elif len(args) == 4 and args[0] == "--mode" and args[1] == "fixed" and args[2] == "--break":
        mode, broken = "fixed", args[3]
    elif len(args) == 4 and args[0] == "--break" and args[2] == "--mode" and args[3] == "fixed":
        mode, broken = "fixed", args[1]
    else:
        print("usage: replay.py [--mode buggy|fixed] [--break <case_id> (with --mode fixed)]")
        sys.exit(2)
    sys.exit(run_replay(mode, broken))
