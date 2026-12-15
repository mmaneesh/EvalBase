---
name: evalbase-judge-check
description: >-
  EvalBase step 8: check an AI (LLM) judge against human labels before trusting it. The user labels at least 20 examples, the judge's verdicts are compared, and the true positive and true negative rates are recorded; a judge below the bar is marked not trusted. Use when asked whether an LLM judge can be trusted, to validate or calibrate a judge, or to label examples for one. To start evals from scratch, use evalbase.
---

# EvalBase: check the judges (step 8)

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
The grader plan must list the judge and its prompt file. Method: `references/judges.md`.

## Step 8: Check the judges

The user labels at least 20 examples by hand, without seeing the judge's answers. Compare the judge's verdicts with
those labels.

Template: `assets/judge-labels.csv`.
Done when: each judge's agreement with the human labels is recorded, and any judge below the bar is marked not
trusted yet in the grader plan.

## Hand-off

Continue with `evalbase-run`. A judge marked not trusted can still run, but its results are reported as unverified.
