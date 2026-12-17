"""Train and evaluate ONE model on Ninapro DB5: one classifier per person, 6 folds.

Every model goes through the same windows, folds, smoothing and scoring code; only `fit` and
`predict` differ. Example:
    python train.py --model lda --run-name lda_5c --subjects 1-10 --note "real baseline"

Writes runs/<run-name>/run.json (config, metadata, results) and one small json per subject/fold, so
a stopped run can continue with --resume. No raw signal and no model weights are ever written.
"""
import argparse
import copy
import json
import math
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np

import emg_data as D

MODELS = ["majority", "lda", "rf", "cnn", "tinymyo"]


# ================================================================ classic models

class Majority:
    """Floor: always answer the most frequent training class."""
    def __init__(self, args, n_classes):
        pass

    def fit(self, X, y, X_dev, y_dev, seed):
        self.answer = np.bincount(y).argmax()
        return {}

    def predict(self, X):
        return np.full(len(X), self.answer)

    def for_latency(self):
        return self


class FeatureModel:
    """RMS + waveform length -> scaler (train statistics only) -> sklearn classifier."""
    def __init__(self, args, n_classes):
        self.args = args

    def fit(self, X, y, X_dev, y_dev, seed):
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        self.pipe = make_pipeline(StandardScaler(), self.classifier(seed)).fit(D.rms_wl(X), y)
        return {}

    def predict(self, X):
        return self.pipe.predict(D.rms_wl(X))

    def for_latency(self):
        one = copy.deepcopy(self)
        if hasattr(one.pipe[-1], "n_jobs"):
            one.pipe[-1].n_jobs = 1  # starting threads costs more than the work for one window
        return one


class LDA(FeatureModel):
    def classifier(self, seed):
        from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
        return LinearDiscriminantAnalysis(solver="svd")


class RF(FeatureModel):
    def classifier(self, seed):
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(n_estimators=self.args.trees, n_jobs=self.args.n_jobs, random_state=seed)


# ================================================================ neural nets (torch is imported late on purpose)

def build_cnn(args, n_classes):
    """About 35k parameters: 3 conv blocks over time, average over time, one linear layer."""
    from torch import nn

    def block(a, b):
        return [nn.Conv1d(a, b, kernel_size=5, padding=2), nn.BatchNorm1d(b), nn.ReLU()]
    return nn.Sequential(*block(D.N_CHANNELS, 32), nn.MaxPool1d(2), *block(32, 64), nn.MaxPool1d(2), *block(64, 64),
                         nn.AdaptiveAvgPool1d(1), nn.Flatten(), nn.Dropout(args.dropout), nn.Linear(64, n_classes))


