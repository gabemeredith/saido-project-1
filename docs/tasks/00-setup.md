# Week 0: Setup

Check a box when its **Verify** passes, not before.

- [ ] **0.1 Recorder runs**
  - Done when: the page loads with 100 sentences.
  - Verify: `python3 recorder/server.py` prints `Recorder: 100 sentences -> http://localhost:8765`, and the page shows a grid of 100 pairs.

- [ ] **0.2 Python env + tests pass**
  - Done when: all tests green.
  - Verify: `uv sync && uv run pytest -q` ends with `9 passed` (or more), exit code 0.

- [ ] **0.3 Mic is clean**
  - Done when: one test take sounds natural with no hum, no clipping warning.
  - Verify: record s001 confident, press **P** to play it back. The status line should say `Saved ...` with no `Check:` warning. Then delete it or just overwrite it later.
  - Tip: the recorder turns OFF auto-gain and noise suppression on purpose, because they flatten pitch and loudness cues. Use a decent mic in a quiet room.

- [ ] **0.4 GitHub remote**
  - Verify: `git remote -v` shows the repo, `gh repo view --web` opens it.
