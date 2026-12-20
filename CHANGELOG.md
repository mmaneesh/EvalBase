# Changelog

## Unreleased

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
