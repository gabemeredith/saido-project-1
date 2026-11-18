// Prosody Recorder front end. Flow: Space = start, Space = stop + save + advance.
const TARGET_RATE = 24000;         // Moshi / Mimi codec sample rate
const PAD_S = 0.2;                 // silence kept around trimmed speech
const HINTS = {
  confident: "Flat or falling ending. Steady. You've decided.",
  unsure: "Rising ending, slower, one hesitant pause. You're checking.",
};

const $ = (id) => document.getElementById(id);
const st = {
  sentences: [], queue: [], done: new Set(), cur: 0,
  ctx: null, recording: false, chunks: [], lastIdx: null, lastUrl: null, busy: false,
};

// ---------- queue: each sentence twice, alternating which condition goes first ----------
function buildQueue() {
  st.queue = [];
  st.sentences.forEach((s, i) => {
    const order = i % 2 === 0 ? ["confident", "unsure"] : ["unsure", "confident"];
    order.forEach((cond) => st.queue.push({ sid: s.id, text: s.text, cond, i }));
  });
}
const key = (q) => `${q.sid}_${q.cond}`;
const speaker = () => $("speaker").value.trim().toLowerCase();
const firstUndone = (from = 0) => {
  for (let k = 0; k < st.queue.length; k++) {
    const j = (from + k) % st.queue.length;
    if (!st.done.has(key(st.queue[j]))) return j;
  }
  return -1;
};

// ---------- rendering ----------
function render() {
  const q = st.queue[st.cur];
  const card = $("card");
  card.className = "card " + (st.recording ? "recording " : "") + (q ? q.cond : "idle");
  if (q) {
    $("cond").textContent = q.cond.toUpperCase() + (st.done.has(key(q)) ? "  (recorded, Space to overwrite)" : "");
    $("hint").textContent = HINTS[q.cond];
    $("sentence").textContent = q.text;
  }
  $("rec").innerHTML = st.recording ? "■ Stop &amp; save <kbd>Space</kbd>" : "● Record <kbd>Space</kbd>";
  $("rec").disabled = !st.ctx || st.busy;
  $("redo").disabled = st.lastIdx === null || st.recording;
  $("play").disabled = !st.lastUrl || st.recording;
  const pairs = st.sentences.filter((s) => st.done.has(`${s.id}_confident`) && st.done.has(`${s.id}_unsure`)).length;
  $("progress").textContent = `${st.done.size}/${st.queue.length} takes · ${pairs}/${st.sentences.length} complete pairs`;
  const nxt = st.queue[st.cur + 1];
  $("up-next").textContent = nxt ? `Up next: [${nxt.cond}] ${nxt.text}` : "";
  document.querySelectorAll(".cell").forEach((c) => {
    c.classList.toggle("done", st.done.has(c.dataset.key));
    c.classList.toggle("cur", c.dataset.idx === String(st.cur));
  });
}

function buildGrid() {
  const g = $("grid");
  g.innerHTML = "";
  st.sentences.forEach((s) => {
    const pair = document.createElement("div");
    pair.className = "pair";
    pair.title = `${s.id}: ${s.text}`;
    for (const cond of ["confident", "unsure"]) {
      const idx = st.queue.findIndex((q) => q.sid === s.id && q.cond === cond);
      const b = document.createElement("button");
      b.className = "cell " + cond[0];
      b.dataset.key = `${s.id}_${cond}`;
      b.dataset.idx = idx;
      b.onclick = () => { if (!st.recording) { st.cur = idx; render(); loadExisting(); } };
      pair.appendChild(b);
    }
    g.appendChild(pair);
  });
}

function flash(msg, kind = "ok") { const f = $("flash"); f.textContent = msg; f.className = "flash " + kind; }

