"""Run each recording through PersonaPlex and save pooled hidden states per layer.

STATUS: stub. This is task 1.4 in docs/tasks/01-week1-baseline-probe.md.

Output contract (what probe/linear_probe.py expects), an .npz with:
    X       float32 [N, L, D]   mean over time of each transformer layer's output
    y       int     [N]         1 = unsure, 0 = confident   (from filename)
    groups  str     [N]         "<speaker>:<sentence id>"
    speakers str    [N]

Sketch of the work:
  1. Load the model + Mimi audio codec (PersonaPlex is built on the Moshi
     architecture, so start from the `moshi` package's loaders; check the
     model card on Hugging Face for the exact checkpoint name and loader).
  2. For each wav (already 24 kHz mono): Mimi-encode to audio tokens, feed
     them in as the USER stream (not the agent stream).
  3. Register a forward hook on every layer of the temporal transformer and
     mean-pool its output over the user's speech frames.
  4. Stack and save in the format above.

Keep it honest: do not feed the transcript text in. The point is to see what
the model gets from audio alone.
"""

raise SystemExit("extract_hidden.py is a stub, see task 1.4 in docs/tasks/01-week1-baseline-probe.md")
