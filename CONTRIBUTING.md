# Contributing to EvalBase

## What is in this repo

```text
.agents/skills/     the six skills. This is what you install. Each skill is self-contained.
.claude/skills/     an exact copy of .agents/skills for Claude Code. Generated; do not edit.
shared/             text used by several skills (playbooks, ground rules, judge guide), written once here and
                    copied into each skill that needs it by scripts/sync_skills.py
examples/           sample AI features (five runnable starters, the ticket-summarizer walkthrough, three drafts)
evals/unit/         tests for EvalBase's own scripts
scripts/            repo tooling: the copy step and a structure check, both run in CI
docs/               why the repo is shaped this way
prompts/            evalbase-chat.md: the paste-in version for chat apps that cannot load skills
```

## Examples

Examples show the skill. They are not part of it. New behaviour goes in the skill or its templates first. If
something works only inside `examples/`, it is not a feature. Prove a change on a feature that no example covers.

## Syncing skills

To change shared text, edit it in `shared/` and run:

```bash
python3 scripts/sync_skills.py
```

Edit skill-specific text in `.agents/skills/`, then run the same command to refresh `.claude/skills/`. Verify both with:

```bash
python3 scripts/sync_skills.py --check
python3 scripts/check_structure.py
```
