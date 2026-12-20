# Metrics and reporting

## Rules for every report

- **Numbers come from a script or a count of rows, never from you.** Report what was printed or counted; do not
  recompute or round in your head. Every claim points to a row in the results file.
- **Not tested is not passed.** A rule with no results is a gap, listed under "what was not tested". The fix is to
  run it, not to drop it.
- **Must-never failures come first**, with the failing examples, and are never averaged away.
- **Bars are set before the run and never lowered silently.** Every rule has a pass bar in the rubric (must-never
  100%, others 90% unless the owner chose otherwise with a reason). The verdict is FAIL if any trusted rule is below
  its bar. Lowering a bar after a run is allowed only with a reason and a date to revisit it, written in the
  rubric; the scorer refuses a lowered bar with no reason and says when a bar differs from the one recorded.
- **A net zero can hide a regression.** With a baseline, list the cases fixed, newly broken and still failing, per
  rule, not just the totals.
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

Start with the first four. Add others only when a rule needs them.

| Metric | What it says | Where it comes from |
|---|---|---|
| Must-never failures | How many outputs broke a must-never rule, and which cases | `score_run.py score` |
| Pass rate per rule, with range | Passed outputs over scored outputs, with the 95% range | `score_run.py score` |
| Flaky cases | Cases that passed on one run and failed on another | `score_run.py score` |
| Cases passing everything | Cases that passed every trusted rule on every run (pass^k: the share you can rely on every time) | `score_run.py score` |
| Change since baseline | Passes per rule then and now, and the cases fixed, newly broken and still failing | `score_run.py score --baseline` |
| Judge agreement | True positive and true negative rates against human labels | `evalbase-judge-check` |
| Retrieval hit rate at k | For RAG: share of cases whose answer passage is in the top k | a retrieval check writing rows like any other |
| Time and cost | Median and slowest time per case, tokens or money per run | the tool's logs; `references/cost-and-latency.md` |

pass@k (at least one of k runs passed) flatters a feature people use once per request; report it only with a
reason.

## Report layout

Use `assets/results-report.md`: verdict line, must-never results, pass rate per rule against its bar, the cases
fixed and newly broken since the baseline, top failure types with two real examples each, flaky cases, cost and speed, what to fix first, what was not
tested, run details, baseline and regression set.
