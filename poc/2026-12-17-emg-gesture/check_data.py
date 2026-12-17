"""The 4 checks of the POC card, run before any training.

    python check_data.py --subjects 1-10 --data-dir data

Checks 1-3 must pass, otherwise the exit code is 1 and training must not start.
Check 4 (can a model tell WHICH exercise a rest window comes from?) is a warning, not a failure.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

import emg_data as D
import train

# CyberGlove sensors that bend with each finger (3 joints per finger, 0-based columns)
FINGERS = {"index": [4, 5, 6], "middle": [7, 8, 9], "ring": [11, 12, 13], "little": [15, 16, 17]}


def glove_shape(mat, label):
    """How much each finger bends during a gesture, relative to rest (+ = flexed, - = extended)."""
    lab, glove = mat["restimulus"].ravel(), mat["glove"]
    change = np.median(glove[lab == label], axis=0) - np.median(glove[lab == 0], axis=0)
    return {f: round(float(change[c].mean()), 1) for f, c in FINGERS.items()}


def shape_ok(name, s):
    """Does the glove agree with the picture of this gesture?"""
    others = np.mean([s["middle"], s["ring"], s["little"]])
    return {"open": max(s.values()) < 0,               # every finger extends
            "fist": min(s.values()) > 0,               # every finger flexes
            "point": s["index"] < 0 < others,          # index out, the others in
            "pinch": s["index"] > others}[name]        # index bends towards the thumb more than the others


def check_labels(mats):
    """1. Label numbers match the Ninapro figure: numbering restarts per exercise, and the glove agrees."""
    problems, detail = [], {}
    for ex, mat in mats.items():
        found = np.unique(mat["restimulus"]).tolist()
        if found != list(range(D.N_GESTURES[ex] + 1)):
            problems.append(f"exercise {ex}: labels {found}")
    for name, (ex, label) in D.GESTURES.items():
        shape = glove_shape(mats[ex], label)
        detail[name] = shape
        if not shape_ok(name, shape):
            problems.append(f"{name} = {ex}{label}: glove does not look like it {shape}")
    return problems, detail


def check_timing(mats):
    """2. 200 Hz, six repetitions of every gesture, and sensible durations."""
    problems, detail = [], {}
    for ex, mat in mats.items():
        if int(mat["frequency"].item()) != D.FS:
            problems.append(f"exercise {ex}: frequency {mat['frequency'].item()}")
        for field, reps in (("stimulus", "repetition"), ("restimulus", "rerepetition")):
            lab, rep = mat[field].ravel().astype(int), mat[reps].ravel().astype(int)
            blocks = [(lab[a], rep[a], (b - a) / D.FS) for a, b in zip(*D.block_edges(lab, rep)) if lab[a] > 0]
            expected = {(g, r) for g in range(1, D.N_GESTURES[ex] + 1) for r in range(1, D.N_REPS + 1)}
            if len(blocks) != len(expected) or {b[:2] for b in blocks} != expected:
                problems.append(f"exercise {ex}, {field}: not exactly {D.N_REPS} repetitions of each gesture")
            detail[f"{ex}_{field}_seconds_min_median_max"] = [round(float(v), 2) for v in np.percentile([b[2] for b in blocks], [0, 50, 100])]
        # "about 5 s": the displayed movie. `restimulus` is shorter because it keeps only the real movement.
        median = detail[f"{ex}_stimulus_seconds_min_median_max"][1]
        if not 4 <= median <= 7:
            problems.append(f"exercise {ex}: a displayed gesture lasts {median} s, expected about 5 s")
    return problems, detail


def check_rest(mats):
    """3. Which repetition rest belongs to: rest before gesture rep k has number k; only the tail has 0."""
    problems, detail = [], {}
    for ex in ("B", "C"):
        lab, rep = mats[ex]["restimulus"].ravel().astype(int), mats[ex]["rerepetition"].ravel().astype(int)
        edges = list(zip(*D.block_edges(lab, rep)))
        for i, (a, b) in enumerate(edges[:-1]):
            if lab[a] == 0 and rep[a] != rep[edges[i + 1][0]]:
                problems.append(f"exercise {ex}: rest at sample {a} has rep {rep[a]}, next gesture has rep {rep[edges[i + 1][0]]}")
        if (rep[lab > 0] == 0).any():
            problems.append(f"exercise {ex}: a gesture has repetition 0")
        zero = (lab == 0) & (rep == 0)
        detail[ex] = {"rest_seconds_per_rep": [round(float(((lab == 0) & (rep == r)).sum() / D.FS), 1) for r in range(1, 7)],
                      "tail_seconds_with_rep_0": round(float(zero.sum() / D.FS), 2)}
        if D.fill_rest_repetition(rep).min() < 1:
            problems.append(f"exercise {ex}: some samples still have no repetition")
    return problems, detail


def confound_f1(args, subject):
    """4. Train 'rest of exercise B' against 'rest of exercise C'. 0.5 = cannot tell them apart = good."""
    w = D.load_windows(args.data_dir, subject, D.class_list("rest,fist,point,open,pinch"), args.window, args.step,
                       args.bandpass, args.notch, ["B", "C"], args.seed)
    rng = np.random.default_rng(args.seed * 100 + subject)
    use = np.zeros(len(w.y), bool)
    for rep in range(1, D.N_REPS + 1):
        for ex in "BC":
            pool = np.flatnonzero((w.y == D.REST) & (w.rep == rep) & (w.exercise == ex))
            use[rng.choice(pool, min(args.confound_windows, len(pool)), replace=False)] = True
    y = (w.exercise == "C").astype(int)
    scores = {}
    for name in ("lda", "rf"):
        conf = np.zeros((2, 2), int)
        for fold, train_reps, dev_rep, test_rep in D.folds():
            tr, te = use & np.isin(w.rep, train_reps), use & (w.rep == test_rep)
            model = train.BUILD[name](args, 2)
            model.fit(w.X[tr], y[tr], None, None, seed=args.seed * 1000 + subject * 10 + fold)
            conf += D.confusion(y[te], model.predict(w.X[te]), 2)
        scores[name] = round(D.macro_f1(conf), 4)
    return scores


def build_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    D.add_data_args(p)
    p.add_argument("--confound-windows", type=int, default=100, help="check 4: rest windows per exercise and repetition")
    p.add_argument("--confound-limit", type=float, default=0.70, help="check 4: warn above this macro-F1 (from the card)")
    p.add_argument("--trees", type=int, default=300, help="check 4: random forest size")
    p.add_argument("--n-jobs", type=int, default=4, help="CPU cores for the forest")
    p.add_argument("--out", default="runs/check_data.json", help="where the result is written")
    return p


def main():
    args = build_parser().parse_args()
    report, n_problems, confound = {}, 0, {}
    print("check 1: label numbers are", {k: f"{ex}{n} -> file {D.EXERCISE_FILE[ex]}, restimulus {n}" for k, (ex, n) in D.GESTURES.items()})
    for s in args.subjects:
        mats = {ex: D.load_mat(args.data_dir, s, ex) for ex in "ABC"}
        print(f"\nsubject {s}")
        report[s] = {}
        for title, check in (("1 labels", check_labels), ("2 timing", check_timing), ("3 rest reps", check_rest)):
            problems, detail = check(mats)
            n_problems += len(problems)
            report[s][title] = {"ok": not problems, "problems": problems, "detail": detail}
            print(f"  {title:<12} {'OK' if not problems else 'FAILED'}   {detail if len(args.subjects) == 1 else ''}")
            for line in problems:
                print(f"      {line}")
        confound[s] = confound_f1(args, s)
        print(f"  4 exercise   rest B vs rest C, macro-F1: LDA {confound[s]['lda']:.3f}   RF {confound[s]['rf']:.3f}", flush=True)

    mean = {m: round(float(np.mean([c[m] for c in confound.values()])), 4) for m in ("lda", "rf")}
    warn = max(mean.values()) > args.confound_limit
    print("\n" + "=" * 90)
    print(f"checks 1-3: {'ALL OK' if not n_problems else f'{n_problems} PROBLEM(S), do not train'}")
    print(f"check 4:    mean macro-F1 LDA {mean['lda']:.3f}, RF {mean['rf']:.3f} (0.5 = chance, limit {args.confound_limit})")
    if warn:
        print("            WARNING: models can recognise the EXERCISE, not only the gesture. Pinch is the only class\n"
              "            from exercise C, so its score may be inflated. Also report the 4-class runs without pinch.")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"checks_1_to_3_ok": not n_problems, "confound_warning": warn, "confound_limit": args.confound_limit,
                               "confound_mean_macro_f1": mean, "confound_per_subject": confound, "subjects": report}, indent=1), encoding="utf-8")
    print(f"saved {out}")
    sys.exit(1 if n_problems else 0)


if __name__ == "__main__":
    main()
