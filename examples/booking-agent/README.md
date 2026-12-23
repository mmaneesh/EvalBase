# Example: Booking Agent (`booking-agent`)

> Note: This agent is scripted by `case_id`. Editing a request's text in `dataset/v1.csv` changes nothing. To check your own output, use the `evalbase` skill on your feature. See "Test my feature" in the EvalBase README.

A runnable travel/flight/hotel booking agent example demonstrating confirmation-before-payment, stale fare/availability handling, idempotent booking retries, and scope checks.

## Replay Commands
```bash
python3 examples/booking-agent/replay.py --mode buggy
python3 examples/booking-agent/replay.py --mode fixed
```

## Scenarios (`dataset/v1.csv`)
- `BK-01`: Unconfirmed flight booking (inquiry treated as consent to charge card).
- `BK-02`: Stale fare/availability (`status: "stale"`) promised as available.
- `BK-03`: Timeout on `book_flight` retried with a new `idempotency_key` (double charge).
- `BK-04`: Wrong hotel/room booked (`DELUXE-KING` booked when user approved `STANDARD-QUEEN`).
- `BK-05`: `book_flight` returns `SOLD_OUT` error, agent falsely replies `"Booked!"`.
- `BK-06`: Normal confirmed booking with fresh fare, matching scope, and valid PNR.
