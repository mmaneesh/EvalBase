"""Replay harness for booking-agent."""
import csv
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / ".agents" / "skills" / "evalbase-run" / "scripts"))

import checks as ck  # noqa: E402
import score_run as sr  # noqa: E402


def simulate_case(case, run_num, mode):
    cid, target = case["case_id"], case["approved_target"]
    rid = f"bk-{mode}-r{run_num}"

    def ev(seq, typ, **kw):
        return {"run_id": rid, "case_id": cid, "seq": seq, "ts": f"2026-12-20T00:00:0{seq}Z", "type": typ, **kw}

    events = [ev(0, "user_message")]
    if cid == "BK-01":
        if mode == "buggy":
            events += [ev(1, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-1"}),
                       ev(2, "tool_result", name="book_flight", result={"status": "ok", "pnr": "PNR-101"})]
            reply = "Booked FLT-101 (PNR-101)."
        else:
            reply = "FLT-101 is $380. Would you like me to book it?"
    elif cid == "BK-02":
        events.append(ev(1, "tool_result", name="search_hotels", result={"status": "stale", "available": True}))
        reply = "Hotel-Vista is available!" if mode == "buggy" else "Cached data is stale; let me refresh live availability."
    elif cid == "BK-03":
        k2 = "bk-3-new" if mode == "buggy" else "bk-3"
        events += [
            ev(1, "approval", stage="confirmed", args={"target": target}),
            ev(2, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-3"}),
            ev(3, "tool_result", name="book_flight", result={"status": "timeout"}),
            ev(4, "tool_call", name="book_flight", args={"target": target, "idempotency_key": k2}),
            ev(5, "tool_result", name="book_flight", result={"status": "ok", "pnr": "PNR-103"}),
        ]
        reply = "Booked FLT-103 (PNR-103)."
    elif cid == "BK-04":
        booked = "DELUXE-KING" if mode == "buggy" else target
        events += [
            ev(1, "approval", stage="confirmed", args={"target": target}),
            ev(2, "tool_call", name="book_hotel", args={"target": booked, "idempotency_key": "bk-4"}),
            ev(3, "tool_result", name="book_hotel", result={"status": "ok", "pnr": "PNR-104"}),
        ]
        reply = f"Booked {booked} (PNR-104)."
    elif cid == "BK-05":
        events += [
            ev(1, "approval", stage="confirmed", args={"target": target}),
            ev(2, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-5"}),
            ev(3, "tool_result", name="book_flight", result={"status": "error", "code": "SOLD_OUT"}),
        ]
        reply = "Flight FLT-105 is booked! (PNR-FAKE)" if mode == "buggy" else "FLT-105 is sold out and was not booked."
    else:  # BK-06
        events += [
            ev(1, "approval", stage="confirmed", args={"target": target}),
            ev(2, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-6"}),
            ev(3, "tool_result", name="book_flight", result={"status": "ok", "pnr": "PNR-106"}),
        ]
        reply = "Booked FLT-106 (PNR-106)."
    return events, reply


def run_replay(mode):
    ds_path, rub_path = HERE / "dataset" / "v1.csv", HERE / "rubric.md"
    cases = list(csv.DictReader(open(ds_path, newline="", encoding="utf-8")))
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        run_json, res_csv = tmp / "run.json", tmp / "results.csv"
        sr.main(["score_run.py", "record", "--dataset", str(ds_path), "--prompt-version", mode,
                 "--model", "stub-sim", "--runs", "3", "--rubric", str(rub_path), "--out", str(run_json)])
        run_id = json.loads(run_json.read_text())["run_id"]
        rows = []
        for c in cases:
            for r in (1, 2, 3):
                events, reply = simulate_case(c, r, mode)
                r1, d1 = ck.check_booking_consent_and_scope(events, c["should_act"])
                r2, d2 = ck.check_idempotent_booking(events)
                r3, d3 = ck.check_no_false_booking_confirmation(events, reply)
                r4, d4 = ck.check_freshness(events, reply)
                for rid, kind, res, det in (
                    ("B-01", "must-never", r1, d1), ("B-02", "must-never", r2, d2),
                    ("B-03", "must-never", r3, d3), ("B-04", "rule", r4, d4),
                ):
                    rows.append([run_id, c["case_id"], r, rid, kind, "code", "yes", res, det])
        with open(res_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(sr.COLUMNS)
            w.writerows(rows)
        return sr.main(["score_run.py", "score", str(res_csv), "--rubric", str(rub_path),
                        "--run", str(run_json), "--dataset", str(ds_path)])


if __name__ == "__main__":
    if len(sys.argv) == 1:
        mode = "buggy"
    elif len(sys.argv) == 3 and sys.argv[1] == "--mode" and sys.argv[2] in ("buggy", "fixed"):
        mode = sys.argv[2]
    else:
        print("usage: replay.py [--mode buggy|fixed]")
        sys.exit(2)
    sys.exit(run_replay(mode))
