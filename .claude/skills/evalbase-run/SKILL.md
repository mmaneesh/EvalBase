---
name: evalbase-run
description: >-
  EvalBase steps 9 to 11: run an AI feature's evals (3 runs per case by default), write a results report where every claim points to a results row, and save a versioned baseline and regression set. Use when asked to run or rerun evals, report eval results, check for regressions after a prompt, model or data change, or decide if an AI feature is ready. To start evals from scratch, use evalbase.
---

# EvalBase: run, report and save the baseline (steps 9 to 11)

<!-- SKELETON: prerequisites, done checks and hand-offs are in place. Step bodies are filled in week 1. -->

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
- **Files, not chat.** Write everything into `evals/<feature-name>/`. After each step, update the progress table in
  `evals/README.md` and run that step's done check.
<!-- END shared/ground-rules.md -->

## Before you start

Read `evals/README.md` and `evals/<feature-name>/`. If they do not exist, stop and run `evalbase` first.
The grader plan must give every rule a grader, and every code check must have passed its self-test. A rule with no grader is reported under "what was not tested", never as passed.

## Step 9: Run the evals

Run every example 3 times by default (5 with the regulated overlay, `references/overlay-regulated.md`), because AI
answers vary. Record pass/fail per rule per run, plus time taken and token cost where the tool shows them. For
agents, see `references/multi-turn-and-agents.md` and `assets/trace-event.schema.json`; for cost and speed,
`references/cost-and-latency.md`.

Done when: the results file has a row per example, per run, per rule, and the run record names the dataset file's
SHA-256 hash.

## Step 10: Report

Fill the results report from the results file. Method: `references/metrics-and-reporting.md`.

Template: `assets/results-report.md`.
Done when: every claim in the report points to a row in the results file.

## Step 11: Save the baseline and plan the next run

Freeze this dataset as version 1, mark which cases become the regression set, write how to rerun, and suggest when
to come back (after any prompt, model or data change). See `references/ci-and-regression.md`.

Done when: `evals/` holds the versioned dataset, the rerun steps and a dated changelog entry.

## Next time

To rerun after a change, start here. If the run shows a new kind of failure, go back to
`evalbase-error-analysis`.
