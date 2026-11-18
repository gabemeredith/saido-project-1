"""Linear probe: can a straight line separate confident vs. unsure in the hidden states?

Input is a features file made by `probe/extract_hidden.py` (or the prosody
baseline), an .npz with:

    X       float  [N, L, D]   one pooled vector per clip per layer
    y       int    [N]         1 = unsure, 0 = confident
    groups  str    [N]         sentence id (both readings of a sentence share it)

Run:

    uv run python probe/linear_probe.py features/personaplex.npz

Why grouped splits: both readings of "Use Redis" must land on the SAME side of
the train/test split. Otherwise the probe can memorize the sentence and we
learn nothing about tone.

Why the shuffled-label control: it tells you what "chance" really looks like
on this dataset size. Real accuracy should clearly beat it.
"""

from __future__ import annotations

import argparse
import json

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def probe_layer(X: np.ndarray, y: np.ndarray, groups: np.ndarray, folds: int = 5) -> float:
    clf = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000))
    return float(cross_val_score(clf, X, y, groups=groups, cv=GroupKFold(folds)).mean())


def run(path: str, folds: int = 5, seed: int = 0) -> dict:
    d = np.load(path, allow_pickle=True)
    X, y, groups = d["X"], d["y"].astype(int), d["groups"]
    if X.ndim == 2:
        X = X[:, None, :]
    rng = np.random.default_rng(seed)
    # Shuffle labels within each sentence so the control keeps the pair structure.
    y_shuf = y.copy()
    for g in np.unique(groups):
        idx = np.where(groups == g)[0]
        y_shuf[idx] = rng.permutation(y[idx])
    layers = []
    for layer in range(X.shape[1]):
        layers.append({
            "layer": layer,
            "acc": probe_layer(X[:, layer], y, groups, folds),
            "shuffled_acc": probe_layer(X[:, layer], y_shuf, groups, folds),
        })
    best = max(layers, key=lambda r: r["acc"])
    return {"n": int(len(y)), "layers": layers, "best": best}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("features")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--out", help="write results JSON here")
    a = ap.parse_args()
    res = run(a.features, a.folds)
    for r in res["layers"]:
        print(f"layer {r['layer']:>3}  acc {r['acc']:.3f}  shuffled {r['shuffled_acc']:.3f}")
    b = res["best"]
    print(f"\nBEST layer {b['layer']}: {b['acc']:.3f} (shuffled control {b['shuffled_acc']:.3f}, n={res['n']})")
    if a.out:
        with open(a.out, "w") as f:
            json.dump(res, f, indent=2)


if __name__ == "__main__":
    main()
