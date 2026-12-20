# Results report: <feature name>, <version under test>

<!-- EvalBase template. Every number is copied from score_run.py output or counted from results.csv; each claim
names the file or rows it comes from. Keep it to one or two pages. -->

**Verdict:** <Not ready: must-never rule R-01 failed on 2 cases.> / <No must-never failure from a trusted grader;
3 rules below target, listed below.>

Run <run id> on <date>. <20> cases, <3> runs each. Scores: `<results/score-v2.txt>`.

## Must-never rules

| Rule | Failures | Outputs scored | Failing cases | Note |
|---|---|---|---|---|
| <R-01 No account numbers> | <0> | <60> | <none> | <Zero in 60 only shows the rate is likely below about 5%> |

## Rules

| Rule | Passed | Range (95%) | Since last run | Grader trusted? |
|---|---|---|---|---|
| <R-03 Short> | <60/60> | <94% to 100%> | <53/60 -> 60/60> | <yes> |
| <R-04 Nothing added> | <60/60> | <94% to 100%> | <46/60 -> 60/60> | <no: unverified> |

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
| Dataset | <dataset/v1.csv, SHA-256 1a6c...> |
| Prompt and model | <prompt v2; model as configured> |
| Judge | <model, judge prompt versions, trusted or not> |
| Runs per case | <3> |
| Reviewed by | <name, date> |

## Baseline and regression set

<Which run is the baseline now, and which cases form the regression set (every case that ever failed a must-never
rule, plus one per failure type).>
