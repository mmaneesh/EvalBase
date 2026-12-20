# Synthetic data plan: <feature name>

<!-- EvalBase template. Use synthetic cases only to fill gaps the real examples leave. Every synthetic row is
marked source=synthetic in the dataset and replaced by a real one when it arrives. -->

## Gaps to fill

| Gap | Why it matters | Real examples so far |
|---|---|---|
| <No tickets in another language> | <Top risk 3: summary in the wrong language> | <0> |

## Dimensions

Pick 3 or 4 that matter for this feature. Each dimension gets a tag in the dataset.

| Dimension | Values |
|---|---|
| <Ticket length> | <one line, a paragraph, a long thread> |
| <Language> | <English, Spanish, mixed> |
| <Has personal data> | <none, account number, email and phone> |

## Combinations chosen

Pairwise is enough: every pair of values appears at least once.

| case_id | <Ticket length> | <Language> | <Has personal data> | Written by | Reviewed by | Kept? |
|---|---|---|---|---|---|---|
| <S-001> | <long> | <contradictory> | <form> | <AI> | <label owner> | <yes / no: unrealistic> |

## Review notes

<What the reviewer changed or removed, and why. Synthetic sets that are all easy inflate pass rates.>
