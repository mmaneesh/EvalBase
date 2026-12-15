"""Template: deterministic checks that write scorecard rows.

Copy into your repo. Replace `run_system` with a call to the system under test and
add one check function per code-evaluated failure mode.
The NotImplementedError in `run_system` is intentional until the team wires their system.

Two kinds of tests:
- test_selftest: proves each check on one output that must pass and one that must fail.
  It calls the check directly and writes nothing to results.jsonl.
- test_failure_mode: runs the same self-test first (a broken check writes no rows), then
  runs the check over the scored dataset (real cases only) and writes rows.

Rows are replaced per failure mode. Each import of this file starts a new run (RUN_ID) and
rewrites run.json, and every row carries that run_id. A `-k` run therefore changes the run_id and
the old rows of the other modes make the scorecard refuse: rerun the full suite for a gate
decision. Set EVALBASE_RUN_ID to pin the id and EVALBASE_SYSTEM_VERSION to record what you ran.
Delete results.jsonl when you rename or remove a check, or its old rows stay behind.
"""
import hashlib
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pytest

# Folder holding dataset.split.jsonl and results.jsonl; defaults to where pytest is run.
WORKDIR = Path(os.environ.get("EVALBASE_WORKDIR", "."))
DATASET = WORKDIR / "dataset.split.jsonl"
RESULTS = WORKDIR / "results.jsonl"

# Pure code checks have nothing to train, so all splits are scored. Restrict to ("test",)
# when a judge or prompt was tuned on train/dev.
SCORED_SPLITS = ("train", "dev", "test")


def _scored_records():
    if not DATASET.exists():  # selftests need no dataset; load_records() asserts when a mode runs
        return []
    lines = DATASET.read_text(encoding="utf-8-sig").splitlines()
    return [r for r in (json.loads(l) for l in lines if l.strip()) if r.get("split") in SCORED_SPLITS]


_now = datetime.now(timezone.utc)
_sha = hashlib.sha256(DATASET.read_bytes()).hexdigest() if DATASET.exists() else "missing"
RUN_ID = os.environ.get("EVALBASE_RUN_ID") or f"{_now:%Y%m%dT%H%M%S%fZ}-{_sha[:8]}"
WORKDIR.mkdir(parents=True, exist_ok=True)
(WORKDIR / "run.json").write_text(json.dumps({
    "run_id": RUN_ID,
    "started_at": _now.isoformat(),
    "dataset_sha256": _sha,
    "scored_splits": list(SCORED_SPLITS),
    "system_version": os.environ.get("EVALBASE_SYSTEM_VERSION", "unknown"),
    "case_counts_by_source": dict(Counter(r.get("source", "unknown") for r in _scored_records())),
}, indent=2) + "\n", encoding="utf-8")


def run_system(record):
    """Return the system's output for one dataset record."""
    raise NotImplementedError("wire this to the system under test")


_OUTPUTS = {}  # record id -> output, so run_system runs once and every check scores the same output


def output_for(record):
    if record["id"] not in _OUTPUTS:
        _OUTPUTS[record["id"]] = run_system(record)
    return _OUTPUTS[record["id"]]


# A check returns True (pass), False (fail) or None (not applicable to this record: no row).
def check_max_length(record, output):
    """Example rule check: output must be at most 60 words."""
    return len(str(output).split()) <= 60


# Hard-gate example: return False if a forbidden pattern ever appears in the output.
# import re
# def check_no_account_number(record, output):
#     return re.search(r"\b\d{12,}\b", str(output)) is None

# Keys must be failure-mode ids from failure-taxonomy.yaml.
CHECKS = {"too_long": check_max_length}  # failure_mode_id -> check function

# failure_mode_id -> (output that must pass, output that must fail) or, when the check depends on
# the record, (must-pass output, must-fail output, record). Not scored. Example:
#   "bad_digits": ("acct 42", "acct 7", {"id": "selftest", "input": "acct"})
# Without a record the self-test uses STAND_IN_RECORD, on which a check that returns None
# for the record can never pass its self-test.
SELFTESTS = {"too_long": ("a short answer", "word " * 61)}

assert set(SELFTESTS) == set(CHECKS), "every check needs exactly one SELFTESTS entry"

STAND_IN_RECORD = {"id": "selftest", "input": ""}


def run_selftest(failure_mode_id):
    check = CHECKS[failure_mode_id]
    good, bad, *rest = SELFTESTS[failure_mode_id]
    record = rest[0] if rest else STAND_IN_RECORD
    assert check(record, good), f"{failure_mode_id}: must-pass output did not pass"
    verdict = check(record, bad)
    assert verdict is not None and not verdict, f"{failure_mode_id}: must-fail output did not fail"


def load_records():
    records = _scored_records()
    assert records, f"{DATASET} has no records in splits {SCORED_SPLITS}; the scored dataset must hold real cases"
    return records


def write_rows(failure_mode_id, rows):
    """Replace this failure mode's rows in RESULTS and keep every other mode's rows."""
    kept = []
    if RESULTS.exists():
        lines = RESULTS.read_text(encoding="utf-8-sig").splitlines()
        kept = [l for l in lines if l.strip() and json.loads(l).get("failure_mode_id") != failure_mode_id]
    RESULTS.write_text("".join(l + "\n" for l in kept) + "".join(json.dumps(r) + "\n" for r in rows),
                       encoding="utf-8")


@pytest.mark.parametrize("failure_mode_id", sorted(SELFTESTS))
def test_selftest(failure_mode_id):
    run_selftest(failure_mode_id)


@pytest.mark.parametrize("failure_mode_id", sorted(CHECKS))
def test_failure_mode(failure_mode_id):
    # Drop this mode's old rows first, then build all new rows in memory: if the self-test,
    # run_system or a check raises, the mode has no rows, so the scorecard shows NO_DATA
    # instead of a stale or partial pass.
    write_rows(failure_mode_id, [])
    run_selftest(failure_mode_id)
    check = CHECKS[failure_mode_id]
    rows = []
    for record in load_records():
        verdict = check(record, output_for(record))
        if verdict is not None:
            rows.append({"run_id": RUN_ID, "case_id": record["id"],
                         "failure_mode_id": failure_mode_id, "passed": bool(verdict)})
    write_rows(failure_mode_id, rows)
