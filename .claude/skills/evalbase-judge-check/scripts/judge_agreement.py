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
import re
import sys

MIN_LABELS = 20
MIN_FAILS = 5
TARGET, MINIMUM = 0.90, 0.80
LABELS = {"pass", "fail"}
SHARES = (("examples", 0.15), ("tuning", 0.40))
NON_HUMAN_LABELER = re.compile(r"(?i)\b(ai|stand[-_ ]?in|synthetic|auto(?:mated)?|llm|model|bot|judge|claude|gpt|gemini)\b")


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
    """Fill empty splits in place, stratified by human label at case_id level. Returns how many rows were assigned."""
    rng = random.Random(seed)
    by_case = {}
    for r in rows:
        cid = norm(r["case_id"])
        by_case.setdefault(cid, []).append(r)
    assigned = 0
    todo_by_label = {label: [] for label in sorted(LABELS)}
    for cid, crows in by_case.items():
        existing = [norm(r["split"]) for r in crows if norm(r["split"])]
        if existing:
            target = existing[0]
            for r in crows:
                if not norm(r["split"]):
                    r["split"] = target
                    assigned += 1
            continue
        labels = [norm(r["human_label"]) for r in crows if norm(r["human_label"]) in LABELS]
        if not labels:
            continue
        primary = "fail" if "fail" in labels else labels[0]
        todo_by_label[primary].append(crows)
    for label in sorted(LABELS):
        todo = todo_by_label[label]
        rng.shuffle(todo)
        n = len(todo)
        cut1 = round(n * SHARES[0][1])
        cut2 = cut1 + round(n * SHARES[1][1])
        for i, crows in enumerate(todo):
            sp = "examples" if i < cut1 else "tuning" if i < cut2 else "test"
            for r in crows:
                if not norm(r["split"]):
                    r["split"] = sp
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
    if split != "test":
        problems.append(f"split '{split}' cannot establish release trust; score the held-out 'test' split")
    seen_outputs = set()
    seen_refs = set()
    dup_outputs = []
    dup_refs = []
    splits_by_case = {}
    rule_ids = set()
    for r in labelled:
        cid = norm(r["case_id"])
        rid = norm(r.get("rule_id"))
        if rid:
            rule_ids.add(rid)
        out_ref = (r.get("output_file") or "").strip()
        out_key = (cid, out_ref)
        if out_key in seen_outputs:
            dup_outputs.append(r["case_id"])
        seen_outputs.add(out_key)
        if out_ref:
            if out_ref in seen_refs:
                dup_refs.append(out_ref)
            seen_refs.add(out_ref)
        sp = norm(r["split"])
        if sp:
            splits_by_case.setdefault(cid, set()).add(sp)
    leaked_cases = sorted(cid for cid, sps in splits_by_case.items() if len(sps) > 1)
    if len(rule_ids) > 1:
        problems.append(f"labels mix multiple rules ({', '.join(sorted(rule_ids))}); calibrate one rule at a time")
    if dup_outputs:
        problems.append(f"duplicate evaluated output(s) for case_id: {', '.join(sorted(set(dup_outputs)))}")
    if dup_refs:
        problems.append(f"duplicate output_file reference(s): {', '.join(sorted(set(dup_refs)))}")
    if leaked_cases:
        problems.append(f"case(s) appear in multiple splits (split leakage): {', '.join(leaked_cases)}")
    non_human = sorted({(r.get("labeler") or "").strip() for r in labelled
                        if NON_HUMAN_LABELER.search(r.get("labeler") or "")})
    missing_labeler = [r["case_id"] for r in labelled if not (r.get("labeler") or "").strip()]
    human_labelled = [r for r in labelled if (r.get("labeler") or "").strip()
                      and not NON_HUMAN_LABELER.search(r.get("labeler") or "")]
    if len(human_labelled) < MIN_LABELS:
        problems.append(f"only {len(human_labelled)} independent human labels in total; at least {MIN_LABELS} are needed")
    if tpr is None:
        problems.append("no human passes in this split, so the true positive rate cannot be measured")
    if tnr is None:
        problems.append("no human fails in this split, so the true negative rate cannot be measured")
    if missing_judge:
        problems.append(f"{len(missing_judge)} row(s) have no judge label yet: {', '.join(missing_judge)}")
    if missing_labeler:
        problems.append(f"{len(missing_labeler)} row(s) have no labeler recorded (independent human labeler required)")
    if non_human:
        problems.append(f"non-human or stand-in labeler(s) cannot establish release trust: {', '.join(non_human)}")
    by_case = {}
    for r in scored:
        if norm(r["judge_label"]) in LABELS:
            by_case.setdefault(norm(r["case_id"]), []).append(r)
    pass_rates, fail_rates = [], []
    for crows in by_case.values():
        p_rows = [r for r in crows if norm(r["human_label"]) == "pass"]
        f_rows = [r for r in crows if norm(r["human_label"]) == "fail"]
        if p_rows:
            pass_rates.append(sum(1 for r in p_rows if norm(r["judge_label"]) == "pass") / len(p_rows))
        if f_rows:
            fail_rates.append(sum(1 for r in f_rows if norm(r["judge_label"]) == "fail") / len(f_rows))
    case_tpr = sum(pass_rates) / len(pass_rates) if pass_rates else None
    case_tnr = sum(fail_rates) / len(fail_rates) if fail_rates else None
    fail_rows = [r for r in scored if norm(r["human_label"]) == "fail" and norm(r["judge_label"]) in LABELS]
    fail_cases = {norm(r["case_id"]) for r in fail_rows}
    fail_refs = {(r.get("output_file") or "").strip() or norm(r["case_id"]) for r in fail_rows}
    human_fails = min(len(fail_cases), len(fail_refs))
    few_fails = tnr is not None and human_fails < MIN_FAILS
    eff_tpr = min(tpr, case_tpr) if (tpr is not None and case_tpr is not None) else None
    eff_tnr = min(tnr, case_tnr) if (tnr is not None and case_tnr is not None) else None
    if case_tpr is not None and case_tpr < MINIMUM:
        problems.append(f"case-level true positive rate {case_tpr:.2f} is below {MINIMUM:.2f} (per-output {tpr:.2f})")
    if case_tnr is not None and case_tnr < MINIMUM:
        problems.append(f"case-level true negative rate {case_tnr:.2f} is below {MINIMUM:.2f} (per-output {tnr:.2f})")
    if problems or eff_tpr < MINIMUM or eff_tnr < MINIMUM:
        verdict = "NOT TRUSTED"
    elif few_fails:
        verdict = f"PROVISIONAL ({human_fails} human fail(s) (distinct cases), need {MIN_FAILS}; not trusted yet)"
    elif eff_tpr >= TARGET and eff_tnr >= TARGET:
        verdict = "TRUSTED (meets the 0.90 target)"
    else:
        verdict = "TRUSTED (meets the 0.80 minimum, below the 0.90 target)"
    if few_fails:
        problems.append(f"only {human_fails} human fail(s) (distinct failing cases) in this split; at least {MIN_FAILS} are needed before "
                        f"the true negative rate means anything")
    return {"labels": len(labelled), "scored": len(pairs), "tp": tp, "fn": fn, "tn": tn, "fp": fp,
            "human_fails": human_fails, "tpr": tpr, "tnr": tnr,
            "case_tpr": case_tpr, "case_tnr": case_tnr, "cases_scored": len(by_case),
            "problems": problems, "verdict": verdict}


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
    print(f"true positive rate: {fmt(s['case_tpr'])} per-case ({fmt(s['tpr'])} per-output)")
    print(f"true negative rate: {fmt(s['case_tnr'])} per-case ({fmt(s['tnr'])} per-output)")
    for p in s["problems"]:
        print(f"problem: {p}")
    print(f"verdict: {s['verdict']}")
    return 0 if s["verdict"].startswith("TRUSTED") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
