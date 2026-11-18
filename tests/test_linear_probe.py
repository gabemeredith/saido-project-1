"""The probe finds a planted signal and stays near chance on noise."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "probe"))
from linear_probe import run  # noqa: E402


def test_finds_planted_signal_in_one_layer(tmp_path):
    rng = np.random.default_rng(0)
    n_sent, L, D = 100, 4, 32
    y = np.tile([0, 1], n_sent)
    groups = np.repeat([f"s{i}" for i in range(n_sent)], 2)
    X = rng.normal(size=(2 * n_sent, L, D))
    X[:, 2, :4] += 2.0 * y[:, None]  # signal only in layer 2
    np.savez(tmp_path / "f.npz", X=X, y=y, groups=groups)
    res = run(str(tmp_path / "f.npz"))
    assert res["best"]["layer"] == 2
    assert res["best"]["acc"] > 0.8
    assert res["layers"][0]["acc"] < 0.65
    assert res["best"]["shuffled_acc"] < 0.65
