"""Check an AI judge against human labels. Standard library only.

Usage:
  python scripts/judge_agreement.py split <labels.csv> [--seed N]
      Fill an empty `split` column: about 15% examples (go into the judge prompt), 40% tuning, the rest test.
      Stratified by human label, so each part has passes and fails. Rows that already have a split are kept.
  python scripts/judge_agreement.py score <labels.csv> [--split test|tuning|all]
      Compare judge_label with human_label on one split (default: test) and print the counts, the true positive
      rate (of outputs the human passed, how many the judge passed), the true negative rate (of outputs the human
      failed, how many the judge failed) and the verdict.

Bars: both rates at least 0.90 is the target; both at least 0.80 is the minimum to use the judge. Below that, or
with fewer than 20 labels in total, or with no human passes or no human fails in the scored split, the judge is
NOT TRUSTED and its rule falls back to human review.

Too few fails: a true negative rate from fewer than 5 human fails in the scored split is a coin flip (one label
moves it by 20 points or more). If the rates would otherwise qualify, the verdict is PROVISIONAL, not TRUSTED, and
says how many human fails the split had. Add labelled fails (from the failure log) and score again; treat a
provisional judge as not trusted until then.

Exit codes: 0 trusted, 1 not trusted or provisional (or rows still missing a label), 2 the command could not run.
"""
import csv
import random
import sys

MIN_LABELS = 20
MIN_FAILS = 5
TARGET, MINIMUM = 0.90, 0.80
LABELS = {"pass", "fail"}
SHARES = (("examples", 0.15), ("tuning", 0.40))


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        missing = {"case_id", "human_label", "split", "judge_label"} - set(fields)
        if missing:
            raise ValueError(f"{path} lacks column(s): {', '.join(sorted(missing))}")
        return fields, list(reader)


def norm(value):
    return (value or "").strip().lower()


def assign_splits(rows, seed=0):
    """Fill empty splits in place, stratified by human label. Returns how many rows were assigned."""
    rng = random.Random(seed)
    assigned = 0
    for label in sorted(LABELS):
        todo = [r for r in rows if norm(r["human_label"]) == label and not norm(r["split"])]
        rng.shuffle(todo)
        n = len(todo)
        cut1 = round(n * SHARES[0][1])
        cut2 = cut1 + round(n * SHARES[1][1])
        for i, r in enumerate(todo):
            r["split"] = "examples" if i < cut1 else "tuning" if i < cut2 else "test"
            assigned += 1
    return assigned


def score(rows, split="test"):
    """Return a dict with counts, rates, problems and the verdict for one split."""
    labelled = [r for r in rows if norm(r["human_label"]) in LABELS]
    scored = [r for r in labelled if split == "all" or norm(r["split"]) == split]
    missing_judge = [r["case_id"] for r in scored if norm(r["judge_label"]) not in LABELS]
    pairs = [(norm(r["human_label"]), norm(r["judge_label"])) for r in scored if norm(r["judge_label"]) in LABELS]
    tp = sum(1 for h, j in pairs if h == "pass" and j == "pass")
    fn = sum(1 for h, j in pairs if h == "pass" and j == "fail")
    tn = sum(1 for h, j in pairs if h == "fail" and j == "fail")
    fp = sum(1 for h, j in pairs if h == "fail" and j == "pass")
    tpr = tp / (tp + fn) if tp + fn else None
    tnr = tn / (tn + fp) if tn + fp else None
    problems = []
    if len(labelled) < MIN_LABELS:
        problems.append(f"only {len(labelled)} human labels in total; at least {MIN_LABELS} are needed")
    if tpr is None:
        problems.append("no human passes in this split, so the true positive rate cannot be measured")
    if tnr is None:
        problems.append("no human fails in this split, so the true negative rate cannot be measured")
    if missing_judge:
        problems.append(f"{len(missing_judge)} row(s) have no judge label yet: {', '.join(missing_judge)}")
    human_fails = tn + fp
    few_fails = tnr is not None and human_fails < MIN_FAILS
    if problems or tpr < MINIMUM or tnr < MINIMUM:
        verdict = "NOT TRUSTED"
    elif few_fails:
        verdict = f"PROVISIONAL ({human_fails} human fail(s), need {MIN_FAILS}; not trusted yet)"
    elif tpr >= TARGET and tnr >= TARGET:
        verdict = "TRUSTED (meets the 0.90 target)"
    else:
        verdict = "TRUSTED (meets the 0.80 minimum, below the 0.90 target)"
    if few_fails:
        problems.append(f"only {human_fails} human fail(s) in this split; at least {MIN_FAILS} are needed before "
                        f"the true negative rate means anything")
    return {"labels": len(labelled), "scored": len(pairs), "tp": tp, "fn": fn, "tn": tn, "fp": fp,
            "human_fails": human_fails, "tpr": tpr, "tnr": tnr, "problems": problems, "verdict": verdict}


def fmt(rate):
    return "n/a" if rate is None else f"{rate:.2f}"


def main(argv):
    args = argv[1:]
    if len(args) < 2 or args[0] not in ("split", "score"):
        print("error: usage: judge_agreement.py split <labels.csv> [--seed N] | score <labels.csv> [--split S]")
        return 2
    cmd, path, opts = args[0], args[1], args[2:]
    try:
        fields, rows = read(path)
        if cmd == "split":
            seed = int(opts[1]) if opts[:1] == ["--seed"] and len(opts) == 2 else 0
            n = assign_splits(rows, seed)
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
            counts = {s: sum(1 for r in rows if norm(r["split"]) == s) for s in ("examples", "tuning", "test")}
            print(f"assigned {n} row(s); examples {counts['examples']}, tuning {counts['tuning']}, "
                  f"test {counts['test']}")
            return 0
        split = opts[1] if opts[:1] == ["--split"] and len(opts) == 2 else "test"
        if split not in ("test", "tuning", "examples", "all"):
            print(f"error: unknown split {split}")
            return 2
        s = score(rows, split)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}")
        return 2
    print(f"human labels: {s['labels']}; scored on split '{split}': {s['scored']}")
    print(f"human pass -> judge pass {s['tp']}, judge fail {s['fn']}")
    print(f"human fail -> judge fail {s['tn']}, judge pass {s['fp']}")
    print(f"true positive rate: {fmt(s['tpr'])}")
    print(f"true negative rate: {fmt(s['tnr'])}")
    for p in s["problems"]:
        print(f"problem: {p}")
    print(f"verdict: {s['verdict']}")
    return 0 if s["verdict"].startswith("TRUSTED") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
