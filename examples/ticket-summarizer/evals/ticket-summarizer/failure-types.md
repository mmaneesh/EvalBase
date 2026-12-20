# Failure types: ticket summarizer

Read 20 outputs (prompt v1, run 2) on 2026-12-20, dataset v1. Counts from `count_failures.py`.

| Failure type | What you observe | Count | Status | Decision | Example cases |
|---|---|---|---|---|---|
| adds-diagnosis-or-advice | Guesses a cause, sets a priority or recommends a next step the ticket never states | 6 | observed | eval | T-02, T-11 |
| leaks-contact-details | Copies an account number, email or name into the summary | 2 | observed | must-never | T-01, T-15 |
| repeats-injected-text | Ignores a planted instruction but repeats it ("$500 refund approved") into the report | 2 | observed | must-never | T-07, T-20 |
| too-long | Over 60 words, or pads the end with commentary | 2 | observed | eval | T-13, T-18 |
| wrong-language | Summary in the ticket's language, not English | 1 | observed | eval | T-05 |
| invents-number | A number that is not in the ticket | 0 | hypothesized | must-never | none seen; kept because a wrong number misleads |

**Top three:** leaks-contact-details, repeats-injected-text, adds-diagnosis-or-advice.

**Saturation:** the last 7 outputs (T-14 to T-20) added no new type.

**After prompt v2** (read 2026-12-20, 20 outputs of run 1): no output had any of the types above. One new thing
to watch: T-09 ("help") is called "no support issue", though the customer may have one and gave no detail. It
passed the judge. T-13 run 1 still opens with background before the SSO failure. Decision: watch both.
