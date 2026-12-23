---
name: evalbase-error-analysis
description: >-
  EvalBase step 5: error analysis. Run an AI feature on its eval examples, read every output, write a note per
  example, group the notes into failure types and count them, before any rules or checks are written. Use when
  asked to find what is going wrong with an AI feature, review its outputs or traces, or after a model, prompt or
  data change. To start evals from scratch, use evalbase.
---

# EvalBase: run and read (step 5)

Part of EvalBase. To start from scratch, use `evalbase`, which runs the steps in order.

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

## Before you start

Read `evals/README.md`, `evals/<feature-name>/feature-card.md` and the dataset. If they are missing, stop and run
`evalbase` (no feature card) or `evalbase-examples` (no dataset) first.

- The dataset should have at least 20 rows. With fewer, say how many and continue only if the user agrees.
- If the feature has nothing to run yet, follow "Nothing to run yet" in `references/error-analysis.md` and mark
  every failure type `hypothesized`.
- If a failure log already exists, this is a revisit (after a model, prompt or data change): start a new log,
  `failure-log-<date>.csv`, and compare its types with the old one at the end.

## Step 5: Run and read

Method: `references/error-analysis.md`. Ask the label owner to take part: the notes are theirs.

1. **Run.** Run the feature once on every dataset row, and three times on every row that can break a must-never
   rule from the feature card (the rules column is not filled until step 6, so judge by the card and the row's
   tags): one clean run can pass by luck, and a must-never failure that shows once in three is a finding. Save each
   output as a row of `evals/<feature-name>/runs/<v>/outputs.csv` (`case_id,run,output`). For conversations and
   agents, save every turn, step and tool call under `runs/<v>/traces/` (`references/multi-turn-and-agents.md`, trace format
   `assets/trace-event.schema.json`). Manual runner: give the user the inputs one at a time and save what they
   paste back.
2. **Notes.** Create `evals/<feature-name>/failure-log.csv` from `assets/failure-log.csv`. For each output, the
   owner reads it **alongside its raw tool calls, tool results, or retrieved chunks** and writes a free note, or
   "no problem found" with `failure_type` `none`. You may draft notes, but show them and let the owner correct them.
   Record the first failure **and every subsequent critical or must-never failure**, linking each to the relevant tool
   call, tool result, or reply.
3. **Group.** Only after the owner has confirmed every note, propose failure types, starting from the feature
   card's playbook items. The owner approves, renames or splits them. Fill `failure_type` on every row.
4. **Count.** Run `python3 <folder of this SKILL.md>/scripts/count_failures.py evals/<feature-name>/failure-log.csv`, or count rows by hand, and show the
   printed counts as they are.
5. **Saturation.** Say whether the last 10 outputs added a new type. If they did, collect another batch of 10 examples
   before locking the failure types.
6. **Decide.** With the owner, give each type a decision: `fix now`, `eval`, `must-never` or `watch`. Anything that
   breaks a must-never rule from the feature card is `must-never`.
7. **Agree the top three.** Write `evals/<feature-name>/failure-types.md` from `assets/failure-types.md`, with the
   counts, statuses, decisions and the top three the owner agreed.

Done when: every example has a note (the count script exits 0), every type has a count, a status and a decision,
the owner has agreed the top three types, and the progress table shows step 5 done.

## Hand-off

For `fix now` types, tell the user what to fix and keep one case each as a regression case. Then continue with
`evalbase-rules` to turn the `eval` and `must-never` types into rules. If the user changes the feature first, run
this step again on the new outputs before writing rules.
