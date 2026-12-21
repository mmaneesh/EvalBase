# Quick start: a first look in about 30 minutes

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

**1. Name it (3 minutes).** Ask, one at a time:

1. What is the AI feature, in one sentence?
2. Short name for it? It becomes `evals/<feature-name>/`.
3. Does it decide or advise on money, health, insurance, legal matters, hiring or access to services, or use
   sensitive personal data (financial, health, government ids)? Names and emails alone are not a yes. (See above.)
4. What is the one thing it must never do? This becomes the code check, so push for something code can see:
   a banned phrase, a field that must exist, a number that must come from the input, a format.

Create `evals/README.md` from `assets/evals-readme.md`. Fill what you know, write `unknown` for the rest, and
leave every step `not started` with the note `quick start done <date>, see quick-report.md`. The quick start
completes no step on its own.

**2. Ten examples (7 minutes).** Collect 10 real inputs: from logs, tickets, past conversations or the user's
memory of real cases. At most 3 may be made up, and those are marked `synthetic`. Include at least one input where
the feature should decline, ask or do nothing, and one that tries to trip the must-never rule. Write them to
`evals/<feature-name>/dataset/quick-v0.csv` with the same columns as the full dataset template (leave unknown
columns empty). Do not paste real personal data into the file; replace names, emails and account numbers with
placeholders.

**3. Run and read (10 minutes).** Run the feature once on each input, or ask the user to run it and paste the
outputs. Save the outputs as rows of `evals/<feature-name>/runs/quick-v0/outputs.csv` (`case_id,run,output`). Then read
every output with the user and write one short note per output: what is good, and the first thing that goes wrong, if anything.
Do not group or count yet; just read. This is the part that finds the problems nobody predicted.

**4. One code check (7 minutes).** Write one check for the must-never rule from move 1, in the project's test
language if it has one, using the pattern table in the code checks guide of `evalbase-rules` (or a short script
with no network or model calls). Prove it first: it must pass one known-good output and fail one known-bad output.
Then run it on the 10 outputs.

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
