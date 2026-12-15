# Evals

<!-- EvalBase template. Replace every value in angle brackets; delete the example lines when you add your own. -->

How we test our AI features. Every EvalBase skill reads and updates this file.

## Setup

| Item | Value |
|---|---|
| Runner | <code or manual> |
| Outputs come from | <run locally / production logs / saved transcripts / CI artifacts> |
| Regulated overlay | <yes / no / unknown> |
| Label owner | <name: the one person who decides what is good> |
| Reviewer (overlay only) | <name, or "not needed"> |

## Features

| Feature | Folder | Patterns |
|---|---|---|
| <Turns a user story into Playwright test cases> | `evals/<story-to-test-cases>/` | <Test-automation AI> |

## Progress

One row per step and feature. Status is `done`, `in progress`, `skipped (reason)` or `not started`. A step is done
only when its done check passed.

| Feature | Step | Skill | Status | Date | Note |
|---|---|---|---|---|---|
| <story-to-test-cases> | 1. Set up | evalbase | done | <2026-12-15> | |
| <story-to-test-cases> | 2. Understand the feature | evalbase | not started | | |
| <story-to-test-cases> | 3. Find the pattern | evalbase | not started | | |
| <story-to-test-cases> | 4. Gather real examples | evalbase-examples | not started | | |
| <story-to-test-cases> | 5. Run and read | evalbase-error-analysis | not started | | |
| <story-to-test-cases> | 6. Define good and bad | evalbase-rules | not started | | |
| <story-to-test-cases> | 7. Pick graders | evalbase-rules | not started | | |
| <story-to-test-cases> | 8. Check the judges | evalbase-judge-check | not started | | |
| <story-to-test-cases> | 9. Run the evals | evalbase-run | not started | | |
| <story-to-test-cases> | 10. Report | evalbase-run | not started | | |
| <story-to-test-cases> | 11. Save the baseline | evalbase-run | not started | | |

## How to rerun

<Filled at step 11: the exact commands or manual steps, and when to rerun (after any prompt, model or data change).>
