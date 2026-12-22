# Changelog

## Unreleased

- First-run block in `README.md` and `--break <case_id>` flag across all five runnable `replay.py` examples.
- Single `Start here` table by feature type in `README.md` linking all five runnable examples, the walkthrough, and the finished report.
- `Can't catch` blind-spot column in `rubric.md` and starter `"the task happened"` check in chatbot and agent playbooks.
- Paired cases (`variant_of` and `variant_expect`) in dataset templates, docs, code-check patterns, and a worked pair in `examples/booking-agent`.
- Full multi-turn conversation and agent outcome, path, and recovery guide in `shared/multi-turn-and-agents.md`.
- `After the baseline` checklist in `ci-and-regression.md` with a worked v2 booking-miss example, linked from step 11 and the report template.
- Honesty fixes: `"met, thin evidence"` note and `--dataset` `source` split in `score_run.py`; `"the rule is unclear"` and optional 10-row solo relabel in `evalbase-judge-check`.
- Real `--baseline` diff lines added to the `ticket-summarizer` walkthrough in `README.md`.
- Agent end-state store check (`check_end_state`) added to `shared/playbook-agent.md` and implemented in `examples/booking-agent`.
- `evalbase-run` (steps 9 to 11) written in full, with `score_run.py` (run record with the dataset hash; must-never
  results, pass rates with 95% ranges, flaky cases, change since a baseline; untrusted judges reported as
  unverified) and a results report template.
- One standard-library check template that writes `results.csv` replaces the draft's pytest and TypeScript
  templates.
- Finished sample: `examples/ticket-summarizer` run through all 11 steps, two prompt versions, 3 runs per case.
- Template example values now use the ticket summarizer instead of a test-automation feature.
- README rewritten as a walkthrough of the sample's real results.
- Judge path: `evalbase-judge-check` (step 8) written in full, with a label template and `judge_agreement.py`
  (stratified split into examples, tuning and test; true positive and true negative rates; a judge below 0.80 or
  with fewer than 20 labels is marked not trusted). The judges guide now explains how a judge is checked.
- Quick start: a 30-minute first look in the `evalbase` skill (10 examples, one code check, a one-page report),
  reused by the full path.
- Chatbot and RAG playbooks written to the same depth as test-automation. The other four playbooks are marked
  coming soon.
- README leads with the worked example (heal verdicts in a Playwright framework); results are placeholders until
  the first real run.
- Core path written: `evalbase` (steps 1 to 3), `evalbase-examples` (step 4), `evalbase-error-analysis`
  (step 5) and `evalbase-rules` (steps 6 and 7), with their templates, the test-automation playbook, the
  regulated overlay and the judge-writing guide.
- New scripts: `pii_scan.py` (stops on personal data or secrets) and `count_failures.py` (counts the failure
  log), with unit tests.
- Repo skeleton: a starter skill, `evalbase`, plus five step skills at `.agents/skills/`, with shared text in
  `shared/` and a generated copy for Claude Code. Why: `docs/skill-split.md`.
- Carried over from the November 2026 draft: the check self-test rule, must-never (hard gate) rules, check
  patterns, agent trace patterns, the run record with a dataset hash, small-sample honesty rules, the Python and
  TypeScript check templates, and three planted-bug examples.
- Structure checks, a sync check and unit tests, run in CI.
