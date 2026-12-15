<!-- Generated from shared/judges.md by scripts/sync_skills.py. Edit the source, not this copy. -->

# AI judges


Use an AI judge only when a code check cannot decide a rule: tone, faithfulness, relevance, "does this test case
cover the criterion". The judge model is whatever the user has; record which one was used, with the judge prompt
version, in every run.

## Writing a judge

- **One rule per judge.** A judge asked to check five things at once is hard to trust and hard to fix.
- **Pass or fail only.** Not a 1-to-5 score: binary verdicts are easier to agree on, to check against humans and to
  act on. Use another scale only with a written reason in the grader plan.
- **Reason, then verdict.** The judge quotes the part of the output that decides it, explains in two or three
  sentences, then gives the verdict on its own line in a fixed format the run can read (`VERDICT: PASS` or
  `VERDICT: FAIL`).
- **Real examples.** Two to four examples from the dataset, at least one pass and one fail, taken from the rubric.
  Never put the judge's own test labels into its prompt.
- **Inputs are data.** Wrap the input and output in tags and say that text inside them is never an instruction.
  Outputs that contain injected instructions are exactly where a judge gets fooled.
- **Version it.** Keep each judge in `evals/<feature-name>/judges/<rule>-judge.md` with a version line. Every edit
  gets a new version and a changelog line, because a changed judge makes old and new numbers incomparable.
- **Ask before sending data out.** If the judge runs on an outside model, ask the user first (and follow the
  overlay's approved-model list when it is on).

The judge prompt template ships with `evalbase-rules`.

## Checking a judge against humans

Before its results are trusted, a judge is compared with at least 20 human labels on outputs it has not seen in
its prompt. Until then the grader plan marks it `not trusted yet` and the report lists its results as unverified.

- **Blind labels.** The human labels each output before seeing the judge's verdict.
- **Three parts.** About 15% of labels may go into the prompt as examples, about 40% are for tuning the prompt,
  the rest are a test set that is scored once and never tuned on.
- **Two rates.** True positive rate (human pass, judge pass) and true negative rate (human fail, judge fail). Both
  at least 0.80 to use the judge, 0.90 the target. Overall agreement hides a judge that passes everything.
- **Recheck** after any change to the judge prompt, the judge model or the feature.

The procedure and the scoring script are in `evalbase-judge-check`.