// ---------- mic ----------
async function enableMic() {
  if (!speaker().match(/^[a-z0-9_-]{1,32}$/)) return flash("Speaker: 1-32 chars of a-z 0-9 _ -", "err");
  try { localStorage.setItem("speaker", speaker()); } catch {}
  // Turn OFF browser processing: auto gain / noise suppression reshape loudness and pitch cues.
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  });
  st.ctx = new AudioContext();
  await st.ctx.audioWorklet.addModule("worklet.js");
  const src = st.ctx.createMediaStreamSource(stream);
  const tap = new AudioWorkletNode(st.ctx, "tap");
  let lvl = 0;
  tap.port.onmessage = (e) => {
    const x = e.data;
    if (st.recording) st.chunks.push(x);
    let peak = 0;
    for (let i = 0; i < x.length; i++) peak = Math.max(peak, Math.abs(x[i]));
    lvl = Math.max(peak, lvl * 0.95);
  };
  const tick = () => { $("level").style.width = Math.min(100, lvl * 140) + "%"; requestAnimationFrame(tick); };
  tick();
  src.connect(tap);  // not connected to speakers, so no feedback
  $("start-mic").disabled = true;
  $("speaker").disabled = true;
  await refreshStatus();
  st.cur = Math.max(0, firstUndone());
  flash(`Mic on at ${st.ctx.sampleRate} Hz. Press Space to record.`);
  render();
}

async function refreshStatus() {
  const r = await fetch(`/api/status?speaker=${encodeURIComponent(speaker())}`);
  const j = await r.json();
  st.done = new Set(j.done || []);
}

// ---------- recording ----------
function start() {
  if (!st.ctx || st.busy || st.recording) return;
  st.ctx.resume();
  st.chunks = [];
  st.recording = true;
  flash("Recording...", "warn");
  render();
}

function cancel() {
  if (!st.recording) return;
  st.recording = false; st.chunks = [];
  flash("Take discarded.", "warn");
  render();
}

async function stopAndSave() {
  if (!st.recording) return;
  st.recording = false;
  st.busy = true;
  render();
  const q = st.queue[st.cur];
  const idx = st.cur;
  try {
    const raw = concat(st.chunks);
    const trimmed = trim(raw, st.ctx.sampleRate);
    const audio = await resample(trimmed, st.ctx.sampleRate, TARGET_RATE);
    const warnings = qc(audio, TARGET_RATE);
    const wav = encodeWav(audio, TARGET_RATE);
    const r = await fetch(`/api/take?speaker=${encodeURIComponent(speaker())}&sid=${q.sid}&cond=${q.cond}`,
      { method: "POST", headers: { "Content-Type": "audio/wav" }, body: wav });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || r.statusText);
    st.done.add(key(q));
    st.lastIdx = idx;
    if (st.lastUrl) URL.revokeObjectURL(st.lastUrl);
    st.lastUrl = URL.createObjectURL(new Blob([wav], { type: "audio/wav" }));
    const msg = `Saved ${q.sid} ${q.cond} (${j.seconds}s)${j.replaced ? ", old take kept in _replaced/" : ""}.`;
    warnings.length ? flash(msg + " Check: " + warnings.join("; ") + ". Press R to redo.", "warn") : flash(msg);
    const n = firstUndone(idx + 1);
    st.cur = n === -1 ? idx : n;
    if (n === -1) flash("All takes recorded! Run scripts/check_recordings.py to verify.", "ok");
  } catch (e) {
    flash("Save failed: " + e.message, "err");
  } finally {
    st.busy = false;
    render();
  }
}

function redo() {
  if (st.lastIdx === null || st.recording) return;
  st.cur = st.lastIdx;
  render();
  start();
}

function play() { if (st.lastUrl && !st.recording) new Audio(st.lastUrl).play(); }

async function loadExisting() {
  const q = st.queue[st.cur];
  if (!st.done.has(key(q))) return;
  const r = await fetch(`/api/audio?speaker=${encodeURIComponent(speaker())}&sid=${q.sid}&cond=${q.cond}`);
  if (!r.ok) return;
  if (st.lastUrl) URL.revokeObjectURL(st.lastUrl);
  st.lastUrl = URL.createObjectURL(await r.blob());
  render();
}

