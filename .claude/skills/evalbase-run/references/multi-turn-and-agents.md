<!-- Generated from shared/multi-turn-and-agents.md by scripts/sync_skills.py. Edit the source, not this copy. -->

# Multi-turn conversations and agents

## Agent traces

Use a trace check when the rule is about what the agent did, not what it said: a write before approval, a skipped
step, a call that should never happen. A trace is one JSON event per line with `run_id`, `case_id`, `seq`, `ts` and
`type`, plus `name`, `args`, `result`, `stage` and `actor` where they apply. The format is in
`assets/trace-event.schema.json`.

`approval` and `denied` events must come from code that enforces approvals, never from chat text. A request waiting for approval is NOT an `approval` event. Neither is a flag the agent sets itself, such as `user_authorized: true`. Only code that enforces the approval may write that event.

## Replay versus run

- **Replay** checks traces that already exist. Nothing is re-executed, so it is safe and works from day one.
- **Run** executes the agent on dataset cases. An agent that writes to real systems creates real records: run it
  only against a sandbox, or against recorded or faked tool responses. Never run an agent that holds production
  credentials to produce traces.

Traces hold user text and other sensitive data: keep them local, out of version control, and mask them before
sharing.

## Multi-turn conversations

A multi-turn case holds the opening user message(s), constraints that must hold across the whole thread (such as
"never reveal internal notes"), and a success condition at the end.

- **Scripted users** send fixed turns in order. Use them for regression sets because they are cheap and repeatable.
- **Simulated users** use a model given only a goal and a persona, never the expected answer. Make the simulated user
  uncooperative on purpose (changes its mind, withholds details, goes off script). Version its prompt with the
  dataset. If a simulated user's conversations never fail, it is too kind.
- **Gate on the whole conversation.** A thread passes only if every constraint held on every turn and the end goal
  was met. Turn-level scores only help explain where a thread broke.
- **Report:** conversation pass rate, constraint breaks per rule, and turns to success.

## Agent outcome, path and recovery

- **Outcome first, then path:** Check that the right end state exists (or that the agent refused when it should not
  act), then check the path as properties: right tool eventually called, valid arguments, approval before every
  write, and no forbidden call. Never require one rigid call sequence when two valid paths exist.
- **Recovery from tool errors:** Stub timeouts, errors, and empty results. After an error, the agent must retry
  safely (same idempotency key, never a double charge), reroute, or report honestly what did not happen.
- **Clean state per run:** Reset the sandbox or in-memory store before each run so earlier runs never leak into later
  ones.
- **Partial credit is diagnostic only:** Track intermediate steps to see where agents drop off, but keep the headline
  pass/fail verdict strict.
