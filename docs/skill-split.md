# Why EvalBase is a starter skill plus step skills

Decided 2026-12-15. The vision stays the same: one guided path from "I have an AI feature" to a first working eval
set in about a day, in any AI tool. The split changes only how that path is packaged. A split is kept only when it
solves a real problem for a builder.

## The problems the split solves

1. **Builders come back to one step, days later.** Eval work is not done in one sitting. People stop to collect
   examples, to label 20 cases for a judge, or after changing a prompt. With one skill, "rerun my evals" or "check
   my judge" has to restart the whole journey or rely on the AI finding its place. A step skill matches that ask
   directly and picks up from the files in `evals/`.
2. **The most common long-term ask is "run it again".** Step 11 tells builders to come back after any prompt,
   model or data change, and the later CI framework builds on exactly that. `evalbase-run` is that entry point.
3. **Each step can be tested on its own.** Trigger and behavior checks (self-eval layers 2 and 3) are cleaner per
   skill: "does `evalbase-judge-check` switch on for 'is my LLM judge any good?'" is a sharper test than one skill
   that must cover everything.
4. **Step skills are useful alone.** Someone who already has a dataset and only wants error analysis, or only
   wants to validate a judge, can use that skill without the full journey.

## What does not change

- **One front door.** `evalbase` is the only skill a newcomer needs to know. It runs the journey in order and hands
  off to each step skill, so the "where do I start?" problem does not come back.
- **The order is enforced.** Every step skill reads `evals/<feature>/` first. It refuses to write rules before the
  failure log is complete, and refuses to report numbers it did not get from the results file.
- **Same ground rules everywhere.** One question at a time, unknown is not no, numbers only from scripts or row
  counts, ask before data leaves the machine. They are written once in `shared/ground-rules.md` and copied into every
  SKILL.md by the sync script, and CI fails if any copy drifts.
- **Each installed skill is self-contained.** Some tools load one skill folder at a time. Shared files (playbooks,
  the overlay, agent and judge references) are written once in `shared/` and copied into each skill that needs them.

## Splits considered and dropped

- **A separate setup skill (steps 1 to 3).** Nobody comes back to "set up" on its own; it always starts the journey.
  It stays inside `evalbase`.
- **Separate report and baseline skills.** Reporting and saving the baseline always follow a run. Splitting them
  adds a hand-off with no new entry point. They stay in `evalbase-run`.

## The cost, and how it is handled

| Cost | Handling |
|---|---|
| Six descriptions that all mention evals can trigger the wrong skill | Step descriptions name their step and say "to start from scratch, use evalbase"; trigger checks test each one, including look-alike prompts |
| Duplicated shared text drifts | Written once in `shared/`, copied by `scripts/sync_skills.py`, checked in CI |
| Hand-offs between skills lose context | State lives in files: `evals/README.md` holds a progress table every skill reads and updates |
| Chat apps without skill loading | `prompts/evalbase-chat.md` stays one paste-in prompt covering all 11 steps |

## The skills

| Skill | Steps | Comes back for |
|---|---|---|
| `evalbase` | 1 to 3, then hands off | Starting out; "where am I?" |
| `evalbase-examples` | 4 | Adding cases, attack cases, growing the dataset |
| `evalbase-error-analysis` | 5 | Reading new outputs after a model, prompt or data change |
| `evalbase-rules` | 6 and 7 | Turning failure types into rules and picking graders |
| `evalbase-judge-check` | 8 | Checking an AI judge against human labels |
| `evalbase-run` | 9 to 11 | Rerunning, reporting, saving a new baseline |
