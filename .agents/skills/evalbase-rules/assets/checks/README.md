# Check template

`checks_template.py`: standard-library Python. If the rule is about what an agent did (tool calls, arguments,
approvals), start from `agent_checks_template.py`; otherwise use `checks_template.py`. Copy it to
`evals/<feature-name>/checks/checks.py`, replace the
example checks with one function per code-graded rule, and give each a self-test (one output that must pass, one
that must fail). The runner refuses to score anything while a self-test is missing or failing. It writes rows in
the `results.csv` format that `evalbase-run` scores.

You can write checks in your project's own test language instead (pytest, Jest, Playwright, anything). They only
need to keep the self-test rule and write the same `results.csv` columns:
`run_id,case_id,run,rule_id,kind,grader,trusted,result,detail`.

A finished example: `examples/ticket-summarizer/evals/ticket-summarizer/checks/checks.py` in the EvalBase repo.