def build_tinymyo(args, n_classes):
    """Pretrained TinyMyo encoder + new linear head, fed with windows upsampled to 2 kHz.

    Same as the paper (arXiv 2512.15729v2) or the authors' script db5.py: 20-90 Hz band + 50 Hz
    notch, per-channel z-score, 200 Hz -> 2 kHz (their --resample-2khz), one linear head on
    time-averaged tokens, the whole encoder is trained, AdamW betas (0.9, 0.98), weight decay 0.01,
    batch 32, lr 5e-4 -> 1e-5 cosine with warm-up, layer decay 0.9, label smoothing 0.1,
    drop-path 0.1, patience 7.
    Different from the paper:
      * filters are causal, and z-score statistics come from the training repetitions only
        (theirs: filtfilt, and statistics over the whole recording);
      * one model per person and 5 classes, not one model for 10 people and 53 classes;
      * fewer epochs (free GPU time), and dev macro-F1 picks the epoch instead of dev loss;
      * each window is upsampled on its own, so interpolation cannot see samples after the window.
    Do NOT start from `braindecode/tinymyo-db5`: it was trained on these same people and repetitions.
    """
    import torch
    from braindecode.models import TinyMyo
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    from scipy.signal import resample_poly
    from torch import nn

    if args.input_samples % args.window:
        raise SystemExit("--input-samples must be a multiple of --window")
    net = TinyMyo.from_pretrained(args.model_id, revision=args.model_revision, n_chans=D.N_CHANNELS,
                                  n_outputs=n_classes, n_times=args.input_samples)

    # Do not trust a silent partial load: compare every released tensor with what is in the model.
    released = load_file(hf_hub_download(args.model_id, "model.safetensors", revision=args.model_revision))
    mine = net.state_dict()
    wrong = [k for k, v in released.items() if k not in mine or not torch.equal(v, mine[k].cpu())]
    fresh = [k for k in mine if k not in released]
    if wrong or any(not k.startswith("final_layer") for k in fresh):
        raise SystemExit(f"TinyMyo weights did not load cleanly. Wrong: {wrong[:5]}  Not pretrained: {fresh[:5]}")
    print(f"TinyMyo: {len(released)} pretrained tensors verified, new layers: {fresh}")

    class Upsampled(nn.Module):
        """Upsampling is linear, so it is one fixed matrix of shape (input_samples, window)."""
        def __init__(self):
            super().__init__()
            up = resample_poly(np.eye(args.window), args.input_samples // args.window, 1, axis=0, padtype="line")
            self.register_buffer("up", torch.tensor(up, dtype=torch.float32))
            self.net = net

        def forward(self, x):                # (batch, 16, 40)
            return self.net(x @ self.up.T)   # (batch, 16, 400) -> (batch, n_classes)
    return Upsampled()


def lr_scale(name, args):
    """Layer-wise decay as in the authors' code: blocks near the input learn slower, the rest at full lr."""
    if args.model == "tinymyo" and ".blocks." in name:
        return args.layer_decay ** (8 - int(name.split(".blocks.")[1].split(".")[0]))
    return 1.0


class Net:
    """Training loop shared by the CNN and TinyMyo."""
    template = None  # TinyMyo is downloaded and checked once, then copied for every fold

    def __init__(self, args, n_classes):
        self.args, self.n_classes, self.device = args, n_classes, pick_device()

    def fresh_model(self, seed):
        import torch
        if self.args.model == "cnn":
            torch.manual_seed(seed)
            return build_cnn(self.args, self.n_classes)
        if Net.template is None:
            Net.template = build_tinymyo(self.args, self.n_classes)
        torch.manual_seed(seed)
        model = copy.deepcopy(Net.template)
        model.net.reset_head(self.n_classes)  # a new random head for every fold
        return model

    def tensor(self, X):
        import torch
        return torch.from_numpy(((X - self.mean) / self.std).astype(np.float32))

    def fit(self, X, y, X_dev, y_dev, seed):
        import torch
        a, amp = self.args, self.device == "cuda"
        self.mean = X.mean(axis=(0, 2), keepdims=True)  # per channel, training windows only
        self.std = X.std(axis=(0, 2), keepdims=True) + 1e-8
        self.model = self.fresh_model(seed).to(self.device)
        x, t = self.tensor(X).to(self.device), torch.from_numpy(y).long().to(self.device)
        groups = [{"params": [p], "base": a.lr * lr_scale(n, a)} for n, p in self.model.named_parameters()]
        opt = torch.optim.AdamW(groups, lr=a.lr, betas=tuple(a.betas), weight_decay=a.weight_decay)
        loss_fn = torch.nn.CrossEntropyLoss(label_smoothing=a.label_smoothing)
        scaler = torch.amp.GradScaler(self.device, enabled=amp)
        best_f1, best_epoch, best_state, curve = -1.0, 0, None, []
        for epoch in range(1, a.epochs + 1):
            if epoch <= a.warmup_epochs:
                factor = epoch / (a.warmup_epochs + 1)
            else:  # cosine from lr down to min-lr
                progress = (epoch - a.warmup_epochs - 1) / max(1, a.epochs - a.warmup_epochs - 1)
                factor = a.min_lr / a.lr + (1 - a.min_lr / a.lr) * 0.5 * (1 + math.cos(math.pi * progress))
            for g in opt.param_groups:
                g["lr"] = g["base"] * factor
            self.model.train()
            total = 0.0
            for batch in torch.randperm(len(x), device=self.device).split(a.batch_size):
                if len(batch) < 2:
                    continue  # batch norm cannot work on a single window
                with torch.autocast(self.device, dtype=torch.float16, enabled=amp):
                    loss = loss_fn(self.model(x[batch]), t[batch])
                opt.zero_grad()
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)  # value in the authors' config
                scaler.step(opt)
                scaler.update()
                total += loss.item() * len(batch)
            dev_f1 = D.macro_f1(D.confusion(y_dev, self.predict(X_dev), self.n_classes))
            curve.append([round(total / len(x), 4), round(dev_f1, 4)])
            if dev_f1 > best_f1:  # dev picks the epoch; test is never looked at here
                best_f1, best_epoch = dev_f1, epoch
                best_state = {k: v.detach().clone() for k, v in self.model.state_dict().items()}
            elif epoch - best_epoch >= a.patience:
                break
        self.model.load_state_dict(best_state)
        return {"best_epoch": best_epoch, "epochs_run": epoch, "loss_and_dev_f1_per_epoch": curve}

    def predict(self, X):
        import torch
        self.model.eval()
        out = []
        with torch.no_grad(), torch.autocast(self.device, dtype=torch.float16, enabled=self.device == "cuda"):
            for chunk in self.tensor(X).split(512):
                out.append(self.model(chunk.to(self.device)).argmax(dim=1).cpu())
        return torch.cat(out).numpy()

    def for_latency(self):
        one = copy.copy(self)
        one.device, one.model = "cpu", copy.deepcopy(self.model).to("cpu")
        return one


