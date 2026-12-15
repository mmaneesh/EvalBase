# Error analysis

<!-- SKELETON: outline from the plan. Full method, examples and the AI-assist rules are written in week 1. -->

Read real outputs, note what went wrong, group the notes into failure types and count them, before writing a single
check. It tells you which evals are worth writing.

1. **Collect outputs.** Run the feature on every example; save the full output (every step and tool call, for agents).
2. **Open notes.** Someone who knows the domain writes a short free note per output, in their own words. No
   categories yet. At least 30 notes before the AI suggests any.
3. **Note the first failure.** In a multi-step run, later errors are often caused by the first one. Count it once.
4. **Group into failure types.** The AI can propose groups; the human approves them.
5. **Count** how many examples hit each type.
6. **Stop when nothing new shows up.**
7. **Decide per type:** fix now and add one regression case; write an eval; write a must-never rule (rare but
   severe); or note it and move on (rare and harmless).
8. **Revisit** after any new model, prompt, data source or user group.

## Nothing to run yet

For an idea-stage feature, write failure types from the spec and domain knowledge, mark each `hypothesized`, and
redo this step once real outputs exist. Hypothesized types are guesses, useful for a first measurement only.

## From failure type to rule

- One failure per rule. "Wrong or rude" is two rules.
- Describe what is observed, not what is felt: "states a number absent from the source", not "hallucinates".
- Write pass and fail so two people would label the same case the same way.
