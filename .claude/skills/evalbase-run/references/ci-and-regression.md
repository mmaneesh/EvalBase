# CI and regression

## The regression set

After the first report, mark the cases that must keep passing: every case that ever failed a must-never rule, and
at least one case per failure type. Write the list in the report and keep those cases in every dataset version.

## Rerun steps

Write in `evals/README.md` the exact commands (or manual steps) to collect new outputs, run the checks and score.
Rerun after any change to the prompt, the model, the retrieval index or the input format. Score with
`--baseline` pointing at the last accepted results file, and treat any must-never failure as a stop.

## Versioning

- The dataset is frozen per version (`dataset/v1.csv`, `dataset/v2.csv`). Never edit a version that has results;
  copy it to the next version and add a line to `evals/CHANGELOG.md` saying what changed and why.
- Every run record carries the dataset file's SHA-256, so two results can be compared only if the hash matches.
- Judge prompts are versioned the same way; a new judge version needs a new judge check.

## Running on every change (later)

Once the reruns are routine, call the same commands from CI on pull requests that touch the prompt or model
settings. Code checks are cheap and can run every time. Model calls cost money: run the full set nightly or on
demand, and the regression set on every change. Fail the build only on must-never failures from trusted graders.
