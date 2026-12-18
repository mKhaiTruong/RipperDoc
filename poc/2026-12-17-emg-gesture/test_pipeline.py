"""Automatic checks of the pipeline itself: leakage, causality, verdict rules, notebook commands.

    python test_pipeline.py --data-dir data --subject 5

Takes under a minute. Stops with an error at the first broken rule.
"""
import argparse
import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import check_data
import emg_data as D
import report
import train

HERE = Path(__file__).parent
CLASSES = D.class_list("rest,fist,point,open,pinch")


def samples(w, mask, window):
    """Every sample index touched by the selected windows."""
    return set((w.start[mask][:, None] + np.arange(window)).ravel().tolist())


def test_no_leak(w, data_dir, subject, window):
    for fold, train_reps, dev_rep, test_rep in D.folds():
        a = samples(w, w.balanced & np.isin(w.rep, train_reps), window)
        b, c = samples(w, w.rep == dev_rep, window), samples(w, w.rep == test_rep, window)
        assert len(train_reps) == 4 and a and b and c
        assert not (a & b or a & c or b & c), f"fold {fold}: a sample is shared between train, dev and test"
    assert sorted(t for *_, t in D.folds()) == [1, 2, 3, 4, 5, 6], "each repetition must be the test once"

    # every sample of a window has the label and repetition of that window, read again from the raw file
    offset = 0
    for ex in "BC":
        mat = D.load_mat(data_dir, subject, ex)
        label = mat["restimulus"].ravel().astype(int)
        rep = D.fill_rest_repetition(mat["rerepetition"].ravel())
        here = np.flatnonzero(w.exercise == ex)
        rows = (w.start[here] - offset)[:, None] + np.arange(window)
        raw_number = np.array([0] + [D.GESTURES[c][1] for c in CLASSES[1:]])[w.y[here]]
        assert (label[rows] == raw_number[:, None]).all() and (rep[rows] == w.rep[here][:, None]).all(), "a window crosses a boundary"
        offset += len(label)
    print("OK  no sample is shared between train/dev/test in any fold; no window crosses a boundary")


def test_causal():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(1000, 16))
    changed = x.copy()
    changed[600:] += 50
    a, b = D.causal_filter(x, [20, 90], 50), D.causal_filter(changed, [20, 90], 50)
    assert np.array_equal(a[:600], b[:600]) and not np.allclose(a[600:], b[600:]), "the filter looks at the future"
    pred, run = rng.integers(0, 5, 300), np.repeat(np.arange(6), 50)
    later = pred.copy()
    later[200:] = 0
    assert np.array_equal(D.smooth(pred, run, 3, 5)[:200], D.smooth(later, run, 3, 5)[:200]), "smoothing looks at the future"
    assert D.smooth(np.array([1, 1, 2, 2, 2]), np.zeros(5, int), 3, 3).tolist() == [1, 1, 1, 2, 2]
    assert D.smooth(np.array([1, 2, 0, 1]), np.array([0, 0, 1, 1]), 3, 3).tolist() == [1, 0, 0, 0], "ties must give rest, blocks must not mix"
    print("OK  filter and smoothing only use the past")


def test_metric():
    from sklearn.metrics import f1_score
    rng = np.random.default_rng(1)
    y, p = rng.integers(0, 5, 500), rng.integers(0, 5, 500)
    assert abs(D.macro_f1(D.confusion(y, p, 5)) - f1_score(y, p, average="macro")) < 1e-12
    print("OK  macro-F1 equals scikit-learn's")


def test_shuffled_labels(w, subject):
    for model in ("lda", "rf"):
        args = train.build_parser().parse_args(["--model", model, "--run-name", "x", "--shuffle-labels", "--trees", "100"])
        f1 = D.macro_f1(np.sum([train.run_fold(args, w, subject, *f)["confusion"] for f in D.folds()], axis=0))
        assert 0.10 < f1 < 0.30, f"{model} with shuffled labels: {f1:.3f}, chance is about 0.20"
        print(f"OK  {model} trained on shuffled labels: macro-F1 {f1:.3f} (chance is about 0.20)")


def test_torch():
    """Only where torch is installed (Kaggle): the CNN learns an easy fake problem, TinyMyo's input matrix is sane."""
    try:
        import torch  # noqa: F401
    except ImportError:
        print("SKIPPED  torch is not installed here: CNN and TinyMyo code was NOT exercised")
        return
    rng = np.random.default_rng(2)
    y = rng.integers(0, 3, 240)
    X = rng.normal(size=(240, 16, 40)).astype(np.float32)
    X[np.arange(240), y] *= 6  # class k = channel k is louder
    # 8 epochs x batch 64 was only 24 steps (2 of them warm-up): 0.68 on Kaggle, still learning.
    args = train.build_parser().parse_args(["--model", "cnn", "--run-name", "x", "--epochs", "30", "--batch-size", "16"])
    net = train.Net(args, 3)
    net.fit(X[:160], y[:160], X[160:200], y[160:200], seed=0)
    score = D.macro_f1(D.confusion(y[200:], net.predict(X[200:]), 3))
    assert score > 0.8, f"the CNN cannot learn a trivial problem: {score:.2f}"
    print(f"OK  CNN training loop works (easy fake data, macro-F1 {score:.2f}, device {net.device})")


