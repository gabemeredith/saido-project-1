# prosody-probe

**Question:** does a speech-to-speech model (PersonaPlex / Moshi) hear *how* you say something, not just *what* you say? And can we fine-tune it to act on that?

**The one behavior we teach:** when the user sounds unsure, probe ("Why Redis over Postgres here?"). When they sound sure, move on ("Got it, moving on").

**The trap we avoid:** if "unsure" examples contain "uh... maybe..." and "sure" ones don't, the model learns *words*, not *tone*. So every sentence is recorded twice with the **exact same words**, once confident and once unsure. Only the delivery (pitch, pace, pauses, together called *prosody*) differs, so only prosody can be learned.

## Quick start: record the week 1 pairs

```bash
python3 recorder/server.py          # no installs needed
# open http://localhost:8765, type your name, click "Enable mic"
# Space = start, Space = stop + save + next. R = redo last. P = play last. Esc = cancel.
python3 scripts/check_recordings.py --speaker <you> --min-pairs 100
```

Recordings land in `data/recordings/<speaker>/` (git-ignored, they're your voice).

## The plan

| Week | Goal | Tasks |
|---|---|---|
| 0 | Repo works on your machine | [docs/tasks/00-setup.md](docs/tasks/00-setup.md) |
| 1 | Is confident-vs-unsure even *in* the model's hidden states? | [docs/tasks/01-week1-baseline-probe.md](docs/tasks/01-week1-baseline-probe.md) |
| 2 | Build a few hundred two-channel training dialogues | [docs/tasks/02-week2-data.md](docs/tasks/02-week2-data.md) |
| 3 | LoRA fine-tune with moshi-finetune | [docs/tasks/03-week3-lora.md](docs/tasks/03-week3-lora.md) |
| 4 | Does it probe more on unsure? vs. base model and text-only baseline | [docs/tasks/04-eval.md](docs/tasks/04-eval.md) |

Full reasoning: [docs/PLAN.md](docs/PLAN.md). Every task has a **Done when** line and a **Verify** command.

## Layout

```
recorder/        local web app for recording sentence pairs (stdlib Python + vanilla JS)
data/sentences.txt   100 neutral sentences (no hedges, no fillers, no punctuation)
scripts/         check_recordings.py: are pairs complete and technically clean?
probe/           prosody_features.py (sanity check), extract_hidden.py (stub), linear_probe.py
datagen/         week 2: build dialogues (stub)
finetune/        week 3: moshi-finetune config (stub)
eval/            week 4: held-out evaluation (stub)
tests/           uv run pytest
```
