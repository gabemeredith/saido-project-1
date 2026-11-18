# Plan

## Why this order

Learn on **Moshi / PersonaPlex** first: documented tooling (`moshi-finetune`), smaller model. Move to a bigger voice model with tool calls only once this works and tool calls are actually needed.

## The experiment in one paragraph

Record the same sentence two ways. Ask: can a simple linear classifier, reading the model's internal numbers (hidden states), tell the two apart? If not, the information isn't in there, and fine-tuning the model's *response* won't help. If yes, fine-tune the model to respond differently (probe vs. move on), then test on sentences and recordings it has never seen.

## Key terms

- **Prosody:** the music of speech. Pitch, speed, pauses, loudness. Not the words.
- **Hidden states:** the vectors of numbers the model computes at each layer while it listens.
- **Linear probe:** a tiny classifier (logistic regression) trained on hidden states. If it can separate the two classes, that information is "linearly readable" inside the model.
- **Chance:** 50% here, since there are two balanced classes. Near 50% means "not in there".
- **LoRA:** a cheap way to fine-tune a big model by training a small add-on instead of every weight.
- **Dual-channel dialogue:** Moshi-style training audio with the user on one channel and the agent on the other, so the model learns turn-taking.

## Controls that keep us honest

1. **Same words, different delivery.** Enforced by `data/sentences.txt` + `tests/test_recorder.py::test_sentences_have_no_hedges`.
2. **Alternating order.** The recorder alternates which version you say first per sentence, so "the second reading is smoother" can't become the signal.
3. **Grouped splits.** Both readings of a sentence always land on the same side of train/test. Otherwise the probe memorizes sentences.
4. **Shuffled-label control.** Same probe, labels randomly swapped within each pair. Tells you what chance looks like at this data size.
5. **Prosody sanity check.** A hand-built pitch/pause classifier must succeed first. If it can't tell your two deliveries apart, re-record. Don't blame the model.
6. **Text-only baseline.** Sees only the transcript. Transcripts are identical by construction, so it must sit at chance. If it doesn't, something leaked.
7. **Held-out speakers and sentences** for the final eval.

## Timeline

- **Week 1:** record ~100 pairs, prosody sanity check, extract PersonaPlex hidden states, linear probe.
- **Week 2:** generate dual-channel dialogues (your recordings + prosody-controlled TTS). A few hundred to start.
- **Week 3:** LoRA fine-tune with `moshi-finetune` on one GPU (cloud or Cornell cluster, a few hours).
- **Week 4 (eval):** held-out same-words pairs. Does it probe more on unsure? Compare against the base model and the text-only baseline.

## Decision gates

- After week 1: if the PersonaPlex probe is near chance on every layer **but** the prosody sanity check works, stop and rethink (the model throws prosody away). Don't spend weeks 2 and 3.
- After week 3: if fine-tuned probe rate on unsure is not clearly above confident on held-out data, the model learned something else. Inspect before scaling data.
