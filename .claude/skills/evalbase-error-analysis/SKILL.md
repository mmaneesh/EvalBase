---
name: evalbase-error-analysis
description: >-
  EvalBase step 5: error analysis. Run an AI feature on its eval examples, read every output, write a note per example, group the notes into failure types and count them, before any rules or checks are written. Use when asked to find what is going wrong with an AI feature, review its outputs or traces, or after a model, prompt or data change. To start evals from scratch, use evalbase.
---

# EvalBase: run and read (step 5)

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
The dataset must have at least 20 rows. If the feature has nothing to run yet, follow the "Nothing to run yet" path in `references/error-analysis.md`. Read the matching playbooks in `references/`.

## Step 5: Run and read

Run the feature on every example, save the full output (every step, for agents; see
`references/multi-turn-and-agents.md` and `assets/trace-event.schema.json`), and read them. Write a free note per
example, note the first failure, group the notes into failure types and count them. Method:
`references/error-analysis.md`.

Template: `assets/failure-log.csv`.
Done when: the failure log has a note for every example and a count per failure type, and the user agrees with the
top three types.

## Hand-off

Next is turning failure types into rules: continue with `evalbase-rules`.
