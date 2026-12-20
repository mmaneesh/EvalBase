# From the November 2026 draft: keep, change, add

This repo starts fresh from the draft (v0.1, four Claude plugin skills). Only the parts below were carried over.
The goal is a portable set of skills that works in any AI tool, with error analysis before any rule is written.
Paths below are under `.agents/skills/` unless they start with `shared/`.

## Kept, and where it now lives

| From the draft | Now in |
|---|---|
| "Numbers come from a script, never from you"; "not tested is not passed"; never lower a bar silently | `shared/ground-rules.md` (in every SKILL.md), `evalbase-run/references/metrics-and-reporting.md` |
| Unknown is not no; one question sets one fact; read back; read the README first | `shared/ground-rules.md` (in every SKILL.md) |
| Failure-type writing rules (one failure per rule, observed not felt, two people label the same) | `evalbase-rules` step 6, `evalbase-error-analysis/references/error-analysis.md` |
| Hypothesized failure types for features with nothing to run yet | `evalbase-error-analysis` |
| Code first, judge for meaning, human for the rest; check patterns table | `evalbase-rules/references/code-checks.md` |
| Prove every check: pass one known-good, fail one known-bad | `evalbase-rules` step 7, `references/code-checks.md`, `assets/checks/` |
| Must-never (hard gate) rules | `evalbase-rules/references/code-checks.md` |
| Trace format, trace patterns, replay versus run | `shared/trace-event.schema.json`, `shared/multi-turn-and-agents.md`, `evalbase-rules/scripts/trace_patterns.py` |
| Run record with the dataset's SHA-256 | `evalbase-run` step 9 and `references/metrics-and-reporting.md`, `evalbase-rules/assets/checks/` |
| Small-sample honesty and the Wilson helper; what a clean must-never run proves | `evalbase-run/scripts/stats.py`, `evalbase-run/references/metrics-and-reporting.md` |
| Synthetic-case rules | `evalbase-examples/references/datasets-and-privacy.md` |
| Python and TypeScript check templates (invisible character in the TypeScript regex fixed) | `evalbase-rules/assets/checks/` |
| Planted-bug fixtures (RAG bot, scheduling agent, summarizer) | `examples/` |
| Private-term lint | `scripts/check_structure.py`, word list in gitignored `.private/banned_terms.txt` |
| Unit tests for stats, trace patterns and the template self-test | `evals/unit/` |

## Changed

| Draft | Now |
|---|---|
| Four Claude-only plugin skills, every step calls `${CLAUDE_PLUGIN_ROOT}` | A starter skill plus five step skills in `.agents/skills/` (tool-agnostic Agent Skills format), generated copy in `.claude/skills/`, steps say "if you can run scripts". Why: `skill-split.md` |
| Brainstorm failure modes first | Gather real examples, run and read them, then write rules (steps 4 to 6) |
| About 5 questions at a time, 22-key maturity form and roadmap | One question at a time with a recommended default; maturity and roadmap dropped from v1 |
| One run per case | 3 runs per case (5 with the regulated overlay) |
| YAML files, PyYAML and jsonschema required | CSV, JSONL and markdown; scripts use the standard library only |
| Gates on the Wilson lower bound per severity | Plain pass rates with an honesty note; confidence gates wait for the later CI framework |
| train / dev / test on the main dataset | Splits only for judge labels |

## Left out on purpose

- `roadmap.py`, `roadmap-rules.yaml`, intake answers and expected roadmaps (the maturity roadmap is out of v1).
- `validate.py`, `scorecard.py`, `splits.py` and the CLI (YAML-based; to be rewritten as `run_checks.py` and
  `make_report.py`).
- The approval-hook experiment and its scripts (EvalBase measures; it does not enforce). Possible talk material.
- Design spec, addendum, build plan, build notes and the long guide (internal context; not for a public repo).

## Still to adapt or add

- Done 2026-12-20: the check template now reads the CSV dataset and writes `results.csv`; the Python and TypeScript
  draft templates were replaced by one standard-library template (checks can be written in any language that writes
  the same columns). `judge_agreement.py` and `score_run.py` replace the planned `run_checks.py` and
  `make_report.py`: the report is filled from `score_run.py` output.
- Every file still marked STUB: the four "coming soon" playbooks, domain notes, the paste-in chat prompt.
- Add `skills-ref validate` to CI once its install route is confirmed.
