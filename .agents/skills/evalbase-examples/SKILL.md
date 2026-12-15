---
name: evalbase-examples
description: >-
  EvalBase step 4: gather 20 to 30 real examples for an AI feature's eval dataset, fill gaps with labelled synthetic cases, add should-not and attack cases (including prompt injection), and mask personal data. Use when asked to build, grow or balance an eval dataset or add edge or attack cases. To start evals from scratch, use evalbase.
---

# EvalBase: gather real examples (step 4)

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
The feature card must name the patterns. Read the matching playbooks in `references/` and, if the overlay is on, `references/overlay-regulated.md`.

## Step 4: Gather real examples

Collect 20 to 30 real inputs: production logs, support tickets, bug reports, manual tries. Use synthetic examples
only to fill named gaps, and label them synthetic. Include cases where the feature should act and cases where it
should not. See `references/datasets-and-privacy.md` and `references/adversarial-cases.md`.

Templates: `assets/dataset.csv` (single-turn), `assets/dataset.jsonl` (multi-turn and agents),
`assets/synthetic-plan.md`.
Done when: the dataset has at least 20 rows, each tagged with source (real or synthetic) and the playbook's
dimensions, and no personal data is left unmasked.

## Hand-off

Next is error analysis: continue with `evalbase-error-analysis`.
