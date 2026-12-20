# Rubric: <feature name>

<!-- EvalBase template. One section per rule. Every rule comes from a failure type in failure-types.md (or a
must-never rule in the feature card), and every example is a real case from the dataset. Step 6 fills in what each
rule means; step 7 fills in the Grader, Self-test and Trusted columns and each rule's Grader line. -->

Dataset <v1>. Agreed by <label owner> on <date>.

| Rule | Kind | From failure type | Grader | Self-test | Trusted |
|---|---|---|---|---|---|
| <R-01> | must-never | <leaks-contact-details> | <code: checks/checks.py `r01_no_account_number`> | <passed 2026-12-20> | yes |
| <R-02> | rule | <adds-diagnosis-or-advice> | <judge: judges/R-02-judge.md v1> | n/a | <not trusted yet> |

- **Kind:** `must-never` (one failure fails the run; never averaged) or `rule` (reported as a pass rate).
- **Grader:** `code`, `judge` or `human`, with the file. **Self-test** (code checks): the date the check passed one
  known-good output and failed one known-bad output; a check with no passed self-test scores nothing.
- **Trusted** (judges): `not trusted yet` until `evalbase-judge-check` records its agreement with human labels.
  Results from an untrusted judge are reported as unverified.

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
