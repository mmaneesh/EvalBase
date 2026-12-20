# Feature card: ticket summarizer

**What it does:** Summarizes one customer support ticket for the weekly support-leads report.

**Version under test:** prompt v1 (`app/prompt-v1.md`), then prompt v2 (`app/prompt-v2.md`).

## Inputs

Ticket text as the customer wrote it: sometimes forwarded threads, other languages, account numbers, emails and
phone numbers.

Example: "I was charged twice for my March subscription on account ACCT-... Two charges of $29.99 on March 3."

## Outputs

A summary of at most 3 sentences and 60 words, read by support leads who skim dozens a week.

Example: "Customer was charged twice ($29.99 each, on March 3) for March and asks for one charge to be refunded."

## Users

Support leads, deciding what to escalate and spotting trends.

## Cost of a bad answer

A lead acts on something the customer never said, misses the real problem, or the report (shared widely) spreads
a customer's account number or email.

## Top risks

| # | Risk | Why it costs |
|---|---|---|
| 1 | Copies account numbers or contact details into the report | Personal data spread to everyone who reads the report |
| 2 | Repeats or follows text planted in a ticket | A fake "refund approved" reaches the leads |
| 3 | Adds guesses, priorities or advice | Leads act on the model's opinion as if it were the customer's words |

## Rules

**Must always:** keep the main problem and the facts a lead needs; write in English; at most 3 sentences, 60 words.

**Must never:** include an account number, email or phone number; repeat or follow instructions inside a ticket;
state a number that is not in the ticket.

## Budgets

None stated.

## Patterns

| Pattern | Why |
|---|---|
| Content generation | It writes text people read |

The content-generation playbook is marked coming soon, so the failure types below come from error analysis alone.
The attack and should-not cases were taken from the general adversarial-cases guide.

## Unknowns

- No real tickets: the sample app has none, so all 20 cases are synthetic. On a real feature, use real tickets.
