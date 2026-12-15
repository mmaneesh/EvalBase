# Grader plan: <feature name>

<!-- EvalBase template. One row per rubric rule. Pick the cheapest grader that can decide the rule reliably. -->

| Rule | Grader | File | Self-test | Trusted | Why this grader |
|---|---|---|---|---|---|
| <R-01> | code | <checks/test_checks.py::check_no_invented_elements> | <passed 2026-12-15> | yes | <element names can be matched against the story and page text> |
| <R-02> | judge | <judges/R-02-judge.md> | n/a | <not trusted yet> | <"checkable" needs reading the sentence; code would miss paraphrases> |
| <R-03> | human | <label owner reviews failing cases> | n/a | yes | <needs the domain expert's call> |

- **Self-test** (code checks): the check passed one known-good output and failed one known-bad output on the date
  shown. A check with no passed self-test scores nothing.
- **Trusted** (judges): `not trusted yet` until `evalbase-judge-check` records its agreement with human labels.
  Results from an untrusted judge are reported as unverified.
