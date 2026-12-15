# EvalBase

**Status: under construction. Not ready to use yet.**

EvalBase is a skill that takes anyone building an AI feature to a first working eval set in about a day, in the AI
tool they already use. You walk away with 20 to 30 real examples, a written definition of good and bad, a set of
checks (code first, an AI judge only where needed), a first run and a results report.

An eval is a test for an AI feature. You give it an input and grade what comes out. Because the same input can give
a different answer on each run, you grade against a written definition of good, not one exact expected string.

## How it works

One guided workflow of 11 steps: set up, understand the feature, find the pattern, gather real examples, run and
read the outputs (error analysis), define good and bad, pick graders, check the judges, run the evals, report, and
save the baseline. Playbooks per kind of AI app and plain templates plug into it.

Start with the `evalbase` skill: it runs the steps in order and hands off to one skill per step. Each step skill
also works on its own when you come back later, for example to rerun your evals after a prompt change.

| Skill | Steps |
|---|---|
| `evalbase` | Start here. Set up, understand the feature, find the pattern |
| `evalbase-examples` | Gather real examples |
| `evalbase-error-analysis` | Run the feature and read what goes wrong |
| `evalbase-rules` | Define good and bad, pick graders |
| `evalbase-judge-check` | Check AI judges against human labels |
| `evalbase-run` | Run, report, save the baseline |

## Layout

```
.agents/skills/            the six skills (source of truth), each with SKILL.md, references/, assets/, scripts/
shared/                    text used by more than one skill, written once and copied in by scripts/sync_skills.py
.claude/skills/            generated copy for Claude Code (do not edit)
prompts/                   paste-in version for chat apps that cannot load skills
examples/                  sample AI features with planted bugs
evals/                     EvalBase's own evals
scripts/                   repo tooling: sync and structure checks
```

## Install

Coming with v1, with a support table that lists only the tools EvalBase has passed its own evals in.

## License

MIT
