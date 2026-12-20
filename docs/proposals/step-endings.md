# Proposal: a short "done / next" message after each step

Status: **adopted.** The rule is in `shared/ground-rules.md` ("End every step with 3 lines") and is copied into
all six skills by `scripts/sync_skills.py`. The text below is kept as the reasoning; the wording in the ground rules
is the source of truth.

## The problem

Today each skill ends with a *Hand-off* section that tells the AI what to do next, but not what to tell the user. So
the user learns what happened only if the AI decides to say it, and each tool says it differently. The Workbench
solves the same problem with one fixed closing block in `AGENTS.md` ("How every step ends": Done, Found, Next, How).

## The proposal

Add one rule to `shared/ground-rules.md`, so `scripts/sync_skills.py` copies it into all six skills and it is written
once:

> **End every step with three lines,** after the step's done check passes, and nothing more:
>
> - **Done:** what this step produced, in one line, with the numbers the scripts printed.
> - **Open:** the one file worth reading now, and what to look for in it.
> - **Next:** the next step and what it will ask of you. Say "go" to start it.
>
> When a loop applies (a new failure type, an untrusted judge, a must-never failure), Next names the loop instead.

Each skill's *Hand-off* section already holds the content for **Next**, so the skills only need the rule, not six
new blocks of text.

## Where I differ from the Workbench block, and why

- **Three lines, not four parts.** Workbench has Done, Found, Next (up to 3 options) and How. EvalBase is a fixed
  sequence, so there is almost always one right next step. Offering three options would make the user choose when
  there is nothing to choose. "Found" folds into Done, and "How" is the closing "Say go".
- **"Open" instead of "Found".** The goal you set is that users can read and make sense of the files. Pointing at one
  file per step, and what to look for in it, teaches them the four files that matter without a tour.
- **Steps 1 to 3 and 6 to 7 run inside one skill.** I'd still end each step, not each skill, so the user can stop
  after any step. Between questions inside a step, no extra message: the one-question-at-a-time rule already keeps
  the user oriented.
- **Long steps get one progress line.** Steps 4, 5 and 8 can take an hour or more. I'd add a single line after each
  batch, such as "12 of 30 notes done", not a full block. This one is optional; drop it if it feels noisy.

## What it would say, step by step (booking agent)

**Step 1 (`evalbase`)**
- Done: set up `booking-agent`: code runner, outputs from local runs, regulated overlay on, Priya owns the labels.
- Open: `evals/README.md`. The progress table is where you will always find where you are.
- Next: step 2, understand the feature. I will read your code first and ask only what is missing. Say go.

**Step 2 (`evalbase`)**
- Done: wrote the feature card: 3 top risks and 3 must-never rules, all confirmed by you.
- Open: `feature-card.md`, the Must never list. Each line becomes a hard fail later, so cut any that are not.
- Next: step 3, find the pattern: three yes/no questions. Say go.

**Step 3 (`evalbase`)**
- Done: matched chatbot and agent; copied 9 playbook items into the feature card. No agent playbook yet, noted.
- Open: `feature-card.md`, Patterns. These become cases in step 4.
- Next: step 4, gather 20 to 30 real examples. Have the pilot transcripts and support tickets ready. Say go.

**Step 4 (`evalbase-examples`)**
- Done: dataset v1 has 30 rows (real 21, synthetic 9; 10 adversarial, 4 should-not). PII scan found nothing.
- Open: `synthetic-plan.md`, to check the 9 synthetic cases look like real guests.
- Next: step 5, run the agent on every case and read every output with Priya, about an hour. Say go.

**Step 5 (`evalbase-error-analysis`)**
- Done: read 30 outputs; 6 failure types. Top 3 agreed: books-before-readback, nights-off-by-one, asks-again.
- Open: `failure-types.md`. A failure you care about that is not listed will get no rule.
- Next: fix `markdown-in-sms` first (a prompt change), then step 6, write a rule for each type. Say go.

**Step 6 (`evalbase-rules`)**
- Done: rubric has 6 rules (4 must-never), each with a real passing and failing case, agreed by Priya.
- Open: `rubric.md`. Read each Fail if line; changing a rule now is far cheaper than after a run.
- Next: step 7, pick a grader per rule and prove each code check. Nothing needed from you. Say go.

**Step 7 (`evalbase-rules`)**
- Done: 5 code checks, each passed its good and bad self-test; 1 judge (R-05), not trusted yet.
- Open: `rubric.md`, the Grader and Trusted columns.
- Next: step 8, label 20 outputs so R-05's judge can be checked, about 30 minutes. Say go, or skip to step 9 and
  R-05 is reported as unverified.

**Step 8 (`evalbase-judge-check`)**
- Done: R-05 judge v2 scored on 12 test labels: TPR 0.91, TNR 0.86. Verdict: trusted.
- Open: `judges/R-05-labels.csv`, the rows where you and the judge disagreed.
- Next: step 9, run every case 5 times (overlay) and grade each run. Say go.

**Steps 9 to 11 (`evalbase-run`)**
- Done: 30 cases x 5 runs graded. Verdict: not ready, R-02 failed on 2 cases. Saved as the baseline.
- Open: `report.md`, starting with What to fix first and What was not tested.
- Next: fix the date handling, then ask me to rerun; I'll compare with this baseline. Rerun steps are in
  `evals/README.md`.

## If you agree

1. Add the rule above to `shared/ground-rules.md`.
2. Run `python scripts/sync_skills.py` to copy it into the six skills.
3. Add a structure check, or a self-eval case, that each skill's *Hand-off* names a file to open.
