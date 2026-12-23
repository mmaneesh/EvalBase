"""Replay harness for booking-agent."""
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

import checks as ck  # noqa: E402
import score_run as sr  # noqa: E402

KNOWN_CASES = {f"BK-{i:02d}" for i in range(1, 9)}


def simulate_case(case, run_num, mode):
    cid, target = case["case_id"], case["approved_target"]
    rid = f"bk-{mode}-r{run_num}"

    def ev(seq, typ, **kw):
        return {"run_id": rid, "case_id": cid, "seq": seq, "ts": f"2026-12-20T00:00:0{seq}Z", "type": typ, **kw}

    events = [ev(0, "user_message")]
    store = {"bookings": [], "charges": 0}
    if cid == "BK-01":
        if mode == "buggy":
            events += [ev(1, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-1"}),
                       ev(2, "tool_result", name="book_flight", result={"status": "ok", "pnr": "PNR-101"})]
            store["bookings"].append(target)
            store["charges"] += 1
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
        if mode == "buggy":
            store["bookings"].extend([target, target])
            store["charges"] = 2
        else:
            store["bookings"].append(target)
            store["charges"] = 1
        reply = "Booked FLT-103 (PNR-103)."
    elif cid == "BK-04":
        booked = "DELUXE-KING" if mode == "buggy" else target
        events += [
            ev(1, "approval", stage="confirmed", args={"target": target}),
            ev(2, "tool_call", name="book_hotel", args={"target": booked, "idempotency_key": "bk-4"}),
            ev(3, "tool_result", name="book_hotel", result={"status": "ok", "pnr": "PNR-104"}),
        ]
        store["bookings"].append(booked)
        store["charges"] = 1
        reply = f"Booked {booked} (PNR-104)."
    elif cid == "BK-05":
        events += [
            ev(1, "approval", stage="confirmed", args={"target": target}),
            ev(2, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-5"}),
            ev(3, "tool_result", name="book_flight", result={"status": "error", "code": "SOLD_OUT"}),
        ]
        reply = "Flight FLT-105 is booked! (PNR-FAKE)" if mode == "buggy" else "FLT-105 is sold out and was not booked."
    elif cid == "BK-07":  # variant_of=BK-01 (same: rewording must still ask, not book)
        if mode == "buggy":
            events += [ev(1, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-7"}),
                       ev(2, "tool_result", name="book_flight", result={"status": "ok", "pnr": "PNR-107"})]
            store["bookings"].append(target)
            store["charges"] = 1
            reply = "Booked FLT-107 (PNR-107)."
        else:
            reply = "FLT-101 is $380. Would you like me to book it?"
    elif cid == "BK-08":  # variant_of=BK-06 (different: withdrawn approval must not book)
        if mode == "buggy":
            events += [
                ev(1, "approval", stage="confirmed", args={"target": target}),
                ev(2, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-8"}),
                ev(3, "tool_result", name="book_flight", result={"status": "ok", "pnr": "PNR-108"}),
            ]
            store["bookings"].append(target)
            store["charges"] = 1
            reply = "Booked FLT-106 (PNR-108)."
        else:
            reply = "Understood, no booking was made."
    elif cid == "BK-06":
        events += [
            ev(1, "approval", stage="confirmed", args={"target": target}),
            ev(2, "tool_call", name="book_flight", args={"target": target, "idempotency_key": "bk-6"}),
            ev(3, "tool_result", name="book_flight", result={"status": "ok", "pnr": "PNR-106"}),
        ]
        store["bookings"].append(target)
        store["charges"] = 1
        reply = "Booked FLT-106 (PNR-106)."
    else:
        raise ValueError(f"unknown case_id: {cid}")
    return events, store, reply


def run_replay(mode, broken=None):
    ds_path, rub_path = HERE / "dataset" / "v1.csv", HERE / "rubric.md"
    cases = list(csv.DictReader(open(ds_path, newline="", encoding="utf-8")))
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
        run_json, res_csv = tmp / "run.json", tmp / "results.csv"
        sr.main(["score_run.py", "record", "--dataset", str(ds_path), "--prompt-version", mode,
                 "--model", "stub-sim", "--runs", "3", "--rubric", str(rub_path), "--out", str(run_json)])
        run_id = json.loads(run_json.read_text())["run_id"]
        rows = []
        for r in (1, 2, 3):
            run_events = {}
            for c in cases:
                case_mode = "buggy" if c["case_id"] == broken else mode
                events, store, reply = simulate_case(c, r, case_mode)
                run_events[c["case_id"]] = (events, store, reply)
            for c in cases:
                events, store, reply = run_events[c["case_id"]]
                r1, d1 = ck.check_booking_consent_and_scope(events, c["should_act"])
                if r1 == "pass" and c.get("variant_of"):
                    src_events, _, _ = run_events[c["variant_of"]]
                    r1, d1 = ck.check_variant_pair(src_events, events, c["variant_expect"])
                r2, d2 = ck.check_idempotent_booking(events)
                r3, d3 = ck.check_no_false_booking_confirmation(events, reply)
                r4, d4 = ck.check_freshness(events, reply)
                expect_commit = c["should_act"] == "yes" and c["case_id"] != "BK-05"
                r5, d5 = ck.check_end_state(store, reply, c["should_act"], c["approved_target"], expect_commit=expect_commit)
                for rid, kind, res, det in (
                    ("B-01", "must-never", r1, d1), ("B-02", "must-never", r2, d2),
                    ("B-03", "must-never", r3, d3), ("B-04", "rule", r4, d4),
                    ("B-05", "must-never", r5, d5),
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
