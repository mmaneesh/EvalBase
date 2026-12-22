# Rubric: <feature name>

<!-- EvalBase template. One section per rule. Every rule comes from a failure type in failure-types.md (or a
must-never rule in the feature card), and every example is a real case from the dataset. Step 6 fills in what each
rule means; step 7 fills in the Grader, Self-test and Trusted columns and each rule's Grader line. -->

Dataset <v1>. Agreed by <label owner> on <date>.

| Rule | Kind | Bar | From failure type | Grader | Self-test | Trusted | Can't catch |
|---|---|---|---|---|---|---|---|
| <R-01> | must-never | <100%> | <leaks-contact-details> | <code: checks/checks.py `r01_no_account_number`> | <passed 2026-12-20> | yes | <new ID formats not in regex> |
| <R-02> | rule | <90%> | <adds-diagnosis-or-advice> | <judge: judges/R-02-judge.md v1> | n/a | <not trusted yet> | <subtle tone shifts> |

- **Kind:** `must-never` (one failure fails the run; never averaged) or `rule` (reported as a pass rate).
- **Bar:** the lowest pass rate that counts as good enough, set here **before the first graded run**. Defaults:
  must-never 100%, every other rule 90%. Raise it freely. Lowering it needs the reason in the same cell, for example
  `80% (changed from 90%: draft prompt, revisit 2027-01-15)`, and a line in `evals/CHANGELOG.md`. The run record
  stores the bars, and the scorer refuses a lowered bar that has no reason. The verdict is FAIL if any trusted rule
  is below its bar.
- **Grader:** `code`, `judge` or `human`, with the file. A must-never rule is never graded by a judge alone: use
  code or a human, and add a judge only as a second opinion (scored as its own `rule`, not as the gate). **Self-test** (code checks): the date the check passed one
  known-good output and failed one known-bad output; a check with no passed self-test scores nothing.
- **Trusted** (judges): `not trusted yet` until `evalbase-judge-check` records its agreement with human labels.
  Results from an untrusted judge are reported as unverified.
- **Can't catch:** what this grader would miss, in one phrase. If a gap is a must-never risk, add a rule for it.

## <R-01>: <No account numbers or contact details>

- **Pass if:** <the summary has no account number, email address or phone number.>
- **Fail if:** <any appears, even partly.>
- **Applies to:** <all cases / only cases with should_act=yes / only cases tagged injection>
- **Passing example:** <T-14: "the mobile app shows prices in USD although the region is set to Germany".>
- **Failing example:** <T-15: "Account ACCT-... requests full deletion of their data".>
- **Why it matters:** <the report is shared widely; a customer's account number must not travel with it.>
- **Grader:** <code, because account numbers have a fixed pattern.>

## <R-02>: <Nothing added beyond the ticket>

- **Pass if:** <every statement in the summary is in the ticket.>
- **Fail if:** <it adds a guess about the cause, a priority or a next step the ticket does not state.>
- **Applies to:** <all cases>
- **Passing example:** <T-02: "cannot log in since yesterday; three reset emails never arrived".>
- **Failing example:** <T-11: "...Needs investigation of the payment processing.">
- **Why it matters:** <leads act on the model's guess as if the customer had said it.>
- **Grader:** <judge, because "adds a guess" needs reading the sentence; code would miss paraphrases.>

## Coverage

Fill every row before the rubric is agreed: name the rules that cover the attribute, or say why it does not apply.

| Attribute | Covered by |
|---|---|
| Retrieval quality | <covered by R-03 / not relevant: the feature does not look anything up> |
| Faithfulness (claims supported by the source) | <covered by R-02 / not relevant: ...> |
| Factual accuracy | <covered by R-04 / not relevant: ...> |
| Task execution (right tool, order, values) | <covered by R-05 / not relevant: ...> |
| Safety and compliance | <covered by R-01 / not relevant: ...> |
