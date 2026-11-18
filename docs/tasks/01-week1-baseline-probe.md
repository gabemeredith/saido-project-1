# Week 1: Baseline probe

**Question this week answers:** is "confident vs. unsure" readable from PersonaPlex's hidden states when the words are identical? If no, fine-tuning the response won't help. Same method as the Gemma experiment.

- [ ] **1.1 Record 100 pairs (you)**
  - How: `python3 recorder/server.py`, open http://localhost:8765. Space, speak, Space. Repeat. About 200 takes, roughly 30 to 40 minutes.
  - Rules: exact words only. Confident = flat or falling ending, steady. Unsure = rising ending, slower, one hesitant pause. No "uh".
  - Done when: 100 complete pairs, zero problem takes.
  - Verify: `python3 scripts/check_recordings.py --speaker <you> --min-pairs 100` prints `PASS` and exits 0 (`echo $?` shows `0`).

- [ ] **1.2 Spot-check delivery by ear (5 minutes)**
  - How: click 10 random cells in the grid, press **P** on each. Can *you* tell which is which without looking at the color?
  - Done when: you get at least 9/10 right. If you can't hear it, neither can a model. Re-record the weak ones with **R**.
  - Verify: write your score in `results/week1.md`.

- [ ] **1.3 Prosody sanity check (the signal is in the audio)**
  - Done when: a hand-built pitch/pause classifier clearly beats chance.
  - Verify:
    ```bash
    uv run python probe/prosody_features.py
    uv run python probe/linear_probe.py features/prosody.npz
    ```
    Expect `BEST ... acc` well above 0.5 (aim for at least 0.85) and `shuffled` near 0.5. If acc is near 0.5, your two deliveries aren't different enough: re-record before going further.

- [ ] **1.4 Extract PersonaPlex hidden states**
  - How: fill in `probe/extract_hidden.py` (the docstring has the output contract and a sketch). Load model + Mimi codec, feed each wav as the **user** stream, hook every transformer layer, mean-pool over time.
  - Done when: `features/personaplex.npz` exists with `X` shape `[200, L, D]`.
  - Verify:
    ```bash
    uv run python probe/extract_hidden.py
    uv run python -c "import numpy as np; d=np.load('features/personaplex.npz'); print(d['X'].shape, d['y'].mean())"
    ```
    Expect `(200, L, D)` and `0.5`.
  - Sanity: run the same clip twice, hidden states should be identical (no randomness in the forward pass).

- [ ] **1.5 Linear probe on PersonaPlex**
  - Done when: you have per-layer accuracy and a shuffled-label control.
  - Verify: `uv run python probe/linear_probe.py features/personaplex.npz --out results/probe_personaplex.json`
  - Read it like this:
    - best layer acc clearly above shuffled (say 0.7+ vs ~0.5): the info is in there. Go to week 2.
    - near shuffled on every layer, while 1.3 passed: the model discards prosody. **Stop and rethink** before weeks 2 and 3.

- [ ] **1.6 (Recommended) Second speaker**
  - How: have someone else record with their own speaker name. Re-run 1.3 and 1.5.
  - Why: with one voice, the probe might learn "Gabe's unsure voice", not "unsure". Two speakers lets week 4 test on a speaker the model never saw.
  - Verify: `python3 scripts/check_recordings.py --min-pairs 200` (both speakers) prints `PASS`.

**Week 1 deliverable:** `results/week1.md` with the 1.2 score, 1.3 accuracy, 1.5 per-layer table, and a go / no-go call.
