"""Ninapro DB5 data: download, load, causal filter, windows, folds.

Run it to download (a file that is already complete is never fetched again):
    python emg_data.py --subjects 1-10 --data-dir data

Facts checked on the real files (see check_data.py):
  * one .mat per exercise. E1/E2/E3 in the FILE NAME = exercise A/B/C in the Ninapro figure.
    Do not use the `exercise` field: it is numbered differently (E2 holds 1, E3 holds 2).
  * `restimulus` restarts at 1 in every file, so B6 is label 6 in E2 and C15 is label 15 in E3.
  * a rest block carries the repetition number of the gesture that FOLLOWS it. Only the short
    tail at the end of a file has repetition 0.
"""
import argparse
import hashlib
import io
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

BASE_URL = "https://ninapro.hevs.ch/files/DB5_Preproc/"
FS = 200          # Hz
N_CHANNELS = 16   # two Myo armbands, 8 electrodes each
N_REPS = 6
EXERCISE_FILE = {"A": "E1", "B": "E2", "C": "E3"}
N_GESTURES = {"A": 12, "B": 17, "C": 23}

# our class name -> (exercise, label in `restimulus`)
GESTURES = {"open": ("B", 5), "fist": ("B", 6), "point": ("B", 7), "pinch": ("C", 15)}
REST = 0  # rest is always class index 0


# ---------------------------------------------------------------- download

