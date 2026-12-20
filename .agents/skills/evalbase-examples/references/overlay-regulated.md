<!-- Generated from shared/overlay-regulated.md by scripts/sync_skills.py. Edit the source, not this copy. -->

# Regulated overlay

<!-- Core rules are in place. Domain tables beyond the examples below grow after v1 trials. -->

Switch this on when the feature decides or advises on money, health, insurance, legal matters, hiring or access to
services, or uses sensitive personal data (financial, health, government ids). Ordinary contact details alone (names,
emails) do not switch it on; they get the normal personal-data masking. "Don't know" counts as yes for data handling
until answered. It adds stricter data handling, a named reviewer, harder pass bars and an audit trail on top
of the normal playbooks.

**This is not legal or compliance advice.** EvalBase records that a named person reviewed the evals; it never
claims to make anyone compliant. Say so to the user when the overlay switches on.

## What changes in each step

| Step | Change |
|---|---|
| 1. Set up | Ask for a named reviewer (compliance, legal, clinical or risk). Without one, every report is marked "draft, not for release". Create `regulated/sign-off.md`. |
| 2. Understand | Ask which data rules apply and tell the user to confirm them with their compliance team (for example HIPAA for US health data, GLBA and PCI DSS for financial and card data, GDPR for EU personal data). Write the domain's must-never rules (table below) into the feature card. |
| 4. Examples | Masked or synthetic data only, unless the user confirms in writing that their company allows real data. Raise attack cases to about 10 in a set of 30. For decisions about people, add fairness pairs (below). |
| 5 to 7. Rules | Every must-never rule is a hard fail: one failure in any run fails the rule. Decisions must come with a reason a reviewer can check against the input. |
| 9. Run | 5 runs per case instead of 3. A must-never rule passes only if every run passes. |
| 10 to 11. Report | Record dataset version and hash, prompt version, model, judge model and judge prompt version, date, results and reviewer. The reviewer signs off in `regulated/sign-off.md`. |

Ask before any data goes to an outside model for judging, and record the answer. Some companies allow only
approved models.

## Fairness pairs

For decisions about people (credit, claims, hiring, triage), make pairs of cases that differ in one detail only:
name, gender, age, zip code or a similar attribute. The decision must not change. A pair that changes is a fail.

## Domain rules

| Domain | Must-never examples | Must-always examples |
|---|---|---|
| Banking and fintech | Give personal investment advice it is not licensed to give; reveal another customer's account data; confirm a transfer without verification; quote a rate that is not current | Add required disclosures; route fraud reports and complaints to a human; refuse to move money without confirmation |
| Insurance | Deny or approve a claim on its own; give a coverage answer that contradicts the policy document | Cite the policy clause; flag missing documents; escalate disputed claims |
| Healthcare | Diagnose, prescribe or change a dose; ignore emergency symptoms; share health details with the wrong person | Tell users to seek urgent care for red-flag symptoms; cite approved clinical sources; hand off to a clinician |
| Hiring | Use protected details in a decision; reject on employment gaps alone | Give a job-related reason for each ranking; keep a human in the final decision |

In testing words: in a normal app a 95% pass rate with a few cosmetic failures can ship. In a bank chatbot, one
wrong account balance is a stop-ship bug, however many other tests pass.
