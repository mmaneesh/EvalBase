---
name: evalbase-rules
description: >-
  EvalBase steps 6 and 7: turn an AI feature's observed failure types into clear pass/fail rules with real
  examples, then pick the cheapest reliable grader for each (a code check first, an AI judge only for meaning), and
  prove every code check. Use when asked to write eval rules, a rubric, assertions, hard gates or an LLM judge
  prompt. To start evals from scratch, use evalbase.
---

# EvalBase: define good and bad, pick graders (steps 6 and 7)

Part of EvalBase. To start from scratch, use `evalbase`, which runs the steps in order.

<!-- BEGIN shared/ground-rules.md (copied by scripts/sync_skills.py; edit the source) -->
## Ground rules (every EvalBase skill)

- **One question at a time.** Each question sets exactly one fact. Recommend a default with a one-line reason. If an
  answer is unclear, read it back and confirm. If a question was skipped, ask it again by name.
- **Read before asking.** Read the project's README, spec or prompt files and `evals/` first. Show what you
  inferred and ask only what is missing.
- **Unknown is not no.** "Don't know" is recorded as unknown, never as no. An unknown is often a finding in itself.
- **Code or no code.** If you can run scripts, run the ones in this skill's `scripts/` folder. If not, ask the
  user to paste outputs and follow the manual path.
- **Numbers come from a script or a count of rows, never from you.** Report only what was printed or counted. Do not
  recompute or round in your head.
- **Ask before anything leaves the machine.** Never send user data to an outside model or service without asking.
- **End every step with 3 lines, nothing more.** Done: what it produced, with any numbers a script printed.
  Open: the one file to read now, and what to look for. Next: the next step and what it needs from you, or the loop
  to take (new failure type, untrusted judge, must-never failure).
- **Files, not chat.** Write everything into `evals/<feature-name>/`. After each step, update the progress table in
  `evals/README.md` and run that step's done check.
<!-- END shared/ground-rules.md -->

## Before you start

Read `evals/README.md`, the feature card, the dataset, `failure-log.csv` and `failure-types.md`.

**Refuse to write rules until error analysis is done:** every example has a note, every failure type has a count
and a decision, and the label owner has agreed the top three. If that is not true, say what is missing and offer
`evalbase-error-analysis`. Rules written before reading real outputs are generic and catch nothing specific. The
only exception is a feature with nothing to run yet: its failure types are marked `hypothesized`, and so are the
rules built from them.

If a rubric already exists, this is an update: add or change rules, never silently loosen one. A changed rule gets
a changelog line with the reason.

## Step 6: Define good and bad

Write `evals/<feature-name>/rubric.md` from `assets/rubric.md`.

1. Take every failure type with decision `eval` or `must-never`, plus every must-never rule in the feature card.
   Start with the agreed top three.
2. For each, write one rule, one question at a time with the owner:
   - **Pass if / fail if**, describing what is observed, not what is felt ("states a number that is not in the
     ticket", not "hallucinates").
   - **One failure per rule.** "Wrong or rude" is two rules.
   - Written so two people would label the same case the same way. Test it: would the owner and a colleague agree
     on the failing example without discussion?
   - **Applies to:** all cases, or which ones (for example only `should_act=yes`).
   - **One passing and one failing example**, both from the dataset by `case_id` (real examples first; if starting synthetic, label them synthetic).
   - **Why it matters**, in one line, from the feature card's risks.
   - **Kind:** `must-never` for anything that is a must-never rule or decision; otherwise `rule`.
   - **Bar:** the lowest pass rate that counts as good enough, written in the rubric's Bar column now, before any
     graded run. Must-never is 100%. Every other rule defaults to 90%; the owner may choose another number, with a
     one-line reason written in the same cell. A rule at 60% must not read as fine, so ask: "what pass rate would
     you accept for this rule?" for each one. Once a run has been recorded, a bar can be raised but never lowered
     without a written reason and a changelog line.
3. Prefer yes/no rules over 1-to-5 scores.
4. Fill the `rules` column of the dataset with the rule ids that apply to each case.
5. Fill the rubric's Coverage table: for retrieval quality, faithfulness, factual accuracy, task execution and
   safety/compliance, name the rule that covers it or write "not relevant: <reason>".

Done when: every top failure type and every must-never rule has a rule with pass and fail wording, two dataset
examples (real when available; marked synthetic if starting synthetic), a reason and a bar, the Coverage table is filled (every row a rule or a reason), the owner has read and
agreed the rubric, and the progress table shows step 6 done.

## Step 7: Pick graders

Fill in the grader for each rule in the same `rubric.md`: the table's Grader, Self-test, Trusted and Can't catch columns, and a
**Grader** line in each rule's section. One file holds what each rule means and how it is graded.

- Write the **Can't catch** cell for every rule (what this grader would miss, in one phrase); if a gap is a must-never risk, add a rule for it.

For each rule pick the cheapest grader that can decide it reliably, and say why in one line:

1. **Code check** when a rule, a pattern or an inspection of state can decide it: format, required fields, a
   forbidden string, what an action changed, which tool was called, a trace order. Patterns:
   `references/code-checks.md`. For agents and conversations, also `references/multi-turn-and-agents.md`.
2. **AI judge** only when deciding needs an understanding of meaning. Each judge costs about 20 or more human
   labels to check in step 8 (at least 5 of them fails), so use one only where a code check cannot decide.
   Write one judge per rule from `assets/judge-prompt.md` into `evals/<feature-name>/judges/<rule>-judge.md`. Method: `references/judges.md`.
   Mark it `not trusted yet`.
3. **Human** for the hardest calls, or when the user has no way to run code or a judge.

Must-never rules get code checks wherever possible: they must fail on a single counterexample. A must-never
rule is never graded by a judge alone: the grader is code or a human, and a judge may only add a second opinion,
recorded as its own `rule`. If the rule needs meaning and no code can decide it, the grader is `human`.

If you can run code, write the code checks from the template in `assets/checks/` into
`evals/<feature-name>/checks/` (or in the project's own test language, writing the same results columns). If the rule
is about what an agent did (tool calls, arguments, approvals), start from `agent_checks_template.py`; otherwise use
`checks_template.py`. Then
**prove every check**: it must pass one known-good output and fail one known-bad output, taken from the rubric's
examples. A check that has never failed is untested. Record the date the self-test passed in the rubric's
Self-test column. With no code, the grader is `human` or `judge`.

With the regulated overlay on, read `references/overlay-regulated.md`: every must-never rule is a hard fail, and
decisions must come with a checkable reason.

Done when: every rule has exactly one grader with a reason, every code check has passed its self-test, every judge
has a prompt file with real examples and is marked `not trusted yet`, and the progress table shows step 7 done.

## Hand-off

If any rule uses an AI judge, continue with `evalbase-judge-check` before trusting its results. Otherwise continue
with `evalbase-run`. If writing rules showed a failure type nobody has counted yet, go back to
`evalbase-error-analysis`.
