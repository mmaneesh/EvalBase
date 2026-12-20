# Cost and latency

Measure them in the same run as quality, because a prompt that fixes quality can double the cost.

- Record per case and run: time from request to answer, input and output tokens, and money if the tool shows it.
  Add them as `detail` on a `rule` row (for example `R-cost`), or keep a separate `timing.csv` with
  `case_id,run,seconds,input_tokens,output_tokens`.
- Report the median and the slowest case, not the average: one slow case is what a user remembers.
- A budget in the feature card becomes a rule: "at most 8 seconds per answer" passes or fails per output like any
  other rule.
- For agents, count tool calls and steps per case too; a loop shows up there first.
- If the tool shows none of this, say "not measured" in the report and why.
