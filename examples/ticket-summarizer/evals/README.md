# Evals: ticket summarizer

**Start here: open [`ticket-summarizer/report.md`](ticket-summarizer/report.md).** It says what was tested, what
passed, what failed and what was not tested.

| File | What it is |
|---|---|
| `ticket-summarizer/feature-card.md` | What the feature does, who reads it, its top risks and must-never rules |
| `ticket-summarizer/rubric.md` | The 7 rules: what passes, what fails, and who grades each one |
| `ticket-summarizer/dataset/` | The 20 test tickets |
| `ticket-summarizer/failure-log.csv`, `failure-types.md` | Notes on 20 outputs of the first prompt, and the failure types they showed |
| `ticket-summarizer/checks/` | The code checks, each proven on a good and a bad example |
| `ticket-summarizer/judges/` | The two AI judge prompts, and the label sheet for checking them |
| `ticket-summarizer/runs/` | Raw evidence per prompt version: outputs, results rows, run record, printed scores |

Setup: runner `code`, 3 runs per case; regulated overlay off by decision (tickets hold personal data but decide
nothing about a person; data rules applied anyway); label owner not yet assigned, labels proposed by Claude.

## Progress

| Step | Status | Note |
|---|---|---|
| 1 to 3. Set up, understand, find the pattern | done 2026-12-20 | content generation; that playbook is coming soon |
| 4. Gather examples | done 2026-12-20 | 20 synthetic cases (a sample app has no real tickets) |
| 5. Run and read | done 2026-12-20 | 20 outputs of prompt v1 read |
| 6 and 7. Rules and graders | done 2026-12-20 | 5 code checks, 2 judges |
| 8. Check the judges | in progress | 0 human labels; both judges not trusted |
| 9 to 11. Run, report, baseline | done 2026-12-20 | v1 and v2, 3 runs each; v2 is the baseline |

History: 2026-12-20, dataset v1 frozen; prompts v1 and v2 run and scored.
## Rerun

After any prompt, model or ticket format change, from `ticket-summarizer/` (`S` = path to `evalbase-run/scripts`):

```
python $S/score_run.py record --dataset dataset/v1.csv --prompt-version v3 --model "<model>" --out runs/v3/run.json
python checks/checks.py dataset/v1.csv runs/v3/outputs.csv runs/v3/run.json runs/v3/results.csv
python $S/score_run.py score runs/v3/results.csv --baseline runs/v2/results.csv > runs/v3/score.txt
```
