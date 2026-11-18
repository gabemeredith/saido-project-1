"""Check recorded pairs are complete and technically sane. Stdlib only.

    python3 scripts/check_recordings.py --speaker gabe --min-pairs 100

Exits 0 only if at least --min-pairs sentences have BOTH a confident and an
unsure take, every file is 24 kHz mono 16-bit, and no take is suspiciously
short, silent, or clipped.
"""

from __future__ import annotations

import argparse
import array
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "recorder"))
from server import CONDITIONS, RECORDINGS, load_sentences  # noqa: E402


def inspect(path: Path) -> list[str]:
    problems = []
    with wave.open(str(path), "rb") as w:
        rate, ch, width, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        frames = w.readframes(n)
    if (rate, ch, width) != (24_000, 1, 2):
        return [f"format {rate}Hz/{ch}ch/{width * 8}bit, want 24000Hz/1ch/16bit"]
    secs = n / rate
    samples = array.array("h", frames)
    peak = max((abs(s) for s in samples), default=0) / 32768
    if secs < 0.6:
        problems.append(f"short ({secs:.2f}s)")
    if secs > 10:
        problems.append(f"long ({secs:.2f}s)")
    if peak < 0.05:
        problems.append(f"quiet (peak {peak:.3f})")
    if peak > 0.99:
        problems.append("clipped")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--speaker", action="append", help="repeatable; default = all speakers")
    ap.add_argument("--min-pairs", type=int, default=100)
    ap.add_argument("--recordings", type=Path, default=RECORDINGS)
    a = ap.parse_args()

    sentences = load_sentences()
    speakers = a.speaker or sorted(p.name for p in a.recordings.iterdir()
                                   if p.is_dir() and not p.name.startswith((".", "_")))
    if not speakers:
        print("No speakers found under", a.recordings)
        return 1

    total_pairs, bad = 0, 0
    for spk in speakers:
        d = a.recordings / spk
        pairs, missing = 0, []
        for s in sentences:
            have = [c for c in CONDITIONS if (d / f"{s['id']}_{c}.wav").exists()]
            if len(have) == 2:
                pairs += 1
            else:
                missing.append(f"{s['id']}({','.join(set(CONDITIONS) - set(have))})")
            for c in have:
                for p in inspect(d / f"{s['id']}_{c}.wav"):
                    print(f"  [{spk}] {s['id']}_{c}: {p}")
                    bad += 1
        total_pairs += pairs
        print(f"{spk}: {pairs}/{len(sentences)} complete pairs")
        if missing:
            print(f"  missing: {' '.join(missing[:15])}{' ...' if len(missing) > 15 else ''}")

    ok = total_pairs >= a.min_pairs and bad == 0
    print(f"\nTOTAL {total_pairs} pairs, {bad} problem takes -> {'PASS' if ok else 'FAIL'} "
          f"(need >= {a.min_pairs} pairs, 0 problems)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
