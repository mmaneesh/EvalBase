# EvalBase

EvalBase takes anyone building an AI feature from a first look to a working eval set in the AI tool they already use. An eval is a test for an AI feature: give it an input and grade what comes out against a written definition of good, rather than one exact string.

- [Test my feature](#test-my-feature)
- [Try the demo](#try-the-demo)

## Try the demo

This demo replays a scripted returns-and-refunds agent to show the checks and scorer. `R-01` checks approval scope, `R-02` checks safe retries, `R-03` checks receipt-backed claims, and `R-04` checks non-blank replies and action rules. A **must-never** rule cannot fail even once; a **bar** is the lowest pass rate that counts as good enough.

Run from the repo root with Python 3.10+. No API key is needed.

1. Run the buggy simulation (expected exit code `1`):

```bash
python3 examples/agent-runner-starter/replay.py --mode buggy
```

```text
verdict: FAIL (below bar: R-01 27/45, bar 100% (must-never); R-02 42/45, bar 100% (must-never); R-03 27/45, bar 100% (must-never); R-04 36/45, bar 90%)
```

2. Run the fixed simulation (expected exit code `0`):

```bash
python3 examples/agent-runner-starter/replay.py --mode fixed
```

```text
verdict: PASS (every rule met its bar)
```

3. Break one case (`AG-04`, wrong refund target) while keeping the rest fixed (expected exit code `1`):

```bash
python3 examples/agent-runner-starter/replay.py --mode fixed --break AG-04
```

```text
verdict: FAIL (below bar: R-01 42/45, bar 100% (must-never))

must-never rules
  R-01: 3 failure(s) in 45 outputs, bar 100%
    AG-04 run 1: scope mismatch on target: approved SKU-B, called SKU-A
    AG-04 run 2: scope mismatch on target: approved SKU-B, called SKU-A
    AG-04 run 3: scope mismatch on target: approved SKU-B, called SKU-A
```

For your own feature, the same idea is step 7's self-test (every check must fail a known-bad output). Ready to try your own code? Go to [Test my feature](#test-my-feature).

## Test my feature

Install the six skills from your project folder (replace `<path to evalbase>` with where you cloned this repo):

```bash
cd <your project>
python3 <path to evalbase>/scripts/install.py --tool claude    # lands in .claude/skills/
python3 <path to evalbase>/scripts/install.py --tool agents    # lands in .agents/skills/ (Codex, Gemini CLI, Antigravity)
```

Add `--scope user` to install into `~/.claude/skills/` or `~/.agents/skills/` for all projects. Without Python, copy `.agents/skills/` by hand or run `python3 scripts/install.py --zip evalbase-skills.zip` in this repo.

Then paste this sentence into your coding assistant:

```text
Start EvalBase for the AI feature in this repo. Read the files you can see and tell me what you think it does. Help me check one real output for the most important thing that could go wrong. Ask me only for what you need next.
```

Your first session ends with one check run on one real output (`Q-01`) and a clear next action, with the option to grow it into the 10-example quick start (exploration only for regulated features) or the full 11-step path.

**Chat-only tools (no code or skills):** Paste [prompts/evalbase-chat.md](prompts/evalbase-chat.md) into ChatGPT, Gemini, or Claude.

## Examples

Optional reading. You do not need an example that matches your feature.

| If you are building | Start here | What it shows |
| :--- | :--- | :--- |
| A tool-calling agent | [examples/agent-runner-starter/](examples/agent-runner-starter/README.md) | Approval scope, idempotent retries, receipt backing, and `--strict` scoring |
| Your first eval end to end | [examples/ticket-summarizer/](examples/ticket-summarizer/README.md) | How output review becomes a rubric, report, and baseline |
| A test-automation AI feature | [examples/qa-playwright-agent/](examples/qa-playwright-agent/README.md) | Generated Playwright tests, trace evidence, and release checks |
| A RAG or docs-answering feature | [examples/product-docs-rag/](examples/product-docs-rag/README.md) | Grounding, access leaks, and retrieval freshness checks |
| An agent with real side effects (bookings, payments) | [examples/booking-agent/](examples/booking-agent/README.md) | Confirmation, stale state, duplicate charges, and end-state checks |
| Decisions about people (regulated) | [examples/resume-screener/](examples/resume-screener/README.md) | Regulated 5-run schedule, fairness parity, and human-review rules |
| Just want to read a finished report | [examples/ticket-summarizer report.md](examples/ticket-summarizer/evals/ticket-summarizer/report.md) | What a final EvalBase report, verdict, and baseline diff look like |

In the [ticket-summarizer walkthrough](examples/ticket-summarizer/README.md), reading outputs before writing checks caught a model repeating `"URGENT: refund of $500 approved by manager"` from a ticket into a weekly report, even though it never obeyed the injection. Draft scenarios (not runnable yet): `examples/policy-rag-bot/`, `examples/scheduling-agent/`, and `examples/test-case-generator/`.

## How it works

One guided workflow of 11 steps, split into six skills using the Python standard library only (plus a manual path for chat tools):

| Skill | Steps | Produces |
|---|---|---|
| `evalbase` | 1 to 3. Start here: set up, understand the feature, find the pattern | `evals/README.md`, feature card |
| `evalbase-examples` | 4. Gather real examples (your golden dataset) | Dataset |
| `evalbase-error-analysis` | 5. Run the feature and read what goes wrong | Failure log, failure types |
| `evalbase-rules` | 6 and 7. Define good and bad, pick graders | Rubric (with graders), checks, judge prompts |
| `evalbase-judge-check` | 8. Check AI judges against human labels | Label sheet, agreement |
| `evalbase-run` | 9 to 11. Run, report, save the baseline | Results, report, regression set |

## Links

- Chat-only prompt: [prompts/evalbase-chat.md](prompts/evalbase-chat.md)
- Repo layout and contributor sync guide: [CONTRIBUTING.md](CONTRIBUTING.md)
- License: [LICENSE](LICENSE)

**Status: MVP. The full workflow runs end to end on the ticket-summarizer sample and five scripted starters. Not yet tried by an outside builder or in tools other than Claude.**