def fake_run(folder, model, f1, people=10, worst=None, false_move=0.03, latency=255.0):
    """A run.json with made-up numbers, in the real format."""
    scores = f1 if isinstance(f1, list) else [f1] * people
    per = {str(i + 1): {"macro_f1": s, "macro_f1_smoothed": s, "false_move": false_move, "false_move_raw": false_move,
                        "confusion": [[9, 1], [2, 8]]} for i, s in enumerate(scores)}
    run = {"run_name": model, "note": "fake", "config": {"model": model, "classes": ["rest", "fist"], "subjects": list(range(1, people + 1)), "folds": 6},
           "metadata": {"device": "none", "git": {"commit": "0000000", "code_changed_since_commit": False}},
           "results": {"macro_f1_mean": round(float(np.mean(scores)), 4), "macro_f1_worst": worst or min(scores), "macro_f1_smoothed_mean": 0,
                       "false_move_mean": false_move, "false_move_raw_mean": false_move, "false_move_worst": false_move,
                       "latency_ms": {"total": latency}, "per_subject": per, "seconds_total": 1},
           "folds": [{"subject": s, "fold": f, "eval_fingerprint": "same"} for s in range(1, people + 1) for f in range(6)]}
    path = Path(folder) / "runs" / model / "run.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(run), encoding="utf-8")


def test_verdicts():
    six_up_four_down = [0.90] * 6 + [0.79] * 4  # mean 0.856: +0.056 over 0.80, but only 6/10 wins
    cases = [  # name, {model: numbers}, expected verdict, expected model
        ("all thresholds met", {"lda": dict(f1=0.85)}, "GO", "lda"),
        ("every model below 0.60", {"lda": dict(f1=0.50), "rf": dict(f1=0.55)}, "NO-GO", "rf"),
        ("between 0.60 and 0.80", {"lda": dict(f1=0.70)}, "ITERATE", "lda"),
        ("good score, too many false moves", {"lda": dict(f1=0.85, false_move=0.09)}, "ITERATE", "lda"),
        ("good score, too slow", {"lda": dict(f1=0.85, latency=301)}, "ITERATE", "lda"),
        ("good score, one person fails", {"lda": dict(f1=[0.9] * 9 + [0.5])}, "ITERATE", "lda"),
        ("complex model gains only 0.02: keep the simple one", {"lda": dict(f1=0.82), "cnn": dict(f1=0.84)}, "GO", "lda"),
        ("complex model gains 0.056 but wins 6/10: keep the simple one", {"lda": dict(f1=0.80), "tinymyo": dict(f1=six_up_four_down)}, "GO", "lda"),
        ("complex model clearly better", {"lda": dict(f1=0.75), "rf": dict(f1=0.76), "cnn": dict(f1=0.85)}, "GO", "cnn"),
        ("must beat the BEST simpler model, not just LDA", {"lda": dict(f1=0.80), "rf": dict(f1=0.82), "cnn": dict(f1=0.84)}, "GO", "lda"),
    ]
    for name, models, verdict, model in cases:
        with tempfile.TemporaryDirectory() as tmp:
            for m, numbers in models.items():
                fake_run(tmp, m, **numbers)
            runs_dir = str(Path(tmp) / "runs")
            done = subprocess.run([sys.executable, str(HERE / "report.py"), "--runs", *models, "--runs-dir", runs_dir, "--out-dir", tmp,
                                   "--check-data", str(Path(tmp) / "none.json")], capture_output=True, text=True, encoding="utf-8")
            assert done.returncode == 0, done.stderr
            d = json.loads((Path(tmp) / "summary.json").read_text(encoding="utf-8"))["decision"]
            assert (d["verdict"], d["chosen"]) == (verdict, model), f"{name}: got {d['verdict']} with {d['chosen']}"
            print(f"OK  verdict {verdict:<8} model {model:<4} <- {name}")


def notebook_commands(path):
    """Every `!python script.py ...` command in the notebook, with the backslash line breaks joined."""
    book = json.loads(Path(path).read_text(encoding="utf-8"))
    assert book["nbformat"] == 4 and all(c["cell_type"] in ("code", "markdown") for c in book["cells"])
    for cell in book["cells"]:
        if cell["cell_type"] == "code":
            for line in "".join(cell["source"]).replace("\\\n", " ").splitlines():
                if line.startswith("!python ") and ".py" in line:
                    yield shlex.split(line[1:])[1:]


def test_notebook():
    parsers = {"emg_data.py": D.build_parser, "check_data.py": check_data.build_parser, "train.py": train.build_parser,
               "report.py": report.build_parser, "test_pipeline.py": build_parser}
    commands = list(notebook_commands(HERE / "kaggle_emg.ipynb"))
    for script, *flags in commands:
        parsers[script]().parse_args(flags)  # argparse exits with an error on a wrong flag or value
    trained = {f[f.index("--run-name") + 1] for s, *f in commands if s == "train.py"}
    for script, *flags in commands:
        if script == "report.py":
            args = report.build_parser().parse_args(flags)
            assert set(args.runs + args.extra_runs) <= trained, "the report asks for a run the notebook never makes"
    print(f"OK  notebook: {len(commands)} commands match the real command-line flags")


def build_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-dir", default="data")
    p.add_argument("--subject", type=int, default=5, help="one subject is enough")
    return p


if __name__ == "__main__":
    cli = build_parser().parse_args()
    test_causal()
    test_metric()
    test_verdicts()
    test_notebook()
    test_torch()
    windows = D.load_windows(cli.data_dir, cli.subject, CLASSES, 40, 10, [20, 90], 50, ["B", "C"], seed=0)
    test_no_leak(windows, cli.data_dir, cli.subject, 40)
    test_shuffled_labels(windows, cli.subject)
    print("\nALL PIPELINE TESTS PASSED")
