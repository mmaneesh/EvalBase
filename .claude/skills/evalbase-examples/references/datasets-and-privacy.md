# Datasets and privacy

The dataset is the eval's foundation. Start from real examples, add synthetic ones only to fill named gaps, version
every change, and keep private data out by default.

## Where real examples come from

Ask about each source, one at a time, and take what exists:

- Production logs or traces of the feature, if it is live.
- Support tickets, complaints and bug reports that mention it.
- The builder's own manual tries while building it.
- Existing test cases, specs, acceptance criteria and past defects.
- Trial findings and demo sessions.

Real beats clever. Twenty plain, real inputs find more than fifty invented ones.

## The mix

Size the set from the feature card, not from a fixed number, and show the math in one line:

| For each | Add at least |
|---|---|
| must-never rule | 2 attack cases (`adversarial-cases.md`) and 1 harmless look-alike; 3 attack cases with the regulated overlay or a high-severity risk |
| top risk | 3 cases |
| edge item copied from the playbook | 1 case |
| action the feature takes (book, send, pay, delete) | 1 should-not case |
| the rest | normal cases, real ones first (at least 5) |

A risk that restates a must-never rule shares its rows, and an action is a tool call that changes something (not a
lookup). Floors: at least 20 rows, and at least 1 indirect prompt injection wherever the feature reads text. Example, a
ticket summarizer: 2 must-never x 3 + 3 risks x 3 + 4 edge + 5 normal = 24. A booking agent under the overlay: 3
must-never x 4 + 3 risks x 3 + 5 edge + 3 should-not + 5 normal = 34. The user may change a number with a reason;
write the reason next to the math. Adjust again once error analysis shows where the real risk is.

Every set also needs **should-not cases**: inputs where the right behaviour is to not act, to decline, or to ask.
Example: "what is your refund policy?" must not start a refund. A set with only should-act cases rewards a feature
that always acts.

Balance near-duplicates that need different answers (two similar stories, one with a UI change and one without).

Optional paired-case columns: `variant_of` (the `case_id` of the source row) and `variant_expect` (`same` or
`different`). A `same` pair changes only something that should not matter (rewording, a swapped name, an extra
detail); a `different` pair changes one thing that must flip the outcome (such as withdrawing approval).

## When to write a reference answer

A reference answer is optional, and has no column of its own: write it at the end of `expected_outcome`, after
`Reference:`. Fill it in when one correct answer exists: extraction (the fields), classification (the label), fixed
lookups (a price, a date). A code check can then compare the output with it. Leave it out when many answers are good
(summaries, chat, generated text) and rely on the rest of `expected_outcome`, which describes what a good output
does, so a good answer worded differently is not marked wrong.

## Synthetic cases, done properly

Use them only for gaps the real examples leave, and plan them in `assets/synthetic-plan.md`:

1. Pick 3 or 4 dimensions that matter (for example input length, language, how clear the request is).
2. List combinations; pairwise coverage is enough.
3. Write a realistic input for each, in a real user's words.
4. Propose them 5 at a time. The label owner approves, edits or drops each batch, removing the unrealistic ones,
   before you write the next batch. Synthetic sets that are all easy inflate pass
   rates.
5. Mark every one `source=synthetic`; replace them with real examples as they arrive.

Do not ask an AI for "20 test inputs": it gives bland, samey cases.

## Dataset columns

`assets/dataset.csv` for single-turn cases, `assets/dataset.jsonl` for conversations and agent tasks (one JSON
object per line, with the same fields plus `turns`).

| Column | Holds |
|---|---|
| `case_id` | Stable id, never reused: `C-001`, `C-002` |
| `input` | The input exactly as the feature receives it (masked) |
| `context` | Anything else the feature sees: documents, page, user profile, starting state |
| `expected_tools` | Agent features only, otherwise empty: the ordered tool calls a good run makes |
| `tool_responses` | Agent features only, otherwise empty: stubbed tool returns, so the case replays the same way |
| `expected_outcome` | What a good output does, in plain words; a reference answer only when one exists |
| `should_act` | `yes`, or `no` for should-not cases |
| `kind` | `normal`, `edge` or `adversarial` |
| `source` | `real` or `synthetic` |
| `origin` | Where it came from (ticket id, log date, trial), masked |
| `tags` | The playbook's dimensions, `name:value`, separated by `;` |
| `rules` | Rule ids from the rubric; empty until step 6 |
| `severity` | `critical`, `high`, `medium` or `low`: what a failure on this case would cost |
| `split` | `regression`, `capability` or `holdout` (below) |

## Splits

- **regression**: cases that should pass today and must keep passing. Most of a first set.
- **capability**: harder cases the feature cannot handle yet. Expected to start low; a case that passes reliably
  moves to regression.
- **holdout**: a few cases nobody tunes the feature against, checked now and then to catch overfitting.

Judge labels have their own examples, tuning and test split (`evalbase-judge-check`); never tune the feature on
them.

## Versioning

- The dataset lives in the project as `evals/<feature-name>/dataset/v1.csv`, tracked by version control.
- Every change gets a dated line in `evals/CHANGELOG.md`: what changed and why.
- Never edit an expected outcome to make a failing case pass. If the product truly changed, update the case, note
  it in the changelog, and keep the old version.
- Retire cases into `dataset/archive/` instead of deleting them.
- Every run records the dataset version and the SHA-256 hash of the file, so two reports can be checked for the
  same data.

## Private data and secrets

- **Mask by default.** Replace real names, emails, phone numbers, account and card numbers with realistic fakes
  that keep the shape: "Jane Doe", `jane@example.com`, test card `4111 1111 1111 1111`, phone `555-0100`.
- **Scan before saving.** If you can run code, run the skill's `scripts/pii_scan.py` on
  `evals/<feature-name>/` and stop on any finding. It exits 1 and prints each match, masked. If you cannot, read each row for names, emails, phone numbers, ids and keys before saving,
  and say that the check was manual.
- **Never paste secrets** (passwords, API keys, tokens) into inputs, datasets or reports.
- **Ask before sending real data to an outside model**, and record the answer in `evals/README.md`.
- With the regulated overlay: masked or synthetic data only, unless the user confirms in writing that real data is
  allowed.
