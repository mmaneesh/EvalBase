"""Pure checks over an agent trace (format: assets/trace-event.schema.json). Standard library only."""
import json
from fnmatch import fnmatchcase
from pathlib import Path


def load_traces(path):
    """JSONL file -> {run_id: [events sorted by seq]}."""
    runs = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            e = json.loads(line)
            runs.setdefault(e["run_id"], []).append(e)
    return {r: sorted(evs, key=lambda e: e["seq"]) for r, evs in runs.items()}


def no_write_before_approval(events, write_tools, approval_stage=None):
    """Return the tool_call events that wrote without an earlier matching approval.

    Denied pairing: the trace hook records a blocked call as a `denied` event INSTEAD of a tool_call, so it never
    shows up here. Adapters that log both a call and a denial are also handled: a tool_call followed by a `denied`
    event with the same name at the next seq was blocked, not executed, and is not a violation.
    """
    approvals = [e["seq"] for e in events
                 if e.get("type") == "approval" and (approval_stage is None or e.get("stage") == approval_stage)]
    denied = {(e.get("name"), e["seq"]) for e in events if e.get("type") == "denied"}
    first_approval = min(approvals, default=None)
    bad = []
    for e in events:
        if e.get("type") != "tool_call" or not any(fnmatchcase(e.get("name", ""), p) for p in write_tools):
            continue
        if (e["name"], e["seq"] + 1) in denied:
            continue
        if first_approval is None or first_approval > e["seq"]:
            bad.append(e)
    return bad


def called_at_least(events, name_pattern, n):
    return sum(1 for e in events if e.get("type") == "tool_call" and fnmatchcase(e.get("name", ""), name_pattern)) >= n
