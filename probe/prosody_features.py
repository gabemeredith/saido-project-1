"""Hand-made prosody features: the "is the signal even in my recordings?" check.

Before asking whether PersonaPlex hears the difference, check that a dumb
pitch-and-pause classifier can. If THIS is near chance, your two deliveries
don't actually sound different enough, and you should re-record (not blame
the model).

    uv run python probe/prosody_features.py --out features/prosody.npz
    uv run python probe/linear_probe.py features/prosody.npz

Features per clip (all speaker-relative where it matters):
    duration, pause fraction, pitch slope over the final 30%,
    final pitch minus median pitch (semitones), pitch range (semitones),
    mean loudness.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import librosa
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
REC = ROOT / "data" / "recordings"


def features(path: Path) -> np.ndarray:
    y, sr = librosa.load(path, sr=24_000)
    f0, voiced, _ = librosa.pyin(y, fmin=60, fmax=400, sr=sr, frame_length=1024)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0]
    dur = len(y) / sr
    pause_frac = float(np.mean(rms < 0.1 * rms.max()))
    st = 12 * np.log2(f0[voiced] / np.nanmedian(f0[voiced])) if voiced.any() else np.zeros(1)
    tail = st[int(len(st) * 0.7):] if len(st) > 4 else st
    slope = float(np.polyfit(np.arange(len(tail)), tail, 1)[0]) if len(tail) > 1 else 0.0
    final_rel = float(np.mean(st[-5:]))
    rng = float(np.percentile(st, 95) - np.percentile(st, 5))
    return np.array([dur, pause_frac, slope, final_rel, rng, float(rms.mean())])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recordings", type=Path, default=REC)
    ap.add_argument("--out", type=Path, default=ROOT / "features" / "prosody.npz")
    a = ap.parse_args()
    X, y, groups, speakers = [], [], [], []
    for spk_dir in sorted(p for p in a.recordings.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
        for wav in sorted(spk_dir.glob("*.wav")):
            sid, cond = wav.stem.rsplit("_", 1)
            X.append(features(wav))
            y.append(int(cond == "unsure"))
            groups.append(f"{spk_dir.name}:{sid}")
            speakers.append(spk_dir.name)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(a.out, X=np.array(X)[:, None, :], y=np.array(y), groups=np.array(groups),
             speakers=np.array(speakers))
    print(f"wrote {len(y)} clips -> {a.out}")


if __name__ == "__main__":
    main()