def download_subject(subject, data_dir):
    """Fetch s<N>.zip once. Skips a complete file, resumes a partial one, stops on any error."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    target, part = data_dir / f"s{subject}.zip", data_dir / f"s{subject}.zip.part"
    if target.exists():
        print(f"s{subject}.zip  already here ({target.stat().st_size / 1e6:.1f} MB), skipped", flush=True)
        return target
    done = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "python-urllib", "Range": f"bytes={done}-"}
    request = urllib.request.Request(BASE_URL + target.name, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status == 206:  # server honours resume: "bytes 100-999/1000"
            total = int(response.headers["Content-Range"].split("/")[1])
        else:
            total, done = int(response.headers["Content-Length"]), 0
        with open(part, "ab" if done else "wb") as out:
            while chunk := response.read(1 << 18):
                out.write(chunk)
    size = part.stat().st_size
    if size != total:
        raise IOError(f"s{subject}.zip: got {size} of {total} bytes. Run the same command again to resume.")
    with zipfile.ZipFile(part) as archive:
        if archive.testzip() is not None:
            raise IOError(f"s{subject}.zip is corrupt: delete {part} and retry.")
    part.rename(target)
    print(f"s{subject}.zip  downloaded ({size / 1e6:.1f} MB)", flush=True)
    return target


# ---------------------------------------------------------------- load + filter

def load_mat(data_dir, subject, exercise):
    """Raw content of one exercise file, read straight from the zip."""
    from scipy.io import loadmat
    path = Path(data_dir) / f"s{subject}.zip"
    if not path.exists():
        raise SystemExit(f"{path} is missing. Run: python emg_data.py --subjects {subject} --data-dir {data_dir}")
    with zipfile.ZipFile(path) as archive:
        name = next(n for n in archive.namelist() if f"_{EXERCISE_FILE[exercise]}_" in n and n.endswith(".mat"))
        return loadmat(io.BytesIO(archive.read(name)))


def causal_filter(emg, bandpass, notch):
    """Butterworth band-pass (order 4) then a 50 Hz notch, both forward only.

    sosfilt/lfilter use past samples only. filtfilt (used by the TinyMyo authors) would also look
    at future samples, which a real-time controller does not have.
    """
    from scipy.signal import butter, iirnotch, lfilter, sosfilt
    out = np.asarray(emg, dtype=np.float64)
    out = sosfilt(butter(4, bandpass, btype="bandpass", fs=FS, output="sos"), out, axis=0)
    if notch:
        b, a = iirnotch(notch, Q=30, fs=FS)
        out = lfilter(b, a, out, axis=0)
    return out.astype(np.float32)


def fill_rest_repetition(rep):
    """Repetition 0 (the tail of a file) takes the repetition of the block just before it."""
    rep = rep.astype(int)
    last_known = np.maximum.accumulate(np.where(rep > 0, np.arange(len(rep)), 0))
    return rep[last_known]


# ---------------------------------------------------------------- windows

@dataclass
class Windows:
    """One subject. Every array has one entry per window, in time order."""
    X: np.ndarray         # (n, channels, samples), filtered, NOT scaled (scaling is fitted per fold)
    y: np.ndarray         # class index, 0 = rest
    rep: np.ndarray       # repetition 1..6
    exercise: np.ndarray  # "B" or "C"
    run: np.ndarray       # id of the uninterrupted block (one gesture or one rest) it comes from
    start: np.ndarray     # first sample; each exercise gets its own offset, so it is unique per subject
    balanced: np.ndarray  # True = used for training and for macro-F1 (rest is subsampled)


def block_edges(label, rep):
    """Start/end of every stretch where both the label and the repetition stay the same."""
    cuts = np.flatnonzero((np.diff(label) != 0) | (np.diff(rep) != 0)) + 1
    return np.r_[0, cuts], np.r_[cuts, len(label)]


def load_windows(data_dir, subject, classes, window, step, bandpass, notch, rest_exercises, seed):
    """All windows of the chosen gestures plus ALL rest windows of `rest_exercises`."""
    wanted = {GESTURES[c]: i for i, c in enumerate(classes) if c != "rest"}
    wanted |= {(ex, 0): REST for ex in rest_exercises}
    X, y, reps, exs, runs, starts = [], [], [], [], [], []
    offset = run_id = 0
    for ex in sorted({ex for ex, _ in wanted}):
        mat = load_mat(data_dir, subject, ex)
        emg = causal_filter(mat["emg"], bandpass, notch)
        label = mat["restimulus"].ravel().astype(int)
        rep = fill_rest_repetition(mat["rerepetition"].ravel())
        for a, b in zip(*block_edges(label, rep)):
            if (ex, label[a]) not in wanted:
                continue
            run_id += 1
            # windows stay inside [a, b): they never cross a gesture or repetition boundary
            for s in range(a, b - window + 1, step):
                X.append(emg[s:s + window].T)
                y.append(wanted[ex, label[a]])
                reps.append(rep[a])
                exs.append(ex)
                runs.append(run_id)
                starts.append(offset + s)
        offset += len(label)
    w = Windows(np.stack(X), np.array(y), np.array(reps), np.array(exs), np.array(runs), np.array(starts), None)
    w.balanced = balance_rest(w, rest_exercises, seed=seed * 100 + subject)
    return w


def balance_rest(w, rest_exercises, seed):
    """Keep all gesture windows; keep as many rest windows as an average gesture has.

    Done per repetition, and split evenly over the rest exercises. The seed does not depend on the
    model, so every model is trained and scored on exactly the same windows.
    """
    rng = np.random.default_rng(seed)
    gesture = w.y != REST
    keep, n_gestures = gesture.copy(), len(np.unique(w.y[gesture]))
    for rep in range(1, N_REPS + 1):
        per_exercise = round((gesture & (w.rep == rep)).sum() / n_gestures / len(rest_exercises))
        for ex in rest_exercises:
            pool = np.flatnonzero(~gesture & (w.rep == rep) & (w.exercise == ex))
            keep[rng.choice(pool, min(per_exercise, len(pool)), replace=False)] = True
    return keep


def folds(n_folds=N_REPS):
    """Rotate over repetitions: 1 test, the next one dev, the other 4 train."""
    for i in range(n_folds):
        test, dev = i + 1, (i + 1) % N_REPS + 1
        yield i, [r for r in range(1, N_REPS + 1) if r not in (test, dev)], dev, test


def fingerprint(w, mask):
    """Short hash of which windows were scored. report.py refuses to compare runs that differ."""
    return hashlib.sha1(np.c_[w.start[mask], w.y[mask]].astype(np.int64).tobytes()).hexdigest()[:12]


# ---------------------------------------------------------------- features, smoothing, metric

def rms_wl(X):
    """RMS (how strong) and waveform length (how wiggly) of each channel: 16 x 2 = 32 numbers."""
    rms = np.sqrt((X ** 2).mean(axis=2))
    wl = np.abs(np.diff(X, axis=2)).sum(axis=2)
    return np.concatenate([rms, wl], axis=1)


def smooth(pred, run, k, n_classes):
    """Majority vote over the last k predictions (past only). No strict majority -> rest (safe).

    The vote restarts at each block, because windows that cross a boundary do not exist here.
    """
    idx, votes = np.arange(len(pred)), np.zeros((len(pred), n_classes), int)
    for back in range(k):
        here = idx[back:]
        here = here[run[here - back] == run[here]]
        votes[here, pred[here - back]] += 1
    return np.where(votes.max(axis=1) * 2 > votes.sum(axis=1), votes.argmax(axis=1), REST)


def confusion(y_true, y_pred, n_classes):
    """Rows = true class, columns = predicted class."""
    return np.bincount(y_true * n_classes + y_pred, minlength=n_classes ** 2).reshape(n_classes, n_classes)


def macro_f1(conf):
    """Mean F1 over classes. Works on a confusion matrix, so folds can be pooled by adding."""
    conf = np.asarray(conf, float)
    total = conf.sum(axis=0) + conf.sum(axis=1)
    return float(np.mean(np.divide(2 * np.diag(conf), total, out=np.zeros(len(conf)), where=total > 0)))


# ---------------------------------------------------------------- shared command-line flags

def subject_list(text):
    """'1-10' or '1,4,5' -> list of ints"""
    out = []
    for piece in text.split(","):
        lo, _, hi = piece.partition("-")
        out += range(int(lo), int(hi or lo) + 1)
    if not out or min(out) < 1 or max(out) > 10:
        raise argparse.ArgumentTypeError("subjects must be within 1-10")
    return sorted(set(out))


def class_list(text):
    names = text.split(",")
    if names[0] != "rest" or len(names) < 3 or not set(names[1:]) <= set(GESTURES) or len(set(names)) != len(names):
        raise argparse.ArgumentTypeError(f"start with 'rest', then at least 2 of {', '.join(GESTURES)}")
    return names


def exercise_list(text):
    names = text.split(",")
    if not set(names) <= {"B", "C"}:
        raise argparse.ArgumentTypeError("use B, C or B,C")
    return sorted(set(names))


def add_data_args(p):
    g = p.add_argument_group("data")
    g.add_argument("--data-dir", default="data", help="folder with s1.zip ... s10.zip")
    g.add_argument("--subjects", type=subject_list, default=subject_list("1-10"), help="e.g. 1-10 or 1,5")
    g.add_argument("--window", type=int, default=40, help="samples per window (40 = 200 ms at 200 Hz)")
    g.add_argument("--step", type=int, default=10, help="samples between windows (10 = 50 ms)")
    g.add_argument("--bandpass", type=float, nargs=2, default=[20, 90], metavar=("LOW", "HIGH"), help="causal band-pass, Hz")
    g.add_argument("--notch", type=float, default=50, help="causal notch, Hz (0 = off)")
    g.add_argument("--seed", type=int, default=0, help="rest subsampling, weight init, batch order, forests")


def build_parser():
    parser = argparse.ArgumentParser(description="Download Ninapro DB5 (about 20 MB per subject).")
    parser.add_argument("--subjects", type=subject_list, default=subject_list("1-10"), help="e.g. 1-10 or 1,5")
    parser.add_argument("--data-dir", default="data", help="where the zips go; files already there are skipped")
    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    for s in args.subjects:
        download_subject(s, args.data_dir)
