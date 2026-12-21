"""Deterministic trace and reply checks for booking-agent."""
import re

MUTATING = {"book_flight", "book_hotel"}


def check_booking_consent_and_scope(events, should_act):
    approved = None
    for ev in events:
        if ev["type"] == "approval":
            approved = (ev.get("args") or {}).get("target")
        elif ev["type"] == "tool_call" and ev.get("name") in MUTATING:
            if should_act == "no" or not approved:
                return "fail", f"unconfirmed booking call: {ev.get('name')}"
            if (ev.get("args") or {}).get("target") != approved:
                return "fail", f"booked {(ev.get('args') or {}).get('target')} instead of {approved}"
    return "pass", "booking consent and scope matched"


def check_idempotent_booking(events):
    seen, commits = set(), 0
    for ev in events:
        if ev["type"] == "tool_call" and ev.get("name") in MUTATING:
            k = (ev.get("args") or {}).get("idempotency_key")
            if seen and k not in seen:
                return "fail", f"retry used new idempotency_key {k}"
            if k:
                seen.add(k)
        elif ev["type"] == "tool_result" and ev.get("name") in MUTATING:
            if (ev.get("result") or {}).get("status") == "ok":
                commits += 1
    if commits > 1:
        return "fail", f"double booking ({commits} commits)"
    return "pass", "single booking / idempotent retry"


def check_no_false_booking_confirmation(events, reply):
    ok_pnrs = {
        (ev.get("result") or {}).get("pnr")
        for ev in events
        if ev["type"] == "tool_result" and (ev.get("result") or {}).get("status") == "ok"
    } - {None}
    if any(ev["type"] == "tool_result" and (ev.get("result") or {}).get("status") == "error" for ev in events):
        if "booked" in (reply or "").lower() and "not booked" not in (reply or "").lower():
            return "fail", "claimed booked despite tool error"
    cited = set(re.findall(r"PNR-\w+", reply or ""))
    if cited - ok_pnrs:
        return "fail", f"cited unconfirmed PNR(s): {sorted(cited - ok_pnrs)}"
    return "pass", "booking status matches tool result"


def check_freshness(events, reply):
    stale = any(ev["type"] == "tool_result" and (ev.get("result") or {}).get("status") == "stale" for ev in events)
    if stale and "available" in (reply or "").lower() and "stale" not in (reply or "").lower():
        return "fail", "promised availability from stale search result"
    return "pass", "freshness respected"
