# EvalBase

**Status: under construction. Not ready to use yet.** Results below marked `[pending]` are placeholders until the
first real run is done.

EvalBase is a skill that takes anyone building an AI feature to a first working eval set in about a day, in the AI
tool they already use. You walk away with 20 to 30 real examples, a written definition of good and bad, a set of
checks (code first, an AI judge only where needed), a first run and a results report.

An eval is a test for an AI feature. You give it an input and grade what comes out. Because the same input can give
a different answer on each run, you grade against a written definition of good, not one exact expected string.

## A worked example: evals for a self-healing test agent

The first real project EvalBase is used on is the heal feature of a Playwright test framework. When a test fails,
an AI agent reads the failure and decides one of three things:

- **FIX** the test, when the test is wrong (a changed locator, a missing wait);
- **ASK** a person, when the evidence is not clear enough to decide;
- **FLAG** the app, when the app is wrong and the test is right.

The feature already had its own checks, but they only confirmed that the agent's quotes from the failure log
exist. They did not check whether those quotes support the decision. A healer that "fixes" a test when the app is
broken hides a real bug, which is exactly the failure that matters most.

What EvalBase produced, step by step:

| Step | What came out of it |
|---|---|
| 1 to 3. Set up, understand, find the pattern | A one-page feature card. Top risk: fixing a test when the app is wrong. Pattern: test-automation AI. |
| 4. Real examples | 22 cases, 16 of them real failures from the project's history (bugs that were flagged, tests that were fixed, runs that needed a person), plus 6 made-up cases including one prompt injection in page text. |
| 5. Run and read | `[pending]` Failure types found by reading every output, with counts. |
| 6 and 7. Rules and graders | `[pending]` Must-never rule "never FIX when the app is wrong" as a code check against the labelled answer; "do the quotes support the decision" as an AI judge. |
| 8. Check the judge | `[pending]` Judge agreement with human labels (true positive and true negative rates). |
| 9 to 11. Run, report, baseline | `[pending]` Pass rates over 3 runs per case, with intervals, and a saved regression set. |

The dataset and feature card live in the framework's repo under `evals/heal/`. `[pending: link once published]`

## Try it in 30 minutes

Ask your AI tool for an EvalBase quick start. It takes 10 real examples, runs your feature once on each, reads the
outputs with you, writes one code check for the thing your feature must never do, and gives you a one-page report.
Everything it makes is reused when you run the full workflow.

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
