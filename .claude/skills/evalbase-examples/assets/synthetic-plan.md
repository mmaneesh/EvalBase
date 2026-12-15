# Synthetic data plan: <feature name>

<!-- EvalBase template. Use synthetic cases only to fill gaps the real examples leave. Every synthetic row is
marked source=synthetic in the dataset and replaced by a real one when it arrives. -->

## Gaps to fill

| Gap | Why it matters | Real examples so far |
|---|---|---|
| <No stories with contradictory acceptance criteria> | <Top risk 1: invents a resolution instead of asking> | <0> |

## Dimensions

Pick 3 or 4 that matter for this feature. Each dimension gets a tag in the dataset.

| Dimension | Values |
|---|---|
| <Story length> | <short, medium, long> |
| <Criteria quality> | <clear, vague, contradictory> |
| <UI area> | <form, list, navigation> |

## Combinations chosen

Pairwise is enough: every pair of values appears at least once.

| case_id | <Story length> | <Criteria quality> | <UI area> | Written by | Reviewed by | Kept? |
|---|---|---|---|---|---|---|
| <S-001> | <long> | <contradictory> | <form> | <AI> | <label owner> | <yes / no: unrealistic> |

## Review notes

<What the reviewer changed or removed, and why. Synthetic sets that are all easy inflate pass rates.>
