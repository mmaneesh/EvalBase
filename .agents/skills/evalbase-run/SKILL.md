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
- **End every step with 3 lines, nothing more.** Done: what it produced, with any numbers a script printed.
  Open: the one file to read now, and what to look for. Next: the next step and what it needs from you, or the loop
  to take (new failure type, untrusted judge, must-never failure).
- **Files, not chat.** Write everything into `evals/<feature-name>/`. After each step, update the progress table in
  `evals/README.md` and run that step's done check.
<!-- END shared/ground-rules.md -->

## Before you start

Read `evals/README.md` and `evals/<feature-name>/`. If they do not exist, stop and run `evalbase` first.

- The rubric must give every rule a grader and a pass bar, and every code check must have passed its self-test. A
  rule with no grader is reported under "what was not tested", never as passed. Bars are set in step 6, before any
  graded run; if one is missing, ask the owner for it now, before seeing any result, and write it in the rubric.
- A must-never rule must have a code or human grader. A judge alone never grades one.
- A judge marked not trusted can run, but its rows carry `trusted=no` and its results are reported as unverified.
- Method and honesty rules: `references/metrics-and-reporting.md`.

## Step 9: Run the evals

**9.0 Show the cost, then ask.** Before any call, count and show the user the math, from the dataset's rows:

```
runs per case: 3 (default; 5 with the regulated overlay)
must-never cases: 8, at least 3 runs each          8 x 3 = 24 calls
other cases:     12, at the chosen runs each       12 x 3 = 36 calls
feature calls: 60
judge calls:   one per judged rule per output = 2 rules x 60 = 120
```

A must-never case is a row that can break a must-never rule (the `rules` column from step 6). Then ask one
question: "This is 60 feature calls plus 120 judge calls. Run it like this, or use fewer runs for the other cases?"
Default 3 runs per case (5 with the overlay). The user may lower non-must-never cases to 1 or 2 to save cost;
must-never cases always get at least 3, whatever the user says: if they refuse, say the result will be reported as
incomplete. Do not start until the user
confirms. Record the confirmed numbers in the report's run details.

**9.1 Record the run.** Run `python3 <folder of this SKILL.md>/scripts/score_run.py record --dataset <dataset.csv> --prompt-version <v>
--model "<model>" --runs <3|5> [--other-runs <1|2>] --rubric evals/<feature-name>/rubric.md [--judge "<judge and version>"]
--out evals/<feature-name>/runs/<v>/run.json` (pass `--runs 5` with the regulated overlay; pass `--other-runs` if you lowered non-must-never cases to 1 or 2). It prints the run id, stores the dataset file's SHA-256 hash and
stores each rule's pass bar as it stood before the run.

**9.2 Collect outputs.** Run the feature on every case for the confirmed number of runs (3 by default, 5 with the
regulated overlay, `references/overlay-regulated.md`), because AI answers vary. Each run is a fresh request with nothing from the
other cases. Save them to `evals/<feature-name>/runs/<v>/outputs.csv` with columns `case_id,run,output`. Without code,
the user runs the feature and pastes outputs; you write the file. For agents, also save each trace
(`references/multi-turn-and-agents.md`, `assets/trace-event.schema.json`). Run `pii_scan.py` on `runs/<v>/` before
sharing or pasting outputs/traces. Record time and cost where the tool shows
them (`references/cost-and-latency.md`).

**9.3 Grade.** Run the code checks; each writes one row per case, per run, per rule to
`evals/<feature-name>/runs/<v>/results.csv`:

```
run_id,case_id,run,rule_id,kind,grader,trusted,result,detail
```

`kind` is `must-never` or `rule`; `result` is `pass`, `fail` or `na` (the rule does not apply to this case). Run
each judge blind, as in `evalbase-judge-check`, and add its verdicts as rows with `grader=judge` and the trusted
flag from the rubric. Human-graded rules get rows from the label owner.

Done when: the results file has a row per case, per run, per rule (or `na`), and the run record holds the dataset
hash.

## Step 10: Report

Run `python3 <folder of this SKILL.md>/scripts/score_run.py score <results.csv> --rubric evals/<feature-name>/rubric.md --run
evals/<feature-name>/runs/<v>/run.json [--dataset <dataset.csv>] [--baseline <last accepted results.csv>] [--strict]` and save what it prints as
`runs/<v>/score.txt` (pass `--dataset` to split `real` vs `synthetic` pass rates; pass `--strict` in CI so `INCOMPLETE` also exits non-zero). Fill `assets/results-report.md` as `evals/<feature-name>/report.md` from that output and
the failure log. Copy numbers; do not recompute them. Lead with the verdict and the must-never results.

The verdict is **FAIL** if any trusted rule is below its bar (exit 1), **REGRESSED** if no rule is below its bar but
a case newly broke since the baseline (exit 2; "REGRESSED (unverified)" if only an untrusted judge's rule broke), **INCOMPLETE** if every trusted rule met its bar but a grader is
unverified, a must-never case had fewer than 3 runs or a rule has no results, and **PASS** only when none of that is
true. Write the verdict as printed. Do not call a feature ready on anything but PASS. With
`--baseline`, copy the lists of cases fixed, newly broken and still failing for each rule: a net change of zero can
hide a regression, and a newly broken case is the first thing to read. If the script says a bar was lowered, put the
reason in the report.
Put every untrusted judge, every missing kind of input and every unmeasured thing under "what was not tested".

Read a sample of the new outputs yourself (10 is enough) before writing "what to fix first". If they show a
failure the checks missed, say so and go back to `evalbase-error-analysis`.

Done when: every claim in the report points to a results file, a score file or a failure log row, the verdict is the
one the script printed, every rule shows its bar, and the report lists what was not tested.

## Step 11: Save the baseline and plan the next run

- Mark this run as the baseline in `evals/README.md` and the report.
- List the regression set: every case that ever failed a must-never rule, plus one per failure type
  (`references/ci-and-regression.md`).
- Freeze the dataset version; later changes go into a new version file.
- Write the rerun commands in `evals/README.md` and a dated line in `evals/CHANGELOG.md`.

Done when: `evals/` holds the frozen dataset, the baseline results, the regression set, the rerun steps and a
dated changelog entry, and the progress table shows steps 9 to 11 done.

## Next time

To rerun after a change, start here with step 9 and score with `--baseline`. See `references/ci-and-regression.md`
("After the baseline") for adding production misses to `v2`, tracking latency and cost, and when to recheck judges.
