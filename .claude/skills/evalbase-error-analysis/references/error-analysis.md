# Error analysis

Read real outputs, note what went wrong, group the notes into failure types and count them, before writing a single
check. It tells you which evals are worth writing. Teams that skip it write generic evals that catch nothing
specific.

In testing words: it is triaging 50 failed runs and finding that 30 are one broken locator, 12 are bad data and 8
are real bugs, before you decide what to automate.

## Who does it

One person with domain knowledge owns the notes and labels, so the standard stays consistent: for a QA feature a
senior tester, for a bank chatbot someone from the business. The AI tool helps run, sort and summarize; it does not
set the standard.

## The method

1. **Collect outputs.** Run the feature on every dataset row, and three times on each row that can break a
   must-never rule from the feature card, and save the full output to `evals/<feature-name>/outputs/<case_id>.md` (or `.json`; add the run number
   for repeated rows). For agents, save every step and tool call
   (`references/multi-turn-and-agents.md`). Record the feature's version (prompt, model, settings) once at the top of
   the failure log's progress note. Manual runner: the user runs each case and pastes the output; save it the same
   way.
2. **Open notes.** The label owner reads each output and writes a short free note in their own words: what is wrong,
   or "no problem found". No categories yet. The AI may draft a note per output for the owner to correct, but
   every note must be read and confirmed by the owner before the AI suggests any categories, so the human sets the vocabulary.
3. **Note the first failure.** In a multi-step output, later errors are often caused by the first one. Record the
   first thing that went wrong; it counts once. Example: the agent picked the wrong date, so the price, the
   confirmation and the summary are wrong too. That is one failure, not four.
4. **Group into failure types.** Group similar notes into named types with a one-line description of what is
   observed ("adds a guess about the cause", not "hallucinates"). The AI may propose groups from the notes and
   the feature card's playbook items; the owner approves, renames or splits them. One failure per type.
5. **Count.** Count examples per type with `scripts/count_failures.py` (or by counting rows). This gives a ranked
   list of what actually breaks.
6. **Stop when nothing new shows up.** If the last 10 outputs added no new failure type, you have reached
   saturation. If new types are still appearing, say so and suggest more examples in `evalbase-examples`.
7. **Decide per type.**

   | Situation | Decision | What happens |
   |---|---|---|
   | Obvious fix, unlikely to come back (a typo in the prompt, a missing instruction) | `fix now` | Fix it; keep one case as a regression case |
   | Will keep coming back, or is costly when it does | `eval` | Write a rule in step 6 |
   | Rare but severe (safety, money, privacy, a must-never rule) | `must-never` | Write a hard-gate rule even if seen once |
   | Rare and harmless | `watch` | Note it and move on |

8. **Agree the top three** with the label owner: the types that matter most by count and by cost. Record them in
   `failure-types.md`.

## Nothing to run yet

For an idea-stage feature, write failure types from the feature card, the playbooks and domain knowledge. Mark each
one `hypothesized` in `failure-types.md`. They are guesses, useful for a first measurement only. Rerun this step
as soon as real outputs exist, and replace hypothesized types with observed ones.

## Revisit

Repeat error analysis after any big change: a new model, prompt, data source or user group, or a jump in
complaints. New failure types go back into the loop: rules (step 6), graders (step 7), run (step 9).

## Common mistakes

- Writing categories before reading outputs: the types end up generic ("bad answer").
- Counting a cascade as several failures.
- Letting the AI set the vocabulary: its categories sound right and miss what the domain expert would notice.
- Reading only failures: "no problem found" notes are what make the counts meaningful.
