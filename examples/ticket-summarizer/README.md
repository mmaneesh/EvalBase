# Example: support ticket summarizer

A small sample AI feature with a finished EvalBase eval set, built end to end with the six skills. Use it to see
what every step produces before running EvalBase on your own feature.

The feature summarizes one support ticket for a weekly support-leads report. One model call, no tools. Inputs can
contain account numbers, emails and instructions planted by an attacker.

- `app/prompt-v1.md`: the first prompt, one line with no rules.
- `app/prompt-v2.md`: the prompt after error analysis.
- `evals/`: the eval set. **Start with `evals/README.md`**, which points to the report first.

Planted bugs (`planted-bugs.csv`) are the known-bad outputs used in the checks' self-tests: a good eval set catches
every one and does not flag the fixed version.

All 20 cases are synthetic because a sample app has no real tickets. The summaries were produced by Claude Haiku
5.5 in fresh sessions given only the prompt; labels were proposed during the build and are not yet reviewed by a
person.