def pick_device():
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


BUILD = {"majority": Majority, "lda": LDA, "rf": RF, "cnn": Net, "tinymyo": Net}


# ================================================================ evaluation (identical for all models)

def time_one_window(model, X, repeats=100):
    """[median, p95] milliseconds for one window, on CPU: the demo machine has no NVIDIA GPU."""
    model = model.for_latency()
    times = []
    for i in range(repeats + 5):
        x = X[i % len(X)][None]
        t0 = time.perf_counter()
        model.predict(x)
        times.append((time.perf_counter() - t0) * 1000)
    return [round(float(v), 3) for v in np.percentile(times[5:], [50, 95])]  # first 5 = warm-up


def run_fold(args, w, subject, fold, train_reps, dev_rep, test_rep):
    n_classes = len(args.classes)
    seed = args.seed * 1000 + subject * 10 + fold
    train = w.balanced & np.isin(w.rep, train_reps)
    dev, test = w.rep == dev_rep, w.rep == test_rep   # with every rest window, in time order
    y_train = w.y[train]
    if args.shuffle_labels:
        y_train = np.random.default_rng(seed).permutation(y_train)

    t0 = time.perf_counter()
    model = BUILD[args.model](args, n_classes)
    info = model.fit(w.X[train], y_train, w.X[dev & w.balanced], w.y[dev & w.balanced], seed)

    # dev chooses how many votes to use
    pred, scored = model.predict(w.X[dev]), w.balanced[dev]
    dev_score = {}
    for k in sorted(args.smooth):
        voted = D.smooth(pred, w.run[dev], k, n_classes)
        dev_score[k] = D.macro_f1(D.confusion(w.y[dev][scored], voted[scored], n_classes))
    k = max(dev_score, key=dev_score.get)  # on a tie the first wins = the smallest = the fastest

    # test: scored once, nothing is chosen from here on
    raw, scored, truth = model.predict(w.X[test]), w.balanced[test], w.y[test]
    voted = D.smooth(raw, w.run[test], k, n_classes)
    rest = truth == D.REST
    return {
        "subject": subject, "fold": fold, "train_reps": train_reps, "dev_rep": dev_rep, "test_rep": test_rep,
        "n_train": int(train.sum()), "n_dev": int((dev & w.balanced).sum()), "n_test": int(scored.sum()),
        "n_test_rest_all": int(rest.sum()), "eval_fingerprint": D.fingerprint(w, test & w.balanced),
        "smooth_k": k, "dev_f1_by_k": {str(a): round(b, 4) for a, b in dev_score.items()},
        "confusion": D.confusion(truth[scored], raw[scored], n_classes).tolist(),
        "confusion_smoothed": D.confusion(truth[scored], voted[scored], n_classes).tolist(),
        "rest_predicted_as": np.bincount(raw[rest], minlength=n_classes).tolist(),
        "rest_predicted_as_smoothed": np.bincount(voted[rest], minlength=n_classes).tolist(),
        "compute_ms": time_one_window(model, w.X[test]) if fold == 0 else None,
        "seconds": round(time.perf_counter() - t0, 2), **info,
    }


