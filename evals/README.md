# EvalBase's own evals

EvalBase is tested the way it tells others to test.

| Layer | What it checks | Where | Status |
|---|---|---|---|
| 1. Structure | For every skill: frontmatter, SKILL.md length, every named file and skill exists, CSV headers; shared copies, ground rules and the Claude copy match; no private terms | `scripts/check_structure.py`, `scripts/sync_skills.py --check`, `evals/unit/` | In place |
| 2. Trigger | About 20 prompts where EvalBase should switch on and 20 where it should not, plus look-alike prompts that must reach the right step skill; at least 90% right both ways | `evals/trigger/` | Week 3 |
| 3. Behavior | Scripted builder personas: one question at a time, no skipped error analysis, overlay switches on, PII refused | `evals/behavior/` | Week 3 |
| 4. Outcome | Eval sets built with EvalBase catch every planted bug in `examples/` and do not flag the fixed versions | `evals/outcome/` | Week 3 |
| 5. Cross-tool | Layers 2 to 4 in each tool; only tools that pass go in the README support table | `evals/cross-tool/` | Week 3 |

Run layer 1 locally:

```
python scripts/sync_skills.py --check
python scripts/check_structure.py
python -m pytest -q
```
