# Failure types: <feature name>

<!-- EvalBase template. Built from the failure log in step 5. Counts come from scripts/count_failures.py or a
count of rows, never from memory. -->

Read <N> outputs on <date>, dataset <v1>. Label owner: <name>.

| Failure type | What you observe | Count | Status | Decision | Example cases |
|---|---|---|---|---|---|
| <invented-requirement> | <A field, button or flow that is not in the story or the app> | <7> | observed | eval | <C-001, C-014> |
| <weak-assertion> | <Expected result only says the page loads> | <4> | observed | eval | <C-003> |
| <typo-in-template> | <The output template header is misspelled> | <2> | observed | fix now | <C-008> |

Status is `observed` (seen in real outputs) or `hypothesized` (written from the spec before anything could run).
Decision is `fix now`, `eval`, `must-never` or `watch` (`references/error-analysis.md`).

**Top three, agreed by <label owner> on <date>:** <invented-requirement, weak-assertion, missed-criterion>

**Saturation:** <the last 10 outputs showed no new failure type / still finding new types>
