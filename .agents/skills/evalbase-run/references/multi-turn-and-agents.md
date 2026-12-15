<!-- Generated from shared/multi-turn-and-agents.md by scripts/sync_skills.py. Edit the source, not this copy. -->

# Multi-turn conversations and agents

<!-- SKELETON: the trace sections are carried over from the draft. Multi-turn, outcome and recovery sections are written in week 2. Trace checks themselves are in evalbase-rules. -->

## Agent traces

Use a trace check when the rule is about what the agent did, not what it said: a write before approval, a skipped
step, a call that should never happen. A trace is one JSON event per line with `run_id`, `case_id`, `seq`, `ts` and
`type`, plus `name`, `args`, `result`, `stage` and `actor` where they apply. The format is in
`assets/trace-event.schema.json`.

`approval` and `denied` events must come from code that enforces approvals, never from chat text.

## Replay versus run

- **Replay** checks traces that already exist. Nothing is re-executed, so it is safe and works from day one.
- **Run** executes the agent on dataset cases. An agent that writes to real systems creates real records: run it
  only against a sandbox, or against recorded or faked tool responses. Never run an agent that holds production
  credentials to produce traces.

Traces hold user text and other sensitive data: keep them local, out of version control, and mask them before
sharing.

## Multi-turn conversations

To write in week 2: scripted conversations, simulated users, per-turn and whole-conversation rules.

## Agent outcome, path and recovery

To write in week 2: outcome checks, path checks, recovery from tool errors, partial credit, a clean state per run.
