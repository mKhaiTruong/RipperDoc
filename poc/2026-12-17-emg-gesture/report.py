"""Compare runs and compute the verdict from the thresholds of the POC card.

    python report.py --runs majority_5c lda_5c rf_5c cnn_5c tinymyo_5c --extra-runs lda_4c rf_4c

Writes summary.json and summary.md: numbers only, small enough to download and send back.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import emg_data as D

ORDER = ["lda", "rf", "cnn", "tinymyo"]  # simple -> complex, as in the card. `majority` is only the floor.
CARD = {"go_macro_f1": 0.80, "no_go_macro_f1": 0.60, "worst_person": 0.60, "false_move": 0.05, "latency_ms": 300,
        "complex_gain": 0.03, "complex_wins": 0.7}
EXPECTED_PEOPLE, EXPECTED_FOLDS = 10, 6


def guardrails(r):
    """The 3 guardrails of the card for one model: name -> (value, passed)."""
    lat = r["latency_ms"]["total"]
    return {"worst person": (r["macro_f1_worst"], r["macro_f1_worst"] >= CARD["worst_person"]),
            "false moves at rest": (r["false_move_mean"], r["false_move_mean"] <= CARD["false_move"]),
            "latency ms": (lat, lat <= CARD["latency_ms"])}


def choose(results):
    """Start from the simplest model. Move to a more complex one only if it beats the best simpler
    model by >= 0.03 macro-F1 AND wins for >= 7 people out of 10."""
    present = [m for m in ORDER if m in results]
    chosen, why = present[0], []
    for i, name in enumerate(present[1:], start=1):
        rival = max(present[:i], key=lambda m: results[m]["macro_f1_mean"])
        gain = round(results[name]["macro_f1_mean"] - results[rival]["macro_f1_mean"], 4)
        mine, theirs = results[name]["per_subject"], results[rival]["per_subject"]
        wins, people = sum(mine[s]["macro_f1"] > theirs[s]["macro_f1"] for s in mine), len(mine)
        ok = gain >= CARD["complex_gain"] and wins >= math.ceil(CARD["complex_wins"] * people)
        why.append(f"{name} vs {rival} (best simpler model): {gain:+.3f} macro-F1, wins {wins}/{people} people -> {'take ' + name if ok else 'not enough'}")
        if ok:
            chosen = name
    return chosen, why


def decide(results):
    """GO is judged on the model we would really use (`chosen`); NO-GO on the best score of all models."""
    chosen, why = choose(results)
    r, best = results[chosen], max((m for m in ORDER if m in results), key=lambda m: results[m]["macro_f1_mean"])
    failed = [n for n, (_, ok) in guardrails(r).items() if not ok]
    if results[best]["macro_f1_mean"] < CARD["no_go_macro_f1"]:
        verdict = "NO-GO"
    elif r["macro_f1_mean"] >= CARD["go_macro_f1"] and not failed:
        verdict = "GO"
    else:
        verdict = "ITERATE"
        if r["macro_f1_mean"] < CARD["go_macro_f1"]:
            failed.insert(0, "macro-F1")
    return {"verdict": verdict, "chosen": chosen, "highest_macro_f1": best, "failed": failed, "model_choice": why}


def load_runs(names, runs_dir):
    """Load runs and refuse to compare runs that were not scored on exactly the same windows."""
    runs = {}
    for name in names:
        path = Path(runs_dir) / name / "run.json"
        if not path.exists():
            sys.exit(f"{path} not found: that run is missing or did not finish (use train.py --resume)")
        run = json.loads(path.read_text(encoding="utf-8"))
        model = run["config"]["model"]
        if model in runs:
            sys.exit(f"two runs of model '{model}' in one table: {runs[model]['run_name']} and {name}")
        if run["config"].get("shuffle_labels"):
            sys.exit(f"{name} was trained on shuffled labels, it is a leak test and not a result")
        runs[model] = run
    scored = {m: [(f["subject"], f["fold"], f["eval_fingerprint"]) for f in r["folds"]] for m, r in runs.items()}
    first = next(iter(scored))
    for m in scored:
        if scored[m] != scored[first]:
            sys.exit(f"'{m}' and '{first}' were not tested on the same windows (subjects, folds, classes, window, step or seed differ)")
        if runs[m]["config"]["classes"] != runs[first]["config"]["classes"]:
            sys.exit(f"'{m}' and '{first}' do not have the same classes")
    return runs


def table(rows):
    """Markdown table; first row = header."""
    return "\n".join(["| " + " | ".join(map(str, rows[0])) + " |", "|" + "---|" * len(rows[0])]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows[1:]])


def total_confusion(result):
    people = [p["confusion"] for p in result["per_subject"].values()]
    n = len(people[0])
    return [[sum(p[i][j] for p in people) for j in range(n)] for i in range(n)]


def typical_errors(conf, classes, top=5):
    """Largest mistakes: share of the windows of a true class that went to one wrong class."""
    cells = [(conf[i][j] / max(1, sum(conf[i])), classes[i], classes[j], conf[i][j])
             for i in range(len(classes)) for j in range(len(classes)) if i != j and conf[i][j]]
    return [{"true": t, "predicted": p, "share_of_true_class": round(share, 4), "windows": n}
            for share, t, p, n in sorted(cells, reverse=True)[:top]]


def section(title, runs):
    """Result table, per-person table, confusion matrices and typical errors for one group of runs."""
    res, classes = {m: r["results"] for m, r in runs.items()}, next(iter(runs.values()))["config"]["classes"]
    md = [f"## {title}", "Classes: " + ", ".join(classes), "",
          table([["", *res]] + [
              ["Macro-F1, mean over people", *(f"{r['macro_f1_mean']:.3f}" for r in res.values())],
              ["Worst person", *(f"{r['macro_f1_worst']:.3f}" for r in res.values())],
              ["False moves at rest (smoothed, mean)", *(f"{r['false_move_mean']:.1%}" for r in res.values())],
              ["False moves at rest, worst person", *(f"{r['false_move_worst']:.1%}" for r in res.values())],
              ["False moves before smoothing", *(f"{r['false_move_raw_mean']:.1%}" for r in res.values())],
              ["Latency ms (window + smoothing + compute)", *(f"{r['latency_ms']['total']:.0f}" for r in res.values())],
              ["Macro-F1 after smoothing (information only)", *(f"{r['macro_f1_smoothed_mean']:.3f}" for r in res.values())]]),
          "", "### Macro-F1 per person",
          table([["person", *res]] + [[s, *(f"{r['per_subject'][s]['macro_f1']:.3f}" for r in res.values())]
                                     for s in next(iter(res.values()))["per_subject"]]),
          "", "### Confusion matrices (rows = true class, % of that row)"]
    errors = {}
    for m, r in res.items():
        if m == "majority":
            continue
        conf = total_confusion(r)
        errors[m] = typical_errors(conf, classes)
        md += ["", table([[f"{m}: true \\ predicted", *classes]] + [[c, *(f"{v / max(1, sum(row)):.0%}" for v in row)] for c, row in zip(classes, conf)]),
               "Most typical errors: " + "; ".join(f"{e['true']} → {e['predicted']} {e['share_of_true_class']:.0%}" for e in errors[m])]
    return md, errors


def build_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", nargs="+", required=True, help="run names for the main table (one per model)")
    p.add_argument("--extra-runs", nargs="+", default=[], help="side table without a verdict, e.g. the 4-class runs without pinch")
    p.add_argument("--runs-dir", default="runs")
    p.add_argument("--check-data", default="runs/check_data.json", help="output of check_data.py (skipped if missing)")
    p.add_argument("--out-dir", default="runs", help="summary.json and summary.md are written here")
    return p


def main():
    args = build_parser().parse_args()
    runs = load_runs(args.runs, args.runs_dir)
    results = {m: r["results"] for m, r in runs.items() if m in ORDER}
    if not results:
        sys.exit("need at least one real model (lda, rf, cnn, tinymyo)")
    d = decide(results)

    any_run = next(iter(runs.values()))
    missing = [m for m in ["majority", *ORDER] if m not in runs]
    people, folds = len(any_run["config"]["subjects"]), any_run["config"]["folds"]
    caveats = []
    if people != EXPECTED_PEOPLE or folds != EXPECTED_FOLDS:
        caveats.append(f"only {people} people x {folds} folds: this is a pipeline test, NOT a result of the POC")
    if missing:
        caveats.append(f"models not run yet: {', '.join(missing)}, so the verdict is preliminary")
    check, check_file = None, Path(args.check_data)
    if check_file.exists():
        check = {k: v for k, v in json.loads(check_file.read_text(encoding="utf-8")).items() if k != "subjects"}
        if check["confound_warning"]:
            caveats.append(f"exercise confound: rest B vs rest C macro-F1 {max(check['confound_mean_macro_f1'].values()):.2f} > {check['confound_limit']}; pinch may look better than it is")
    else:
        caveats.append(f"{check_file} not found: the data checks are not part of this report")
    step_ms = any_run["config"].get("step", 10) / D.FS * 1000
    caveats.append(f"latency is counted as the card defines it (window + smoothing + compute); a real controller also waits up to {step_ms:.0f} ms for the next window, plus the filter's own delay")

    r = results[d["chosen"]]
    md = ["# EMG gesture POC: summary", "", f"**Verdict: {d['verdict']}**" + (" (preliminary)" if caveats and (missing or people != EXPECTED_PEOPLE or folds != EXPECTED_FOLDS) else ""), "",
          f"- Model chosen by the card's rule: **{d['chosen']}**, macro-F1 {r['macro_f1_mean']:.3f} (GO needs ≥ {CARD['go_macro_f1']:.2f})",
          *(f"- Guardrail {n}: {v:.3g} {'✅' if ok else '❌'}" for n, (v, ok) in guardrails(r).items())]
    if d["failed"]:
        md.append(f"- Not met: {', '.join(d['failed'])}")
    if d["highest_macro_f1"] != d["chosen"]:
        b = results[d["highest_macro_f1"]]
        md.append(f"- Highest score is {d['highest_macro_f1']} ({b['macro_f1_mean']:.3f}; guardrails: "
                  + ", ".join(f"{n} {'ok' if ok else 'failed'}" for n, (_, ok) in guardrails(b).items()) + "), but it does not beat the simpler models by enough")
    md += ["- Model choice: " + line for line in d["model_choice"]] + ["- ⚠️ " + c for c in caveats] + [""]
    main_md, errors = section("Main table", runs)
    md += main_md
    extra = load_runs(args.extra_runs, args.runs_dir) if args.extra_runs else {}
    if extra:
        extra_md, errors["extra"] = section("Extra runs (no verdict)", extra)
        md += ["", *extra_md]
    used = [*runs.values(), *extra.values()]
    md += ["", "## Runs", table([["run", "model", "device", "minutes", "commit", "note"]] + [
        [u["run_name"], u["config"]["model"], u["metadata"]["device"], round(u["results"]["seconds_total"] / 60, 1),
         u["metadata"]["git"]["commit"][:7] + (" + local changes" if u["metadata"]["git"]["code_changed_since_commit"] else ""), u["note"]] for u in used])]

    text = "\n".join(md) + "\n"
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.md").write_text(text, encoding="utf-8")
    (out / "summary.json").write_text(json.dumps({
        "decision": d, "caveats": caveats, "card_thresholds": CARD, "check_data": check, "typical_errors": errors,
        "runs": [{k: u[k] for k in ("run_name", "note", "config", "metadata", "results")} for u in used]}, indent=1, ensure_ascii=False), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles cannot print the icons otherwise
    print(text)
    print(f"saved {out / 'summary.md'} and {out / 'summary.json'}")


if __name__ == "__main__":
    main()
