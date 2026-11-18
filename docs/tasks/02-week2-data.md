# Week 2: Training data

**Goal:** a few hundred dual-channel dialogues. User channel = a confident or unsure utterance. Agent channel = the right response.

- [ ] **2.1 Pick response templates**
  - Unsure -> probe: "Why Redis over Postgres here?", "What's making you hesitate on that?", "What would change your mind?"
  - Confident -> move on: "Got it, moving on.", "Okay, next.", "Sounds good."
  - Done when: `datagen/templates.yaml` has 10+ of each. Probe questions should reference the sentence when possible.
  - Verify: open the file, read it out loud. Each line should sound natural spoken.

- [ ] **2.2 Prosody-controlled TTS for more user turns**
  - How: pick a TTS that can make the same text sound sure vs. unsure (SSML pitch/rate, or a style prompt). Generate both versions of each sentence.
  - Done when: 2+ synthetic voices, both conditions, for all 100 sentences.
  - Verify: re-run the week 1 prosody check on the TTS audio. `uv run python probe/prosody_features.py --recordings data/generated/tts` then `linear_probe.py`. Should separate as well as your real recordings. If it doesn't, the TTS isn't really changing tone.

- [ ] **2.3 Build dual-channel dialogues in moshi-finetune's format**
  - How: implement `datagen/build_dialogues.py`. Stereo wav: one channel user, one channel agent, agent starts after the user ends plus a short natural gap. Plus the transcript JSON moshi-finetune expects (check its README).
  - Done when: 300+ dialogues, half unsure, half confident.
  - Verify: `uv run python datagen/build_dialogues.py --check` (write it to count, confirm 50/50 balance, and confirm each file is stereo 24 kHz). Listen to 5 in headphones: user in one ear, agent in the other.

- [ ] **2.4 Hold out the test set NOW**
  - How: reserve ~20% of **sentences** (all their recordings and TTS) plus, if you have one, an **entire speaker**. They never enter training.
  - Done when: `data/splits.json` lists train/test sentence ids and speakers.
  - Verify: a test that asserts no sentence id appears in both splits. Run `uv run pytest -q`.

**Week 2 deliverable:** dialogue folder + `data/splits.json` + 5 dialogues you've personally listened to.
