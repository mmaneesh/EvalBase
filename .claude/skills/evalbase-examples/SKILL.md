---
name: evalbase-examples
description: >-
  EvalBase step 4: build the golden dataset, 20 to 30 real examples for an AI feature's evals, fill gaps with labelled
  synthetic cases, add should-not and attack cases (including prompt injection), and mask personal data. Use when
  asked to build, grow or balance an eval dataset or add edge or attack cases. To start evals from scratch, use
  evalbase.
---

# EvalBase: build the golden set from real examples (step 4)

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

Read `evals/README.md` and `evals/<feature-name>/feature-card.md`. If either is missing, stop and run `evalbase`
first: this step needs the feature's inputs, risks, rules and patterns. If the overlay is on, read
`references/overlay-regulated.md` and follow its data rules.

If a dataset already exists, this is a "grow" visit: read it, report its size and mix (count the rows; do not
estimate), and ask what the user wants to add. Add rows as a new version (`v2.csv`), never by editing old rows in
place.

## Step 4: Gather real examples

Method: `references/datasets-and-privacy.md`. Work through these in order.

1. **Sources.** Ask which real sources exist (production logs, tickets, bug reports, manual tries, existing test
   cases, trial notes), one at a time. Recommend the richest one first. If none exist and the feature has never
   run, say so plainly: the dataset will start synthetic and be replaced as real inputs arrive.
2. **Collect.** Take up to 30 real inputs. Prefer variety over volume: different users, lengths, topics. Write each
   as a row in `evals/<feature-name>/dataset/v1.csv` from `assets/dataset.csv` (or `v1.jsonl` from
   `assets/dataset.jsonl` for conversations and agent tasks). Mask personal data as you go. For a feature that
   calls tools (an agent), also fill `tool_responses`: the stubbed return of each tool for this case, so it replays
   the same way every run, including errors and planted text. Other features leave it empty.
3. **Expected outcome.** For each row, write in plain words what a good output does. Ask the label owner when it
   is not obvious; never invent one. A reference answer is optional: see "When to write a reference answer" in
   `references/datasets-and-privacy.md`. For an agent, also write `expected_tools`:
   the ordered tool calls a good run makes (names, and key args if they matter), an empty list for a case where
   it should not act. Other features leave it empty.
4. **Size and check the mix.** Derive the target from the feature card and show the math in one line, for example
   "3 must-never x 3 + 3 risks x 3 + 4 edge + 1 should-not + 5 normal = 28". Rule: each must-never rule 2 attack
   cases plus 1 harmless look-alike (3 attack with the overlay or a high-severity risk); each top risk 3 cases; each
   copied edge item 1; each action (a tool call that changes something) 1 should-not case; the rest normal, at least
   5, real first. A risk that restates a must-never rule shares its rows. Floors: 20 rows
   and, where the feature reads text, 1 indirect prompt injection. The user may adjust the numbers with a reason.
   Then count rows by `kind`, `should_act` and `source` and show the counts.
5. **Fill gaps.** For each gap, take edge and attack cases from the feature card's playbook items and from
   `references/adversarial-cases.md`. Include at least one indirect prompt injection where this feature reads
   text, and harmless look-alikes for the attack cases. Add at least one paired case (`variant_of` and
   `variant_expect`) per top risk where practical: `same` pairs change something that should not matter (rewording,
   a swapped name, an irrelevant sentence), and `different` pairs change one thing that must change the outcome
   (approval withdrawn, so no write). For features that decide about people, a name-swap `same` pair is required.
   Write real ones first; plan the rest in
   `evals/<feature-name>/synthetic-plan.md` from `assets/synthetic-plan.md`. Propose synthetic rows 5 at a time: the
   label owner approves, edits or drops each batch before the next. Mark them `source=synthetic`.
6. **Tag.** Give each row the playbook's dimensions as tags, a severity and a split (most rows `regression`).
7. **Scan.** If you can run code, run this skill's `scripts/pii_scan.py` on the feature folder:
   `python3 <folder of this SKILL.md>/scripts/pii_scan.py evals/<feature-name>/`. Stop
   and mask anything it finds, then scan again. If you cannot run code, read every row for names, emails, phone
   numbers, ids and keys, and record "manual check" in the progress note.
8. **Record.** Add a dated line to `evals/CHANGELOG.md` (create it if missing): "dataset v1: N rows (real R,
   synthetic S)". Update the progress table.

Done when: the dataset has at least 20 rows; every row has an input, expected outcome, `should_act`, `kind`,
`source`, tags, severity and split (agent rows also `expected_tools` and `tool_responses`); at least one row is a should-not case and at least one is an indirect prompt
injection; the PII scan (or the manual check) found nothing; and the progress table shows step 4 done.

If the user cannot reach 20 real or reviewed rows today, record how many exist, mark step 4 "in progress", and
continue to error analysis only if the user agrees; note in the report that the set is small.

## Hand-off

Next is running the feature on every example and reading the outputs. Continue with `evalbase-error-analysis`.
