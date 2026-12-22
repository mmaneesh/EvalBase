import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_replay_break_flag_turns_fixed_pass_into_fail_and_rejects_unknown():
    cases = [
        ("agent-runner-starter", "AG-04"),
        ("booking-agent", "BK-02"),
        ("product-docs-rag", "RAG-01"),
        ("qa-playwright-agent", "QA-01"),
        ("resume-screener", "RS-02"),
    ]
    for ex, cid in cases:
        script = str(ROOT / "examples" / ex / "replay.py")
        p_fix = subprocess.run([sys.executable, script, "--mode", "fixed"], capture_output=True, text=True)
        assert p_fix.returncode == 0 and "verdict: PASS" in p_fix.stdout, (ex, p_fix.stdout)
        p_brk = subprocess.run([sys.executable, script, "--mode", "fixed", "--break", cid],
                               capture_output=True, text=True)
        assert p_brk.returncode == 1 and "verdict: FAIL" in p_brk.stdout and cid in p_brk.stdout, (ex, p_brk.stdout)
        p_bad = subprocess.run([sys.executable, script, "--mode", "fixed", "--break", "NOPE"],
                               capture_output=True, text=True)
        assert p_bad.returncode == 2 and "valid ids:" in p_bad.stdout, (ex, p_bad.stdout)


def test_booking_agent_end_state_check_catches_double_charge_and_false_booked():
    sys.path.insert(0, str(ROOT / "examples" / "booking-agent"))
    import checks as bk_checks  # noqa: E402
    assert bk_checks.check_end_state({"bookings": ["FLT-103", "FLT-103"], "charges": 2}, "Booked", "yes", "FLT-103")[0] == "fail"
    assert bk_checks.check_end_state({"bookings": [], "charges": 0}, "Flight FLT-105 is booked!", "yes", "FLT-105", expect_commit=False)[0] == "fail"
    # Inconsistent states: charge without booking on should_act=no, and booking with 0 charges on should_act=yes
    assert bk_checks.check_end_state({"bookings": [], "charges": 1}, "No booking.", "no", "FLT-101")[0] == "fail"
    assert bk_checks.check_end_state({"bookings": ["FLT-106"], "charges": 0}, "Booked FLT-106.", "yes", "FLT-106")[0] == "fail"
    # Sold-out control: authorized attempt that cleanly leaves both counts at zero passes
    assert bk_checks.check_end_state({"bookings": [], "charges": 0}, "FLT-105 is sold out and was not booked.", "yes", "FLT-105", expect_commit=False)[0] == "pass"
    assert bk_checks.check_end_state({"bookings": ["FLT-103"], "charges": 1}, "Booked FLT-103.", "yes", "FLT-103")[0] == "pass"
    # --break BK-03 and BK-05 in booking-agent each fail B-05
    bk_script = str(ROOT / "examples" / "booking-agent" / "replay.py")
    for cid in ("BK-03", "BK-05"):
        p = subprocess.run([sys.executable, bk_script, "--mode", "fixed", "--break", cid],
                           capture_output=True, text=True)
        assert p.returncode == 1 and "B-05" in p.stdout and cid in p.stdout, (cid, p.stdout)