// ---------- DSP ----------
function concat(chunks) {
  const n = chunks.reduce((a, c) => a + c.length, 0);
  const out = new Float32Array(n);
  let o = 0;
  for (const c of chunks) { out.set(c, o); o += c.length; }
  return out;
}

// Trim leading/trailing silence only. Internal pauses are part of the prosody, so keep them.
function trim(x, sr) {
  const win = Math.round(sr * 0.02);
  const rms = [];
  for (let i = 0; i + win <= x.length; i += win) {
    let s = 0;
    for (let k = i; k < i + win; k++) s += x[k] * x[k];
    rms.push(Math.sqrt(s / win));
  }
  if (!rms.length) return x;
  const thr = Math.max(0.01, 0.1 * Math.max(...rms));
  let a = rms.findIndex((v) => v > thr);
  let b = rms.length - 1 - [...rms].reverse().findIndex((v) => v > thr);
  if (a < 0) return x;
  const pad = Math.round(PAD_S * sr);
  return x.slice(Math.max(0, a * win - pad), Math.min(x.length, (b + 1) * win + pad));
}

async function resample(x, from, to) {
  if (from === to) return x;
  const len = Math.max(1, Math.round(x.length * to / from));
  const off = new OfflineAudioContext(1, len, to);
  const buf = off.createBuffer(1, x.length, from);
  buf.copyToChannel(x, 0);
  const s = off.createBufferSource();
  s.buffer = buf; s.connect(off.destination); s.start();
  return (await off.startRendering()).getChannelData(0);
}

function qc(x, sr) {
  const w = [];
  let peak = 0;
  for (let i = 0; i < x.length; i++) peak = Math.max(peak, Math.abs(x[i]));
  if (x.length / sr < 0.6) w.push("very short");
  if (peak > 0.99) w.push("clipping, move back from the mic");
  if (peak < 0.05) w.push("very quiet");
  return w;
}

function encodeWav(x, sr) {
  const buf = new ArrayBuffer(44 + x.length * 2);
  const v = new DataView(buf);
  const str = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  str(0, "RIFF"); v.setUint32(4, 36 + x.length * 2, true); str(8, "WAVE");
  str(12, "fmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  str(36, "data"); v.setUint32(40, x.length * 2, true);
  for (let i = 0; i < x.length; i++) {
    const s = Math.max(-1, Math.min(1, x[i]));
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buf;
}

// ---------- wiring ----------
$("start-mic").onclick = () => enableMic().catch((e) => flash("Mic error: " + e.message, "err"));
$("rec").onclick = () => (st.recording ? stopAndSave() : start());
$("redo").onclick = redo;
$("play").onclick = play;
$("prev").onclick = () => { if (!st.recording && st.cur > 0) { st.cur--; render(); loadExisting(); } };
$("next").onclick = () => { if (!st.recording && st.cur < st.queue.length - 1) { st.cur++; render(); loadExisting(); } };

document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT") { if (e.key === "Enter") $("start-mic").click(); return; }
  if (e.repeat) return;
  const k = e.key;
  if (k === " ") { e.preventDefault(); st.recording ? stopAndSave() : start(); }
  else if (k === "Escape") cancel();
  else if (k === "r" || k === "R") redo();
  else if (k === "p" || k === "P") play();
  else if (k === "ArrowLeft") $("prev").click();
  else if (k === "ArrowRight") $("next").click();
});
// Stop a focused button from also "clicking" on Space (would double-toggle recording).
document.addEventListener("keyup", (e) => { if (e.key === " " && e.target.tagName !== "INPUT") e.preventDefault(); });

(async () => {
  try { $("speaker").value = localStorage.getItem("speaker") || ""; } catch {}
  st.sentences = await (await fetch("/api/sentences")).json();
  buildQueue();
  buildGrid();
  render();
  $("sentence").textContent = 'Enter a speaker name, then click "Enable mic".';
})();
