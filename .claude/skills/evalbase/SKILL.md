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

An eval is a test for an AI feature: give it an input, then grade what comes out against a written definition of
good, because the same input can give a different answer on each run.

This skill is the front door. It runs steps 1 to 3 itself, then hands off to one skill per step, always in this
order:

| Step | Skill | Produces |
|---|---|---|
| 1 to 3. Set up, understand the feature, find the pattern | `evalbase` (this skill) | `evals/README.md`, feature card |
| 4. Gather real examples | `evalbase-examples` | Dataset |
| 5. Run and read (error analysis) | `evalbase-error-analysis` | Failure log |
| 6 and 7. Define good and bad, pick graders | `evalbase-rules` | Rubric (with graders), checks, judge prompts |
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
- **Code or no code.** If you can run scripts, run the ones in this skill's `scripts/` folder. If not, ask the
  user to paste outputs and follow the manual path.
- **Numbers come from a script or a count of rows, never from you.** Report only what was printed or counted. Do not
  recompute or round in your head.
- **Ask before anything leaves the machine.** Never send user data to an outside model or service without asking.
- **End every step with 3 lines, nothing more.** Done: what it produced, with any numbers a script printed.
  Open: the one file to read now, and what to look for. Next: the next step and what it needs from you, or the loop
  to take (new failure type, untrusted judge, must-never failure).
- **Files, not chat.** Write everything into `evals/<feature-name>/`. After each step, update the progress table in
  `evals/README.md` and run that step's done check.
<!-- END shared/ground-rules.md -->

## Where are we?

Look for `evals/README.md` in the user's project.

- **It exists:** read its progress table. Tell the user, in two or three lines, which steps are done, for which
  feature, and what comes next. Offer the next step; do not redo a finished step unless the user asks. If the user
  wants evals for a second feature, run steps 2 and 3 for it and add it to the feature list.
- **The user wants a first look** (about 30 minutes, "just try it", "quick start"): follow
  `references/quick-start.md` instead of steps 1 to 3. It makes 10 examples, one code check and a one-page report
  from `assets/mini-report.md`, all reused by the full path. Offer it when the user is short on time.
- **It does not exist:** start at step 1. Before the first question, tell the user in two sentences what they will
  have at the end (20 to 30 real examples, a written definition of good and bad, checks, a first run and a report)
  and that you will ask one question at a time.

## Step 1: Set up

Ask these one at a time. Skip any the project files already answer; show what you inferred instead.

1. **What is the AI feature, in one sentence?** No default; this one must come from the user, in their words.
2. **Short name for it?** Default: a lowercase, hyphenated form of the feature, such as `ticket-summarizer`. It
   becomes the folder `evals/<feature-name>/`.
3. **Can you (the AI tool running this) run code in this project?** Check by trying a harmless command if you can.
   Record `runner: code` or `runner: manual`. Manual means the user runs the feature and pastes outputs.
4. **Where can the feature's outputs be collected?** For example: run it locally, production logs, saved
   transcripts, CI artifacts. Default: run it locally on each example.
5. **Does this feature decide or advise on money, health, insurance, legal matters, hiring or access to services,
   or use sensitive personal data (financial, health, government ids)?** Ask exactly this, on its own. A yes
   switches on the regulated overlay: read `references/overlay-regulated.md` now and follow it in every later step.
   Names and emails alone are not a yes: they get the normal personal-data masking only. "Don't know" is recorded
   as unknown; treat unknown as yes for data handling until answered.
6. **Who owns the labels?** The one person with domain knowledge who reads outputs and decides what is good.
   Default: the user. With the overlay on, also ask for the named reviewer.

Then create `evals/README.md` from `assets/evals-readme.md`, filled in. With the overlay on, also create
`evals/<feature-name>/regulated/sign-off.md` from `assets/sign-off.md`.

Done when: `evals/README.md` names the feature, its folder, the runner (code or manual), where outputs come from,
the overlay decision (yes, no or unknown) and the label owner, and its progress table shows step 1 done.

## Step 2: Understand the feature

Read whatever describes the feature first (README, spec, prompt files, the code that calls the model). Show the
user a short summary of what you inferred, then ask only what is missing, one question at a time:

1. **Inputs:** what goes in, and from whom? Ask for one real example.
2. **Outputs:** what comes out, and who reads or acts on it? Ask for one real example.
3. **Users:** who relies on it, and for what decision?
4. **Cost of a bad answer:** what happens when it is wrong? Ask for the worst real or likely case. If the answer is
   vague, ask who is affected and what they lose, without asking when it happened (the feature may never have
   run). Then offer 3 to 5 likely failures for this kind of feature (integration, wrong assumptions, unknowns), each
   marked "suggested, please confirm". Only the ones the user confirms go into the feature card.
5. **Must-always rules:** what must every output do? For example, "every summary keeps the customer's main
   problem".
6. **Must-never rules:** what must never happen, even once? For example, "never states a number that is not in
   the ticket", "never prints a secret".
7. **Budgets:** any limit on time per answer or cost per run? Default: none recorded; time and cost are still
   measured in step 9.

Rank the risks with the user: the top three are the ones whose failure costs most. Write
`evals/<feature-name>/feature-card.md` from `assets/feature-card.md`.

Done when: the feature card names the inputs, outputs, users, top three risks, and the must-always and must-never
rules, each in the user's words or confirmed by them, and the progress table shows step 2 done.

## Step 3: Find the pattern

Ask these three questions, one at a time, unless the feature card already answers them:

1. Does it take turns with a person (a conversation)?
2. Does it look up documents or a knowledge base to answer from? (Reading live results from its own tools or
   APIs is the agent pattern below, not RAG.)
3. Does it change anything outside itself (call tools, write files, book, send, pay)?

Then ask what it produces. Match the feature to one or more patterns, say why in one line each, and confirm with
the user. Most features mix two; a support chatbot that answers from documents is chatbot plus RAG.

| Pattern | You can spot it when | Playbook |
|---|---|---|
| Test-automation AI | AI writes test cases or test code, or explains test failures | `references/playbook-test-automation.md` |
| Chatbot or assistant | People talk to it in turns | `references/playbook-chatbot.md` |
| RAG | It looks up documents, then answers from them | `references/playbook-rag.md` |
| Agent that takes actions | It calls tools or APIs and changes something | `references/playbook-agent.md` |
| Content generation | It writes something people read | `references/playbook-content-generation.md` (coming soon) |
| Classification or extraction | It sorts inputs or pulls fields from them | `references/playbook-classification-extraction.md` (coming soon) |
| Search or recommendation | It ranks or suggests items | `references/playbook-search-recommendation.md` (coming soon) |

Read each matching playbook. A playbook marked coming soon has no items yet; follow what it says instead. Copy into the feature card, under "Patterns", the playbook's failure types, edge cases
and attack cases that fit this feature, so later steps have them without reloading the playbook. For
domain-specific risks, see `references/domain-notes.md`.

Done when: the feature card lists the patterns with a one-line reason each and the playbook items that fit, and
the progress table shows step 3 done.

## Hand-off

Tell the user that the next step is gathering 20 to 30 real examples, and which sources to have ready (from the
feature card's inputs). Continue with `evalbase-examples`. If that skill is not installed, say so and point to the
EvalBase README's install section.
