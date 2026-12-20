---
name: evalbase-run
description: >-
  EvalBase steps 9 to 11: run an AI feature's evals (3 runs per case by default), write a results report where every claim points to a results row, and save a versioned baseline and regression set. Use when asked to run or rerun evals, report eval results, check for regressions after a prompt, model or data change, or decide if an AI feature is ready. To start evals from scratch, use evalbase.
---

# EvalBase: run, report and save the baseline (steps 9 to 11)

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

- The rubric must give every rule a grader, and every code check must have passed its self-test. A rule with
  no grader is reported under "what was not tested", never as passed.
- A judge marked not trusted can run, but its rows carry `trusted=no` and its results are reported as unverified.
- Method and honesty rules: `references/metrics-and-reporting.md`.

## Step 9: Run the evals

**9.1 Record the run.** Run `python scripts/score_run.py record --dataset <dataset.csv> --prompt-version <v>
--model "<model>" [--judge "<judge and version>"] --out evals/<feature-name>/results/run-<v>.json`. It prints the
run id and stores the dataset file's SHA-256 hash.

**9.2 Collect outputs.** Run the feature on every case, 3 times by default (5 with the regulated overlay,
`references/overlay-regulated.md`), because AI answers vary. Each run is a fresh request with nothing from the
other cases. Save them to `evals/<feature-name>/outputs/<v>.csv` with columns `case_id,run,output`. Without code,
the user runs the feature and pastes outputs; you write the file. For agents, also save each trace
(`references/multi-turn-and-agents.md`, `assets/trace-event.schema.json`). Record time and cost where the tool shows
them (`references/cost-and-latency.md`).

**9.3 Grade.** Run the code checks; each writes one row per case, per run, per rule to
`evals/<feature-name>/results/results-<v>.csv`:

```
run_id,case_id,run,rule_id,kind,grader,trusted,result,detail
```

`kind` is `must-never` or `rule`; `result` is `pass`, `fail` or `na` (the rule does not apply to this case). Run
each judge blind, as in `evalbase-judge-check`, and add its verdicts as rows with `grader=judge` and the trusted
flag from the rubric. Human-graded rules get rows from the label owner.

Done when: the results file has a row per case, per run, per rule (or `na`), and the run record holds the dataset
hash.

## Step 10: Report

Run `python scripts/score_run.py score <results.csv> [--baseline <last accepted results.csv>]` and save what it
prints as `results/score-<v>.txt`. Fill `assets/results-report.md` as `evals/<feature-name>/report.md` from that
output and the failure log. Copy numbers; do not recompute them. Lead with the verdict and the must-never results.
Put every untrusted judge, every missing kind of input and every unmeasured thing under "what was not tested".

Read a sample of the new outputs yourself (10 is enough) before writing "what to fix first". If they show a
failure the checks missed, say so and go back to `evalbase-error-analysis`.

Done when: every claim in the report points to a results file, a score file or a failure log row, and the report
lists what was not tested.

## Step 11: Save the baseline and plan the next run

- Mark this run as the baseline in `evals/README.md` and the report.
- List the regression set: every case that ever failed a must-never rule, plus one per failure type
  (`references/ci-and-regression.md`).
- Freeze the dataset version; later changes go into a new version file.
- Write the rerun commands in `evals/README.md` and a dated line in `evals/CHANGELOG.md`.

Done when: `evals/` holds the frozen dataset, the baseline results, the regression set, the rerun steps and a
dated changelog entry, and the progress table shows steps 9 to 11 done.

## Next time

To rerun after a change, start here with step 9 and score with `--baseline`. If the run shows a new kind of
failure, go back to `evalbase-error-analysis`. If a judge prompt or model changed, recheck it with
`evalbase-judge-check` first.
