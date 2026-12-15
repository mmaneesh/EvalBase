# Check templates

<!-- CARRIED OVER from the draft as-is. To adapt in week 1: read dataset CSV, 3 runs per case, write results.csv. -->

Copy one into your project; do not edit it in place.

- `test_checks_template.py`: pytest. Each check has a `SELFTESTS` entry (one output that must pass, one that must
  fail) and the file refuses to load without it. Writes result rows and a run record with the dataset's SHA-256.
- `checks.template.spec.ts`: the same, for a Playwright-style TypeScript runner.

Run checks one at a time (not in parallel): parallel runners can race on the results file.
