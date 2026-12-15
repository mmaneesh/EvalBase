---
name: evalbase
description: >-
  Start here to build evals for an AI feature. Guides anyone building an AI feature to a first working eval set in
  about a day: real examples, error analysis of real outputs, a written definition of good and bad, checks (code
  first, an AI judge only where code cannot decide), a first run and a results report. Use when someone wants to
  write evals, evaluate an AI feature, test a chatbot, RAG answers or an agent, or asks where their evals stand.
  Not for ordinary unit or end-to-end tests of code with no AI in it.
---

# EvalBase

<!-- SKELETON: journey, hand-offs and done checks are in place. Step bodies are filled in week 1. -->

An eval is a test for an AI feature: give it an input, then grade what comes out against a written definition of
good, because the same input can give a different answer on each run.

This is the front door. It runs steps 1 to 3 itself, then hands off to one skill per step, always in this order:

| Step | Skill | Produces |
|---|---|---|
| 1 to 3. Set up, understand the feature, find the pattern | `evalbase` (this skill) | `evals/README.md`, feature card |
| 4. Gather real examples | `evalbase-examples` | Dataset |
| 5. Run and read (error analysis) | `evalbase-error-analysis` | Failure log |
| 6 and 7. Define good and bad, pick graders | `evalbase-rules` | Rubric, grader plan, checks, judge prompts |
| 8. Check the judges | `evalbase-judge-check` | Judge labels and agreement |
| 9 to 11. Run, report, save the baseline | `evalbase-run` | Results, report, versioned dataset |

Steps 5 to 7 are a loop: if a run shows a new kind of failure, go back to error analysis.

<!-- BEGIN shared/ground-rules.md (copied by scripts/sync_skills.py; edit the source) -->
## Ground rules (every EvalBase skill)

- **One question at a time.** Each question sets exactly one fact. Recommend a default with a one-line reason. If an
  answer is unclear, read it back and confirm. If a question was skipped, ask it again by name.
- **Read before asking.** Read the project's README, spec or prompt files and `evals/` first. Show what you
  inferred and ask only what is missing.
- **Unknown is not no.** "Don't know" is recorded as unknown, never as no. An unknown is often a finding in itself.
- **Code or no code.** If you can run scripts, run the ones in `scripts/`. If not, ask the user to paste outputs and
  follow the manual path.
- **Numbers come from a script or a count of rows, never from you.** Report only what was printed or counted. Do not
  recompute or round in your head.
- **Ask before anything leaves the machine.** Never send user data to an outside model or service without asking.
- **Files, not chat.** Write everything into `evals/<feature-name>/`. After each step, update the progress table in
  `evals/README.md` and run that step's done check.
<!-- END shared/ground-rules.md -->

## Where are we?

If `evals/README.md` exists, read its progress table, tell the user which steps are done, and offer the next one.
Do not redo a finished step unless the user asks.

## Step 1: Set up

Ask what the AI feature is, which AI tool is running EvalBase, whether it can run code, and where the feature's
outputs can be collected. Then ask one screening question: does this touch money, health, insurance, personal data
or legal decisions? A yes switches on the regulated overlay (`references/overlay-regulated.md`).

Template: `assets/evals-readme.md` → `evals/README.md`, with the progress table. When the overlay is on, also
`assets/sign-off.md`.
Done when: the feature, the runner (code or manual) and the overlay decision are written down.

## Step 2: Understand the feature

Interview the user about inputs, outputs, users, what a bad answer costs, and the rules the feature must always or
must never follow.

Template: `assets/feature-card.md` → `evals/<feature-name>/feature-card.md`.
Done when: the card names the inputs, outputs, users, top three risks and the must-always and must-never rules.

## Step 3: Find the pattern

Match the feature to one or more patterns and load each matching playbook. Most features mix two. Record the
patterns in the feature card; the step skills read them from there.

| Pattern | Playbook |
|---|---|
| Test-automation AI | `references/playbook-test-automation.md` |
| Chatbot or assistant | `references/playbook-chatbot.md` |
| RAG (answers from documents) | `references/playbook-rag.md` |
| Agent that takes actions | `references/playbook-agent.md` |
| Content generation | `references/playbook-content-generation.md` |
| Classification or extraction | `references/playbook-classification-extraction.md` |
| Search or recommendation | `references/playbook-search-recommendation.md` |

Domain notes: `references/domain-notes.md`.
Done when: the patterns are named in the feature card with a one-line reason each.

## Hand-off

Tell the user the next step is gathering real examples and continue with `evalbase-examples`. If that skill is
not installed, say so and point to the README's install section.
