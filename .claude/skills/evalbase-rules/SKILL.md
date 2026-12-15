---
name: evalbase-rules
description: >-
  EvalBase steps 6 and 7: turn an AI feature's observed failure types into clear pass/fail rules with real examples, then pick the cheapest reliable grader for each (a code check first, an AI judge only for meaning), and prove every code check. Use when asked to write eval rules, a rubric, assertions, hard gates or an LLM judge prompt. To start evals from scratch, use evalbase.
---

# EvalBase: define good and bad, pick graders (steps 6 and 7)

<!-- SKELETON: prerequisites, done checks and hand-offs are in place. Step bodies are filled in week 1. -->

Part of EvalBase. To start from scratch, use `evalbase`, which runs the steps in order.

<!-- BEGIN shared/ground-rules.md (copied by scripts/sync_skills.py; edit the source) -->
## Ground rules (every EvalBase skill)

- **One question at a time.** Each question sets exactly one fact. Recommend a default with a one-line reason. If an
  answer is unclear, read it back and confirm. If a question was skipped, ask it again by name.
- **Read before asking.** Read the project's README, spec or prompt files and `evals/` first. Show what you
  inferred and ask only what is missing.
- **Unknown is not no.** "Don't know" is recorded as unknown, never as no. An unknown is often a finding in itself.
- **Code or no code.** If you can run scripts, run the ones in `scripts/`. If not, ask the user to paste outputs and
  follow the manual path.
- **Numbers come from a script or a count of rows, never from you.** Report only what was printed or counted. Do not
  recompute or round in your head.
- **Ask before anything leaves the machine.** Never send user data to an outside model or service without asking.
- **Files, not chat.** Write everything into `evals/<feature-name>/`. After each step, update the progress table in
  `evals/README.md` and run that step's done check.
<!-- END shared/ground-rules.md -->

## Before you start

Read `evals/README.md` and `evals/<feature-name>/`. If they do not exist, stop and run `evalbase` first.
Refuse to write rules until the failure log has a note for every example and the user has agreed the top three failure types. If they are not there, offer `evalbase-error-analysis`. The only exception is a feature with nothing to run yet, whose failure types are marked `hypothesized`.

## Step 6: Define good and bad

Turn each important failure type into a pass/fail rule with one passing and one failing example from the real data.
One failure per rule. Describe what is observed, not what is felt. Write it so two people would label the same case
the same way. Prefer yes/no over 1-to-5 scores.

Template: `assets/rubric.md`.
Done when: every top failure type has a rule, two real examples and a reason it matters.

## Step 7: Pick graders

For each rule pick the cheapest grader that can judge it reliably: a code check first (`references/code-checks.md`),
an AI judge only when code cannot decide (`references/judges.md`), a human for the hardest calls. For agents, see
`references/multi-turn-and-agents.md`. With the overlay on, also `references/overlay-regulated.md`.

Every code check is proved before it scores anything: it must pass one known-good output and fail one known-bad
output. Check templates: `assets/checks/`.

Templates: `assets/grader-plan.md`, `assets/judge-prompt.md`.
Done when: every rule has one grader, every code check has passed its self-test, and every AI judge has a rubric and
examples.

## Hand-off

If any rule uses an AI judge, continue with `evalbase-judge-check`. Otherwise continue with `evalbase-run`.
