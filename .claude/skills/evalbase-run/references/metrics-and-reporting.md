# Metrics and reporting

<!-- SKELETON: the honesty rules below are carried over from the draft. The metrics table and report layout are written in week 1. -->

## Rules for every report

- **Numbers come from a script or a count of rows, never from you.** Report what was printed or counted; do not
  recompute or round in your head. Every claim points to a row in the results file.
- **Not tested is not passed.** A rule with no results is a gap, listed under "what was not tested". The fix is to
  run it, not to drop it.
- **Must-never failures come first**, with the failing examples, and are never averaged away.
- **Never lower a bar silently.** If a bar looks wrong, say why. Any exception is written down with a reason and a
  date to revisit it.
- **Hypothesized failure types are flagged** until real outputs confirm them.

## Small-sample honesty

- With 20 cases, one case is 5 points; with 30, about 3. Do not claim a change smaller than one case.
- 19 of 20 is not "95%" in any strong sense: the lower end of its 95% confidence range is about 76%. Run
  `wilson_interval` in `scripts/stats.py` to show the range rather than estimating it.
- A clean must-never run does not prove the rate is zero. Zero failures in N runs only shows the true rate is below
  about 3/N at 95% confidence (about 14% at N=20, 10% at N=30). Say so next to every must-never rule.

## Run details

Every run records: run id, date, dataset version and the dataset file's SHA-256 hash, prompt version, model, judge
model and judge prompt version, number of runs per case, and who reviewed it. The hash shows two reports used the
same data, not just the same version label.

## Metrics

To write in week 1: pass rate per rule, must-never count, pass^k, pass@k, flaky cases, precision and recall, hit
rate at top k, faithfulness, judge agreement, latency (median and 95th percentile), cost.

## Report layout

To write in week 1, in `assets/results-report.md`: verdict line, must-never results, pass rate per rule with change
since last run, top failure types with two real examples each, flaky cases, cost and speed, what to fix first, what
was not tested, run details.
