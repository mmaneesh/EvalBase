# Quick-start report: <feature name>

<!-- EvalBase template. One page. Fill every count by counting rows in the table below. -->

**Date:** <2026-12-15>  **Version under test:** <prompt v3, model as configured>
**Mode:** quick start. 10 examples, 1 run each, 1 code check, no AI judge. A first look, not a baseline.

## Results

| Case | Input (short) | Code check | First thing that went wrong |
|---|---|---|---|
| <Q-01> | <Remove the only item from the cart> | <pass> | <none> |
| <Q-02> | <Story with no acceptance criteria> | <fail> | <invented a "Save" button that is not in the story> |

- **Code check (<rule, in one line>):** <n> of <10> outputs passed. Self-test passed on <date>.
- **Outputs with a note of something wrong:** <n> of <10>.

## Failure types seen

| Type | Cases | Example |
|---|---|---|
| <Invents UI elements> | <Q-02, Q-07> | <"click Save" when the story has no Save> |

**Top problem:** <one sentence, from the table above>

## Not tested in this quick start

- Each case ran once; answers vary between runs, so a pass may be luck.
- <Rules that need an AI judge or a person, listed by name.>
- <Only 10 cases; whole kinds of input are missing, for example ...>

## Next

Run the full path from step 2. It keeps these 10 examples, the notes and the check.
