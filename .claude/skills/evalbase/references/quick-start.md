# Quick start: a first look

## First check: one output

Start here when `evals/README.md` does not exist, unless the user asks for the full path or needs a release verdict.
Aim for no more than three questions beyond correcting your summary. Use plain words and introduce terms like rubric,
grader, and baseline later when those files exist.

1. **Read the project files.** Say in two or three sentences what you think the feature does, and propose a short
   lowercase hyphenated `<feature-name>` from the project. Wait for the user to correct it.
2. **Get one output and save both files.** Ask for one real output and the input that produced it. Mask personal
   data before saving it. If there is no real output yet, use one made-up input, run it if possible, and mark it
   `synthetic`. Save the input as `Q-01` in `evals/<feature-name>/dataset/quick-v0.csv` and the output in
   `evals/<feature-name>/runs/quick-v0/outputs.csv`.
3. **Regulated check.** Ask question 3 below unless the files clearly answer it. `Yes` or `unknown` means exploration
   only (not for release).
4. **Read before ruling.** Read the output together before proposing a rule. Point to exact words that look wrong, or
   name the most costly thing that could go wrong. Let the user choose what to check.
5. **Run one check or record human review:**
   - If code can see it, write one check (using `agent_checks_template.py` for tool calls, arguments, or approvals, or
     `checks_template.py` otherwise, from `evalbase-rules`) into `evals/<feature-name>/checks/checks.py`, set
     `SAMPLE_CHECKS = False`, prove it passes one known-good output and
     fails one known-bad output, and run from the project folder:
     `python3 evals/<feature-name>/checks/checks.py --quick evals/<feature-name>/dataset/quick-v0.csv evals/<feature-name>/runs/quick-v0/outputs.csv`.
     Do not use `score_run.py` here.
   - If it needs judgment (such as "the test does not assert what the ticket asks for"), record the user's own pass
     or fail with the evidence, labelled `read by <name>`, with no automatic check and no AI judge. Do not present
     a narrower code check as covering the same thing.
6. **Record and report.** Create `evals/README.md` with every step `not started` and a note naming the one next
   action. End with four short lines: the result, the evidence, what this check can't see, and one next action. Then
   always print: `One output checked. This does not tell you how often it happens.` Never say the feature passes or
   is ready. Then offer the 10-example quick start (nine more inputs).

## Ten-example quick start (about 30 minutes)

Use this when the user wants to see EvalBase work before committing a day, or needs a first answer today. It is a
smoke test, not an eval set: 10 examples, one run each, one code check and a one-page report. Everything it writes
is reused by the full path, so nothing is thrown away.

The ground rules still apply: one question at a time, numbers only from a count of rows, ask before anything leaves
the machine.

## What it skips, and says so

- Only 10 examples, one run each. AI answers vary, so a single run can pass by luck. The full path runs each case
  3 times.
- No AI judge. Rules that need reading for meaning are noted, not graded.
- Regulated prototypes: if the user answers yes or unknown to question 3 below, mark the quick start **exploration only
  (not for release)**, use masked or synthetic inputs only, and require the full regulated path from step 1 before any
  release verdict.

## The five moves

Keep a rough clock and tell the user where you are ("move 2 of 5").

**1. Name it (3 minutes).** Skip any question the first check already answered. Otherwise ask, one at a time:

1. What is the AI feature, in one sentence?
2. Short name for it? It becomes `evals/<feature-name>/`.
3. Does it decide or advise on money, health, insurance, legal matters, hiring or access to services, or use
   sensitive personal data (financial, health, government ids)? Names and emails alone are not a yes. (See above.)
4. What is the one thing it must never do? Record this answer as `first guess` (confirmed or replaced after reading
   the 10 outputs). Push for something code can see: a banned phrase, a field that must exist, a number from the
   input, or a format.

Create `evals/README.md` from `assets/evals-readme.md`. Fill what you know, write `unknown` for the rest, and
leave every step `not started` with the note `quick start done <date>, see quick-report.md`. The quick start
completes no step on its own.

**2. Ten examples (7 minutes).** If the first check was done, keep `Q-01` in
`evals/<feature-name>/dataset/quick-v0.csv` and add nine more inputs. Otherwise collect 10 real inputs: from logs,
tickets, past conversations or the user's memory of real cases. At most 3 may be made up, and those are marked
`synthetic`. Include at least one input where the feature should decline, ask or do nothing, and one that tries to
trip the must-never rule. Write them to `evals/<feature-name>/dataset/quick-v0.csv` with the same columns as the
full dataset template (leave unknown columns empty). Do not paste real personal data into the file; replace names,
emails and account numbers with placeholders.

**3. Run and read (10 minutes).** If the first check was done, run only the new inputs and append their rows to
`evals/<feature-name>/runs/quick-v0/outputs.csv`; never overwrite saved outputs. Otherwise run the feature once on
each input, or ask the user to run it and paste the outputs, and save them as rows of
`evals/<feature-name>/runs/quick-v0/outputs.csv` (`case_id,run,output`). Then read every output with the user and
write one short note per output: what is good, and the first thing that goes wrong, if anything. Do not group or
count yet; just read. This is the part that finds the problems nobody predicted. After all 10 outputs are read, ask
one question: keep the `first guess` rule, or replace it with something you just saw?

**4. One code check (7 minutes).** Only after confirming the rule in move 3: if the first check wrote a check in
`evals/<feature-name>/checks/checks.py` and the rule is unchanged, keep it. Otherwise write one check for it in the
project's test language or using the check template in `evalbase-rules` into `evals/<feature-name>/checks/checks.py`
(with `SAMPLE_CHECKS = False`). Prove it first (passes known-good, fails known-bad), then run from the project folder:
`python3 evals/<feature-name>/checks/checks.py --quick evals/<feature-name>/dataset/quick-v0.csv evals/<feature-name>/runs/quick-v0/outputs.csv`.
Do not use `score_run.py` here.

**5. Mini report (3 minutes).** Fill `assets/mini-report.md` and save it as
`evals/<feature-name>/quick-report.md`. Counts come from counting the rows in the report
table, never from memory. Group the notes into two or three rough failure types and name the top one.

## Done when

- `evals/<feature-name>/` holds the 10 inputs, 10 saved outputs, one check that passed its self-test, and the mini
  report.
- The mini report says what it skipped.
- The user has been offered the full path, starting at step 2 with what the quick start already gathered.

## Moving to the full path

The quick-start files are inputs to the full path, not a finished step. Step 2 reuses the feature name and the
must-never rule; step 4 keeps the 10 examples and adds 10 to 20 more; step 5 keeps the notes; step 7 keeps the
check. Mark each step done only when its own done check passes.