def summarise(args, results):
    """Pool the folds of each person first, then average over people (as the card says)."""
    people = {}
    for s in args.subjects:
        pooled = {name: np.sum([r[name] for r in results if r["subject"] == s], axis=0)
                  for name in ("confusion", "confusion_smoothed", "rest_predicted_as", "rest_predicted_as_smoothed")}
        moved = {name: round(float(1 - pooled[name][D.REST] / pooled[name].sum()), 4)
                 for name in ("rest_predicted_as", "rest_predicted_as_smoothed")}
        people[str(s)] = {
            "macro_f1": round(D.macro_f1(pooled["confusion"]), 4),
            "macro_f1_smoothed": round(D.macro_f1(pooled["confusion_smoothed"]), 4),
            "false_move_raw": moved["rest_predicted_as"], "false_move": moved["rest_predicted_as_smoothed"],
            "confusion": pooled["confusion"].tolist(),
        }

    def column(name):
        return [p[name] for p in people.values()]
    window_ms, step_ms = args.window / D.FS * 1000, args.step / D.FS * 1000
    k = max(r["smooth_k"] for r in results)
    p95 = float(np.median([r["compute_ms"][1] for r in results if r["compute_ms"]]))
    return {
        "macro_f1_mean": round(float(np.mean(column("macro_f1"))), 4),
        "macro_f1_worst": min(column("macro_f1")),
        "macro_f1_smoothed_mean": round(float(np.mean(column("macro_f1_smoothed"))), 4),
        "false_move_raw_mean": round(float(np.mean(column("false_move_raw"))), 4),
        "false_move_mean": round(float(np.mean(column("false_move"))), 4),
        "false_move_worst": max(column("false_move")),
        "latency_ms": {
            "window": window_ms, "smoothing": k // 2 * step_ms, "compute_p95": round(p95, 2),
            "total": round(window_ms + k // 2 * step_ms + p95, 1),
            "how": f"window + {k // 2} step(s) until the new gesture wins the vote (largest k used: {k}) + p95 compute for one window on CPU",
        },
        "per_subject": people,
        "seconds_total": round(sum(r["seconds"] for r in results), 1),
    }


# ================================================================ bookkeeping

def package_versions():
    out = {"python": platform.python_version()}
    for name in ("numpy", "scipy", "scikit-learn", "torch", "braindecode", "huggingface_hub"):
        try:
            out[name] = version(name)
        except PackageNotFoundError:
            pass
    return out


def git_state():
    def git(*cmd):
        return subprocess.run(["git", *cmd], cwd=Path(__file__).parent, capture_output=True, text=True).stdout.strip()
    try:
        return {"commit": git("rev-parse", "HEAD") or "unknown", "code_changed_since_commit": bool(git("status", "--porcelain", "--", "."))}
    except FileNotFoundError:
        return {"commit": "unknown", "code_changed_since_commit": None}


def relevant_config(args):
    """Parameters that can change a result, limited to the ones this model really uses."""
    cfg = dict(vars(args))
    for name in ("overwrite", "resume", "data_dir", "runs_dir", "n_jobs", "note", "run_name"):
        cfg.pop(name)
    net = ["lr", "min_lr", "epochs", "warmup_epochs", "patience", "batch_size", "weight_decay", "betas", "label_smoothing"]
    tiny = ["model_id", "model_revision", "input_samples", "layer_decay"]
    used = {"rf": ["trees"], "cnn": net + ["dropout"], "tinymyo": net + tiny}.get(args.model, [])
    for name in set(net + tiny + ["trees", "dropout"]) - set(used):
        cfg.pop(name)
    if args.model in ("lda", "rf"):
        cfg["features"] = "RMS + waveform length per channel"
    return cfg


def open_run(args, config):
    """Create the run folder, or refuse, or resume. Returns (folder, finished folds)."""
    out = Path(args.runs_dir) / args.run_name
    (out / "folds").mkdir(parents=True, exist_ok=True)
    cfg_file, old = out / "config.json", sorted((out / "folds").glob("*.json"))
    if args.overwrite:
        for f in [*old, cfg_file, out / "run.json"]:
            f.unlink(missing_ok=True)
        old = []
    if cfg_file.exists():
        if not args.resume:
            sys.exit(f"Run '{args.run_name}' already exists in {out}. Pick another --run-name, or add --resume or --overwrite.")
        before, now = json.loads(cfg_file.read_text(encoding="utf-8")), json.loads(json.dumps(config))
        changed = sorted(k for k in {*before, *now} if before.get(k) != now.get(k))
        if changed:
            sys.exit(f"Cannot resume '{args.run_name}': these parameters changed: {', '.join(changed)}")
    cfg_file.write_text(json.dumps(config, indent=1), encoding="utf-8")
    return out, [json.loads(f.read_text(encoding="utf-8")) for f in old]


def print_header(args, config, meta):
    line = "-" * 90
    print("=" * 90 + f"\nRUN   {args.run_name}\nnote  {args.note or '-'}\n{line}")
    for key, value in config.items():
        print(f"  {key:<18} {value}")
    print(f"{line}\n  device             {meta['device']}\n  versions           {meta['versions']}\n  git                {meta['git']}")
    print("=" * 90, flush=True)


def build_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", choices=MODELS, required=True)
    p.add_argument("--run-name", required=True, help="name of the folder under --runs-dir")
    p.add_argument("--note", default="", help="free text stored in run.json: why this run exists")
    p.add_argument("--runs-dir", default="runs")
    p.add_argument("--overwrite", action="store_true", help="delete an earlier run with this name")
    p.add_argument("--resume", action="store_true", help="keep finished folds; refuses if parameters changed")
    D.add_data_args(p)
    g = p.add_argument_group("task and evaluation")
    g.add_argument("--classes", type=D.class_list, default=D.class_list("rest,fist,point,open,pinch"), help="comma separated, rest first")
    g.add_argument("--rest-exercises", type=D.exercise_list, default=["B", "C"], help="exercises that rest windows come from")
    g.add_argument("--folds", type=int, default=6, choices=range(1, 7), help="6 = full rotation over the repetitions")
    g.add_argument("--smooth", type=int, nargs="+", default=[1, 3], metavar="K",
                   help="vote lengths dev may choose from. 5 already breaks the 300 ms limit (200 + 2 x 50 + compute)")
    g.add_argument("--shuffle-labels", action="store_true", help="leak test: shuffle training labels, the score must fall to chance")
    g = p.add_argument_group("random forest")
    g.add_argument("--trees", type=int, default=300)
    g.add_argument("--n-jobs", type=int, default=4, help="CPU cores for the forest (does not change results)")
    g = p.add_argument_group("cnn and tinymyo")
    g.add_argument("--lr", type=float, default=1e-3, help="peak learning rate")
    g.add_argument("--min-lr", type=float, default=1e-5, help="learning rate at the last epoch")
    g.add_argument("--epochs", type=int, default=40, help="maximum; dev picks the best epoch")
    g.add_argument("--warmup-epochs", type=int, default=2)
    g.add_argument("--patience", type=int, default=10, help="stop after this many epochs without a better dev score")
    g.add_argument("--batch-size", type=int, default=64)
    g.add_argument("--weight-decay", type=float, default=0.01)
    g.add_argument("--betas", type=float, nargs=2, default=[0.9, 0.999], metavar=("B1", "B2"), help="AdamW momentum terms")
    g.add_argument("--label-smoothing", type=float, default=0.0)
    g.add_argument("--dropout", type=float, default=0.3, help="cnn only")
    g = p.add_argument_group("tinymyo only")
    g.add_argument("--model-id", default="braindecode/tinymyo-pretrained", help="Hugging Face repository")
    g.add_argument("--model-revision", default="b655ba12aba69af8f4c4f1b7452d3a18ddb3929b", help="exact Hugging Face commit")
    g.add_argument("--input-samples", type=int, default=400,
                   help="window length after upsampling: 400 = 200 ms at 2 kHz, the rate of the pretraining data; 1000 = stretched")
    g.add_argument("--layer-decay", type=float, default=0.9, help="learning rate factor per block, going towards the input")
    return p


def main():
    args = build_parser().parse_args()
    config = relevant_config(args)
    out, results = open_run(args, config)
    meta = {"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "git": git_state(),
            "device": "cpu", "machine": platform.platform(), "versions": package_versions()}
    if args.model in ("cnn", "tinymyo"):
        import torch
        meta["device"] = torch.cuda.get_device_name(0) if pick_device() == "cuda" else "cpu (SLOW: turn the GPU on)"
    print_header(args, config, meta)

    done = {(r["subject"], r["fold"]) for r in results}
    todo = len(args.subjects) * args.folds - len(done)
    if done:
        print(f"resume: {len(done)} fold(s) already finished, {todo} to go")
    t0, finished = time.time(), 0
    for s in args.subjects:
        plan = [f for f in D.folds(args.folds) if (s, f[0]) not in done]
        if not plan:
            continue
        w = D.load_windows(args.data_dir, s, args.classes, args.window, args.step, args.bandpass, args.notch,
                           args.rest_exercises, args.seed)
        counts = np.bincount(w.y[w.balanced], minlength=len(args.classes)).tolist()
        print(f"\nsubject {s}: windows used {dict(zip(args.classes, counts))}; all rest windows: {int((w.y == D.REST).sum())}")
        for fold, train_reps, dev_rep, test_rep in plan:
            r = run_fold(args, w, s, fold, train_reps, dev_rep, test_rep)
            results.append(r)
            tmp = out / "folds" / "unfinished.tmp"  # write, then rename: a kill never leaves half a file
            tmp.write_text(json.dumps(r), encoding="utf-8")
            tmp.replace(out / "folds" / f"s{s:02d}_f{fold}.json")
            finished += 1
            left = (time.time() - t0) / finished * (todo - finished) / 60
            epoch = f"  best epoch {r['best_epoch']}/{r['epochs_run']}" if "best_epoch" in r else ""
            print(f"  fold {fold}  test rep {test_rep}  dev rep {dev_rep}  train {r['n_train']:>5}  macro-F1 {D.macro_f1(r['confusion']):.3f}"
                  f"  votes {r['smooth_k']}{epoch}  {r['seconds']:.1f}s  (about {left:.0f} min left)", flush=True)

    results.sort(key=lambda r: (r["subject"], r["fold"]))
    summary = summarise(args, results)
    meta["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (out / "run.json").write_text(json.dumps({"run_name": args.run_name, "note": args.note, "config": config, "metadata": meta,
                                              "results": summary, "folds": results}, indent=1), encoding="utf-8")
    print("\n" + "-" * 90 + "\nper person, folds pooled:   macro-F1 | false moves at rest (after smoothing)")
    for s, r in summary["per_subject"].items():
        print(f"  subject {s:>2}                   {r['macro_f1']:.3f} | {r['false_move']:.1%}")
    lat = summary["latency_ms"]
    print(f"MEAN macro-F1 {summary['macro_f1_mean']:.3f}   worst person {summary['macro_f1_worst']:.3f}   "
          f"false moves {summary['false_move_mean']:.1%}   latency {lat['total']:.0f} ms")
    print(f"latency = {lat['how']}\nsaved {out / 'run.json'}")


if __name__ == "__main__":
    main()
