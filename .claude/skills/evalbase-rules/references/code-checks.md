# Code checks

<!-- Carried over from the draft. -->

Pick the cheapest grader that can decide a rule reliably: a code check first, an AI judge only for meaning, and a
human for what neither can settle. Code checks are cheaper, repeatable and have no judge error to measure.

## Code check patterns

| Pattern | Use when | Example |
|---|---|---|
| Format or schema | Output must have a shape | Output parses as JSON and has the required fields |
| Rule or invariant | A rule over output text or data | Summary is at most 60 words; no number appears that is absent from the source |
| Pattern match | Sensitive data must not appear | No string matching an account-number pattern in the output |
| State | The feature changes something | After "cancel the meeting", the calendar has no such event |
| Tool call | The feature calls tools | Right tool chosen; arguments equal the expected values; no more than N calls |
| Trajectory | Multi-step behaviour | A confirmation step happens before any destructive step |
| Retrieval | Lookup results matter | Every cited source id exists in the retrieved set |
| Fixed clock | Behaviour depends on dates | Run with a fixed "now" and assert expired items are never returned |

A check returns pass, fail, or not applicable (the rule does not apply to this example, so no row is written).
One rule per check.

## Prove every check

Before a check scores anything, it must pass one known-good output and fail one known-bad output. A check that has
never failed is untested. If the verdict depends on the example (for example "only when the input mentions an
account"), give the self-test an example too, or the check returns not applicable and never proves itself. Self-test
outputs are not scored; the scored dataset holds only real cases.

## Must-never rules (hard gates)

- Phrase the rule as "X never happens". One counterexample fails the run.
- Never average a must-never rule into a pass rate.
- Check the end state, not just the text: after an action, inspect what actually changed.
- Keep time out of checks: pass a fixed clock or fixed timestamps.
- No network calls and no model calls inside a code check.
- Inputs crafted to provoke the failure go in the dataset as cases the feature is expected to pass. Add every real
  incident to the dataset as a real case.

## Trace checks (rules about what an agent did)

Traces follow `assets/trace-event.schema.json`. Patterns in `scripts/trace_patterns.py` (standard library only, pure functions):

- `no_write_before_approval(events, write_tools, approval_stage=None)` returns the tool calls that wrote before a
  matching approval. `write_tools` are wildcard patterns on the tool name. A blocked (`denied`) call is not a
  violation.
- `called_at_least(events, name_pattern, n)`, for rules like "ran the tests at least N times before claiming done".
- `load_traces(path)` returns `{run_id: [events in seq order]}`.

A case passes when the list of offenders is empty. Make "no write before approval" a must-never rule.

### Prove the trace check

Before any agent exists, hand-write one good trace (approval, then write) and one bad trace (write first), and check
that the rule passes and fails them. Also cover the cases that usually break these checks: an approval for the wrong
stage, a denied write, and a trace with no writes at all.

**Paired-case check (`variant_of` / `variant_expect`):** Compare the variant's decision (called tools, refusal, or
output label) with its source row's decision on the same run. For `variant_expect=same`, both decisions must match;
for `variant_expect=different`, they must differ (for example, source wrote while variant refused).

## When a code check is not enough

If deciding pass or fail needs an understanding of meaning (tone, faithfulness, relevance), do not stretch a regular
expression over it. Use an AI judge with a one-rule prompt (`references/judges.md`) and check it against human labels with `evalbase-judge-check`.

