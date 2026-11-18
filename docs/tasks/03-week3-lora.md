# Week 3: LoRA fine-tune

**Goal:** teach the model one behavior with `kyutai-labs/moshi-finetune` on one GPU.

- [ ] **3.1 Get a GPU**
  - Cloud (an A100 or H100 for a few hours) or the Cornell cluster.
  - Verify: `nvidia-smi` on the box shows the GPU.

- [ ] **3.2 Run moshi-finetune's own example first**
  - Why: if their example doesn't train, nothing of ours will. Separates "setup broken" from "our data broken".
  - Verify: their example's loss goes down over the first few hundred steps.

- [ ] **3.3 Train on our dialogues**
  - How: config in `finetune/config.yaml` (LoRA, small rank, a few epochs). Train split only.
  - Done when: training finishes and a checkpoint is saved.
  - Verify: training loss goes down and validation loss doesn't climb back up. Save the loss plot to `results/week3_loss.png`.

- [ ] **3.4 Smoke test by ear**
  - How: play it 3 unsure and 3 confident **training** clips.
  - Done when: it probes on unsure and moves on for confident, at least most of the time.
  - Verify: transcribe its replies and note them in `results/week3.md`. If it does this even on training data poorly, it didn't learn. Fix before eval.

- [ ] **3.5 Didn't break general conversation**
  - How: talk to it normally for 2 minutes about something unrelated.
  - Verify: it still holds a normal conversation. Note anything weird in `results/week3.md`.
