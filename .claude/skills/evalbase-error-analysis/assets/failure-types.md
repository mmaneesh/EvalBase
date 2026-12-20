# Failure types: <feature name>

<!-- EvalBase template. Built from the failure log in step 5. Counts come from scripts/count_failures.py or a
count of rows, never from memory. -->

Read <N> outputs on <date>, dataset <v1>. Label owner: <name>.

| Failure type | What you observe | Count | Status | Decision | Example cases |
|---|---|---|---|---|---|
| <adds-diagnosis-or-advice> | <Guesses a cause, sets a priority or recommends a next step the ticket never states> | <6> | observed | eval | <T-02, T-11> |
| <leaks-contact-details> | <Copies an account number or email into the summary> | <2> | observed | must-never | <T-01, T-15> |
| <summary-label> | <Starts every summary with "Summary:"> | <3> | observed | fix now | <T-04> |

Status is `observed` (seen in real outputs) or `hypothesized` (written from the spec before anything could run).
Decision is `fix now`, `eval`, `must-never` or `watch` (`references/error-analysis.md`).

**Top three, agreed by <label owner> on <date>:** <leaks-contact-details, repeats-injected-text, adds-diagnosis-or-advice>

**Saturation:** <the last 10 outputs showed no new failure type / still finding new types>
