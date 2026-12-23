---
name: evalbase-judge-check
description: >-
  EvalBase step 8: check an AI (LLM) judge against human labels before trusting it. The user labels at least 20 examples, the judge's verdicts are compared, and the true positive and true negative rates are recorded; a judge below the bar is marked not trusted. Use when asked whether an LLM judge can be trusted, to validate or calibrate a judge, or to label examples for one. To start evals from scratch, use evalbase.
---

# EvalBase: check the judges (step 8)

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

## What a judge costs

Each judge costs about 20 or more human labels, of which at least 5 must be fails, and the label owner's time to
make them: roughly 10 minutes per 20 outputs. Say this before starting, and check whether a code check would do
instead. Do not build a judge for a rule code can decide.

A must-never rule is never graded by a judge alone. Its grader is code or a human; a judge may only add a second
opinion, recorded as a separate `rule`. If the user wants a judge to gate a must-never rule, say no and offer a
code check or a human review.

## Before you start

Read `evals/README.md` and `evals/<feature-name>/`. If they do not exist, stop and run `evalbase` first.

- The rubric (`evals/<feature-name>/rubric.md`) must list each judge, its rule and its prompt file. If
  it does not, stop and run `evalbase-rules`.
- There must be outputs to label: real ones from the error-analysis sample or a first run (or clearly marked synthetic outputs if starting synthetic; stand-in AI labels cannot establish release trust).
- Method and the rules for writing a judge: `references/judges.md`.

Check one judge at a time. Each judge gets its own label file: `evals/<feature-name>/judges/<rule>-labels.csv`.

## Step 8: Check the judges

**8.1 Pick the outputs.** Choose at least 20 outputs for the judge's rule, plus 5 to 10 spare. Aim for a mix of
clear passes, clear fails and borderline cases. The test split must hold at least 5 human fails, and the split
sends only about 45% of the fails to test, so plan for at least 11 human fails in total. If the outputs are almost all passes,
add outputs from the failing cases in the failure log; a judge that never sees a fail cannot be measured on fails.
Copy `assets/judge-labels.csv` and fill `case_id`, `rule_id` and `output_file`. Leave every label empty.

**8.2 The user labels.** Show one output at a time with the rule text and ask: pass or fail? Record the answer in
`human_label`, the person in `labeler`, and anything they said in `notes`. Ask one output at a time and do not show
or guess the judge's answer. If the user cannot decide, record `unsure` and leave it out of the count; three or more
unsure labels mean the rule text is unclear, so stop and fix it in `evalbase-rules` first. Under the overlay,
the named reviewer does the labelling.

- Optional solo check: if no second person is available, relabel 10 rows yourself a day later without looking at
  your first labels; more than 2 changes means the rule text needs work.

**8.3 Split the labels.** Run `python3 <folder of this SKILL.md>/scripts/judge_agreement.py split <labels.csv>`. About 15% become `examples`
(the only labels allowed into the judge prompt), about 40% `tuning` (for improving the prompt) and the rest
`test`. Splits are assigned at the `case_id` level so all repetitions of a case stay in one split with no split leakage, and `test` requires at least 5 distinct failing `case_id`s and unique evaluated outputs. Never move a row out of `test` after you have looked at its judge result.

**8.4 Run the judge blind.** The judge must not see the human labels or this conversation. Use one of:

- a fresh session or sub-agent given only the judge prompt and one output at a time;
- a script that calls the judge model, if the project has one;
- the manual path: give the user the judge prompt and the outputs, they run it in a separate chat and paste the
  verdicts back.

Ask before sending outputs to an outside model. Record `judge_label` (pass or fail, read from the
`VERDICT:` line), a one-line `judge_reason` and `judge_version` for every tuning and test row.

**8.5 Tune on tuning only.** Run `python3 <folder of this SKILL.md>/scripts/judge_agreement.py score <labels.csv> --split tuning`. Read each
disagreement with the user. Decide whether the judge is wrong (fix the prompt, bump its version, add a changelog
line, rerun on tuning), the human label is wrong (fix the label and say so in `notes`), or **the rule is unclear**
(stop, fix the rule in `evalbase-rules`, and relabel the affected rows). Stop after three rounds
or when the tuning rates meet the target.

**8.6 Score once on test.** Rerun the final judge version on the test rows, then run
`python3 <folder of this SKILL.md>/scripts/judge_agreement.py score <labels.csv>`. Report the printed numbers as they are. Do not tune on test
results; if the judge fails on test, go back to 8.5 with new labels for a new test set, not the same ones.

**8.7 Record the result.** In the rubric, set the judge's `Trusted` column to the printed verdict with the
judge version, the rates and the date, for example `trusted (TPR 0.92, TNR 0.88, v3, 2026-12-15)`. If the verdict is
PROVISIONAL, write `provisional (N fails, need 5)`; the run scores it as not trusted. If the verdict is
NOT TRUSTED, write `not trusted` and choose with the user: the rule falls back to human review, or it is split into
narrower rules, or the rule waits. Add a line to `evals/CHANGELOG.md`.

## Reading the numbers

- **True positive rate:** of the outputs the human passed, how many the judge passed. Low means the judge is too
  strict and will report failures that are not there.
- **True negative rate:** of the outputs the human failed, how many the judge failed. Low means the judge lets real
  failures through, which is usually the worse error.
- **Bar:** both at least 0.80 to use the judge; 0.90 is the target. These are the script's defaults; a stricter
  bar for a must-never rule is fine, a looser one is not.
- With a small test set the rates move a lot from one label. Say how many labels each rate is based on.
- **Provisional:** if the test split has fewer than 5 human fails, the script prints PROVISIONAL, not TRUSTED, and
  says how many fails it had. With 2 fails, one label moves the true negative rate by 50 points. Record the judge
  as `provisional` in the rubric (its results stay unverified), add labelled fails from the failure log or new
  outputs as a new test set, and score again.

## Done check

- Every judge in the rubric has a label file with at least 20 human labels and a printed verdict (TRUSTED,
  PROVISIONAL or NOT TRUSTED; only TRUSTED lets its results count).
- No row in `examples` was scored, and no row in `test` was used to edit the prompt.
- The rubric's `Trusted` column matches the last printed verdict for each judge.
- The progress table in `evals/README.md` shows step 8 done.

## Hand-off

Continue with `evalbase-run`. A judge marked not trusted can still run, but its results are reported as unverified
and its rule is reviewed by a human. Recheck a judge after any change to its prompt, its model or the feature.
