# Changelog

## Unreleased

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
