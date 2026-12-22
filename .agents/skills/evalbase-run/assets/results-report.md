# Results report: <feature name>, <version under test>

<!-- EvalBase template. Every number is copied from score_run.py output or counted from results.csv; each claim
names the file or rows it comes from. Keep it to one or two pages. -->

**Verdict:** <As printed by score_run.py: FAIL (R-01 must-never, 4/60, bar 100%; R-03 53/60, bar 90%).> / <REGRESSED: R-03 is above its bar, but T-09 newly broke.>
/ <INCOMPLETE: every trusted rule met its bar; R-04 and R-05 are unverified.> / <PASS: every rule met its bar.>
Bars were set on <date>, before the first run, in `rubric.md`. <Any lowered bar, with its reason.>

Run <run id> on <date>. <20> cases, <3> runs each. Scores: `<runs/v2/score.txt>`.

## Must-never rules

| Rule | Bar | Failures | Outputs scored | Failing cases | Note |
|---|---|---|---|---|---|
| <R-01 No account numbers> | <100%> | <0> | <60> | <none> | <Zero in 60 only shows the rate is likely below about 5%> |

## Rules

| Rule | Bar | Passed | Met bar? | Range (95%) | Grader trusted? |
|---|---|---|---|---|---|
| <R-03 Short> | <90%> | <60/60> | <yes> | <94% to 100%> | <yes> |
| <R-04 Nothing added> | <90%> | <60/60> | <unverified> | <94% to 100%> | <no: unverified> |

## Since the baseline

<Copy from the score output, per rule: cases fixed, newly broken, still failing. Say "newly broken: none" when none.
A net change of zero is not "no change" if cases moved both ways.>

## Top failure types

<From the failure log, with two real examples each. Or: none seen in this run; what to watch.>

## Flaky cases

<Cases that passed on one run and failed on another, per rule. "None" is a result too.>

## Cost and speed

<Median and slowest time per case, cost per run, if the tool shows them. Otherwise: not measured, and why.>

## What to fix first

1. <The must-never failure, with the case.>
2. <The rule with the most failing cases.>

## What was not tested

- <Rules whose grader is not trusted: their numbers are unverified.>
- <Kinds of input missing from the dataset.>
- <Anything else the reader might assume was covered.>

## Run details

| Item | Value |
|---|---|
| Run id | <...> |
| Dataset | <dataset/v1.csv, SHA-256 1a6c..., real vs synthetic counts> |
| Prompt and model | <prompt v2; model as configured> |
| Judge | <model, judge prompt versions, trusted or not> |
| Runs per case | <3; must-never cases at least 3; cost confirmed by the user: 60 feature calls plus 120 judge calls> |
| Reviewed by | <name, date> |

## Baseline and regression set

<Which run is the baseline now, and which cases form the regression set (every case that ever failed a must-never
rule, plus one per failure type). For adding production misses to `v2` and rerun triggers, see `references/ci-and-regression.md` ("After the baseline").>
