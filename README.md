# EvalBase

EvalBase takes anyone building an AI feature from a first look to a working eval set in the AI tool they already use. An eval is a test for an AI feature: give it an input and grade what comes out against a written definition of good, rather than one exact string.

- [Get started](#get-started)
- [How to use it](#how-to-use-it)
- [Try the demo](#try-the-demo)

## What you need

- An AI coding assistant: Claude Code, Codex, Gemini CLI, Cursor, Copilot or Antigravity. No coding assistant? Paste
  [prompts/evalbase-chat.md](prompts/evalbase-chat.md) into ChatGPT, Gemini or Claude instead.
- [Node.js](https://nodejs.org) 22.20 or later to install, and Python 3.10 or later to run the checks.
- One real answer or result from your AI feature, and the input that produced it. A made-up one works if you have none yet.

EvalBase is six folders of instructions, called skills, that your assistant reads. Installing it does not change your app's
code. Your results go in a new `evals/` folder in your project.

<a id="test-my-feature"></a>
## Get started

**1. Open a terminal in your own project** (not in this repo).

**2. Install EvalBase:**

```bash
npx skills add mmaneesh/EvalBase -y
```

**3. Open your AI assistant in the same project and paste this:**

```text
Start EvalBase for the AI feature in this repo. Read the files you can see and tell me what you think it does. Help me check one real output for the most important thing that could go wrong. Ask me only for what you need next.
```

**4. Answer its questions.** It tells you what it thinks your feature does, asks for one real output, reads it with you, and
helps you pick one thing to check. For something code can check, you see a result like this:

```text
Q-01  R-01  FAIL  never answers the parking question
cases: 1 of 1 checked
rule checks: 0 of 1 passed
One output checked. This does not tell you how often it happens.
```

A `FAIL` here is useful: you found a problem before your users did. Your assistant then offers the next step.

**If your assistant does not know EvalBase,** run `/reload-skills` in Claude Code or `/skills reload` in Gemini CLI, or start a
new session.

<details>
<summary>Other ways to install</summary>

**Let your assistant do it.** Paste: `Run "npx skills add mmaneesh/EvalBase -y" in this project, then read the installed evalbase
SKILL.md and start EvalBase for the AI feature in this repo.`

**With Python instead of Node.** Clone this repo next to your project, then from your project folder run ONE of these:

| Your assistant | Command |
|---|---|
| Claude Code | `python3 ../EvalBase/scripts/install.py --tool claude` |
| Any other | `python3 ../EvalBase/scripts/install.py --tool agents` |

**By hand.** Copy the six folders inside `.agents/skills/` into `.claude/skills/` (Claude Code) or `.agents/skills/` (other assistants) in
your project. Folders that start with a dot are hidden on a Mac: press Cmd+Shift+. in Finder to see them.

</details>

## The flow

<a href="docs/diagrams/evalbase-journey-light.svg">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/evalbase-journey-dark.svg">
    <img alt="EvalBase flow: start with one check on one output, grow it to a 10-example quick start, then follow 11 steps across six skills to a report and a baseline." src="docs/diagrams/evalbase-journey-light.svg">
  </picture>
</a>

Start on the top row. Everything below it is the full path, for when you need a release verdict. Follow the green arrows.
Click the picture to see it full size.

You can stop after any step. Your progress is saved in `evals/README.md`.

## How to use it

You talk to your assistant in plain words. You do not need to remember step numbers.

| When you want to | Say |
|---|---|
| Check one output | "Help me check one real output with EvalBase" |
| Get a wider first look, in about 30 minutes | "Do the EvalBase 10-example quick start" |
| Decide if the feature is ready to release | "Take me through the full EvalBase path" |
| Pick up where you left off | "Where do my evals stand?" |
| Test a prompt or model change | "I changed the prompt. Rerun the evals and compare with the baseline" |

**Reading a verdict**

| Verdict | Meaning |
|---|---|
| `PASS` | Every rule met its bar, with enough runs to say so |
| `FAIL` | At least one rule is below its bar. The failures are listed under the verdict |
| `INCOMPLETE` | Nothing failed, but something is unproven, such as too few runs or an unchecked AI judge |
| `REGRESSED` | Something that used to work now fails |

The first check and the quick start give no verdict. Only the full path does.

## Try the demo

Replays a scripted returns-and-refunds agent (Python 3.10+, no API key). `R-01` checks approval scope, `R-02` safe retries, `R-03` receipt claims, and `R-04` non-blank replies.

The demo runs from a copy of this repo, so download it first: `git clone https://github.com/mmaneesh/EvalBase.git`, then `cd EvalBase`.

1. Buggy simulation (exit `1`):

```bash
python3 examples/agent-runner-starter/replay.py --mode buggy
```

```text
verdict: FAIL (below bar: R-01 27/45, bar 100% (must-never); R-02 42/45, bar 100% (must-never); R-03 27/45, bar 100% (must-never); R-04 36/45, bar 90%)
```

2. Fixed simulation (exit `0`):

```bash
python3 examples/agent-runner-starter/replay.py --mode fixed
```

```text
verdict: PASS (every rule met its bar)
```

3. Break one case (`AG-04`, wrong refund target; exit `1`):

```bash
python3 examples/agent-runner-starter/replay.py --mode fixed --break AG-04
```

```text
verdict: FAIL (below bar: R-01 42/45, bar 100% (must-never))
failures seen
  R-01 AG-04 (runs 1, 2, 3): scope mismatch on target: approved SKU-B, called SKU-A
```

Ready to try your own code? Go to [Get started](#get-started).

## Examples

Optional reading. You do not need an example that matches your feature.

| If you are building | Start here | What it shows |
| :--- | :--- | :--- |
| A tool-calling agent | [examples/agent-runner-starter/](examples/agent-runner-starter/README.md) | Approval scope, idempotent retries, receipt backing, `--strict` scoring |
| Your first eval end to end | [examples/ticket-summarizer/](examples/ticket-summarizer/README.md) | Output review to rubric, report, and baseline |
| A test-automation AI feature | [examples/qa-playwright-agent/](examples/qa-playwright-agent/README.md) | Playwright tests, trace evidence, release checks |
| A RAG or docs-answering feature | [examples/product-docs-rag/](examples/product-docs-rag/README.md) | Grounding, access leaks, retrieval freshness |
| An agent with real side effects | [examples/booking-agent/](examples/booking-agent/README.md) | Confirmation, stale state, duplicate charges, end-state checks |
| Decisions about people (regulated) | [examples/resume-screener/](examples/resume-screener/README.md) | Regulated 5-run schedule, fairness parity, human review |
| Just want to read a finished report | [examples/ticket-summarizer report.md](examples/ticket-summarizer/evals/ticket-summarizer/report.md) | Final report, verdict, and baseline diff |

Draft scenarios (not runnable yet): `examples/policy-rag-bot/`, `examples/scheduling-agent/`, `examples/test-case-generator/`.

## How it works

11 steps across six Python standard-library skills (plus a manual path for chat tools):

| Skill | Steps | Produces |
|---|---|---|
| `evalbase` | 1–3. Set up, understand feature, find pattern | `evals/README.md`, feature card |
| `evalbase-examples` | 4. Gather real examples (golden dataset) | Dataset |
| `evalbase-error-analysis` | 5. Run feature and read outputs | Failure log, failure types |
| `evalbase-rules` | 6–7. Define good/bad, pick graders | Rubric, checks, judge prompts |
| `evalbase-judge-check` | 8. Check AI judges against human labels | Label sheet, agreement |
| `evalbase-run` | 9–11. Run, report, save baseline | Results, report, regression set |

## Links

- Chat-only prompt: [prompts/evalbase-chat.md](prompts/evalbase-chat.md)
- Repo layout and contributor sync guide: [CONTRIBUTING.md](CONTRIBUTING.md)
- License: [LICENSE](LICENSE)

**Status: MVP. Runs end to end on ticket-summarizer and five scripted starters. Not yet tried by an outside builder, and most runs so far used Claude.**
