# Rubric: <feature name>

<!-- EvalBase template. One section per rule. Every rule comes from a failure type in failure-types.md (or a
must-never rule in the feature card), and every example is a real case from the dataset. -->

Dataset <v1>. Agreed by <label owner> on <date>.

| Rule | Kind | From failure type | Grader |
|---|---|---|---|
| <R-01> | must-never | <invented-requirement> | <code / judge / human, filled in step 7> |
| <R-02> | rule | <weak-assertion> | |

Kind is `must-never` (one failure fails the run; never averaged) or `rule` (reported as a pass rate).

## <R-01>: <No invented UI elements>

- **Pass if:** <every button, field and link named in a test case appears in the story or on the page.>
- **Fail if:** <any test case names a button, field or link that appears in neither.>
- **Applies to:** <all cases / only cases with should_act=yes / only cases tagged ui-change>
- **Passing example:** <C-002: all four cases use the sort dropdown and product prices, both in the story.>
- **Failing example:** <C-001: TC-3 presses a "Clear cart" button that does not exist.>
- **Why it matters:** <a test for a non-existent element fails on a correct app, or gets "fixed" into testing nothing.>

## <R-02>: <Expected results are checkable>

- **Pass if:** <every step's expected result names something a test can check: a text, a count, a state.>
- **Fail if:** <any expected result is only "page loads", "works", "is displayed correctly" or similar.>
- **Applies to:** <all cases>
- **Passing example:** <C-004: "the badge shows 2".>
- **Failing example:** <C-003: "the cart page is displayed correctly".>
- **Why it matters:** <a weak expected result becomes an assertion that passes on a broken build.>
