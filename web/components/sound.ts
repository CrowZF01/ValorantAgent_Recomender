"use client";
// Efek suara UI dan musik ambient, semuanya dibuat langsung dengan Web Audio (tanpa file).
// Musiknya komposisi orisinal: pad synth gelap, denyut bass pelan, dan arpeggio tipis.
// Suara baru bisa diputar setelah pengguna pertama kali klik/tekan tombol (aturan browser).

const KEY = "vlr-sound";
let ctx: AudioContext | null = null;
let master: GainNode | null = null;
let on = true;
const listeners = new Set<(v: boolean) => void>();
let lastHover = 0;

if (typeof window !== "undefined") {
  try { on = localStorage.getItem(KEY) !== "off"; } catch { /* penyimpanan diblokir */ }
}

function audio() {
  if (!on || typeof window === "undefined") return null;
  if (!ctx) {
    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AC) return null;
    ctx = new AC();
    master = ctx.createGain();
    master.gain.value = 0.5;
    master.connect(ctx.destination);
  }
  if (ctx.state === "suspended") void ctx.resume();
  return ctx;
}

function tone(freq: number, end: number, dur: number, type: OscillatorType, vol: number, delay = 0) {
  const a = audio();
  if (!a || !master) return;
  const t = a.currentTime + delay;
  const o = a.createOscillator();
  const g = a.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, t);
  o.frequency.exponentialRampToValueAtTime(end, t + dur);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol, t + 0.008);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(master);
  o.start(t);
  o.stop(t + dur + 0.02);
}

function noise(dur: number, vol: number, from: number, to: number) {
  const a = audio();
  if (!a || !master) return;
  const t = a.currentTime;
  const buf = a.createBuffer(1, Math.ceil(a.sampleRate * dur), a.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const src = a.createBufferSource();
  src.buffer = buf;
  const f = a.createBiquadFilter();
  f.type = "bandpass";
  f.Q.value = 1.2;
  f.frequency.setValueAtTime(from, t);
  f.frequency.exponentialRampToValueAtTime(to, t + dur);
  const g = a.createGain();
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  src.connect(f).connect(g).connect(master);
  src.start(t);
}

export const sfx = {
  /** Tik halus saat kursor masuk ke tile atau kartu */
  hover() {
    const now = performance.now();
    if (now - lastHover < 45) return;
    lastHover = now;
    tone(2400, 1800, 0.04, "triangle", 0.035);
  },
  /** Klik tombol biasa */
  click() {
    tone(900, 520, 0.07, "square", 0.05);
  },
  /** Ganti map: desis pendek */
  map() {
    noise(0.28, 0.12, 600, 3200);
    tone(220, 330, 0.25, "sine", 0.06);
  },
  /** Lock in: sapuan naik lalu hentakan */
  lock() {
    noise(0.22, 0.14, 800, 5000);
    tone(180, 720, 0.18, "sawtooth", 0.05);
    tone(110, 55, 0.35, "sine", 0.22, 0.16);
    tone(1320, 1320, 0.25, "triangle", 0.05, 0.17);
  },
  /** Agent dikeluarkan dari lineup */
  remove() {
    tone(520, 180, 0.16, "triangle", 0.07);
  },
};

export function soundOn() { return on; }
export function setSound(v: boolean) {
  on = v;
  try { localStorage.setItem(KEY, v ? "on" : "off"); } catch { /* abaikan */ }
  if (v) startMusic(); else stopMusic();
  listeners.forEach((f) => f(v));
  if (v) sfx.click();
}
export function onSound(f: (v: boolean) => void) {
  listeners.add(f);
  return () => { listeners.delete(f); };
}

// ---------------- Musik ambient ----------------
const BPM = 84;
const BEAT = 60 / BPM;
// Progresi orisinal, 2 bar per akor: [bass, nada pad...] dalam nomor MIDI
const CHORDS = [
  [38, 50, 53, 57, 60, 64],
  [34, 46, 50, 53, 57, 62],
  [43, 46, 50, 53, 57, 62],
  [45, 45, 50, 52, 57, 64],
];
const ARP = [0, 2, 4, 3, 1, 4, 2, 5];
const hz = (m: number) => 440 * 2 ** ((m - 69) / 12);

let bus: GainNode | null = null;
let delayIn: GainNode | null = null;
let timer = 0;
let step = 0;
let nextTime = 0;
let playing = false;

function musicGraph(a: AudioContext) {
  if (bus) return;
  bus = a.createGain();
  bus.gain.value = 0;
  bus.connect(master!);
  // Gema untuk arpeggio
  delayIn = a.createGain();
  delayIn.gain.value = 0.35;
  const d = a.createDelay(1);
  d.delayTime.value = BEAT * 0.75;
  const fb = a.createGain();
  fb.gain.value = 0.38;
  const tone = a.createBiquadFilter();
  tone.type = "lowpass";
  tone.frequency.value = 2400;
  delayIn.connect(d).connect(tone).connect(fb).connect(d);
  tone.connect(bus);
}

function pad(a: AudioContext, notes: number[], t: number, dur: number) {
  const f = a.createBiquadFilter();
  f.type = "lowpass";
  f.Q.value = 2;
  f.frequency.setValueAtTime(500, t);
  f.frequency.linearRampToValueAtTime(1300, t + dur * 0.5);
  f.frequency.linearRampToValueAtTime(600, t + dur);
  const g = a.createGain();
  g.gain.setValueAtTime(0.0001, t);
  g.gain.linearRampToValueAtTime(0.05, t + 1.6);
  g.gain.setValueAtTime(0.05, t + dur - 1.2);
  g.gain.linearRampToValueAtTime(0.0001, t + dur + 0.6);
  f.connect(g).connect(bus!);
  for (const n of notes) for (const det of [-7, 7]) {
    const o = a.createOscillator();
    o.type = "sawtooth";
    o.frequency.value = hz(n);
    o.detune.value = det;
    o.connect(f);
    o.start(t);
    o.stop(t + dur + 0.8);
  }
}

function pluck(a: AudioContext, freq: number, t: number, len: number, vol: number, type: OscillatorType, echo = false) {
  const o = a.createOscillator();
  const g = a.createGain();
  o.type = type;
  o.frequency.value = freq;
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol, t + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  o.connect(g).connect(bus!);
  if (echo) g.connect(delayIn!);
  o.start(t);
  o.stop(t + len + 0.05);
}

function hat(a: AudioContext, t: number) {
  const buf = a.createBuffer(1, Math.ceil(a.sampleRate * 0.05), a.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const s = a.createBufferSource();
  s.buffer = buf;
  const f = a.createBiquadFilter();
  f.type = "highpass";
  f.frequency.value = 7000;
  const g = a.createGain();
  g.gain.setValueAtTime(0.018, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);
  s.connect(f).connect(g).connect(bus!);
  s.start(t);
}

// Menjadwalkan nada sedikit di depan agar tempo tetap rapi
function schedule() {
  const a = ctx!;
  while (nextTime < a.currentTime + 0.4) {
    const beat = step % 32;              // 8 bar per putaran
    const chord = CHORDS[Math.floor(beat / 8)];
    if (beat % 8 === 0) pad(a, chord.slice(1), nextTime, BEAT * 8);
    pluck(a, hz(chord[0] - 12), nextTime, BEAT * 0.9, beat % 4 === 0 ? 0.16 : 0.09, "sine");
    hat(a, nextTime + BEAT / 2);
    if (step >= 32 && beat % 2 === 1) {
      const n = chord[1 + ARP[(step >> 1) % ARP.length]] + 12;
      pluck(a, hz(n), nextTime + BEAT / 2, BEAT * 1.4, 0.035, "triangle", true);
    }
    nextTime += BEAT;
    step++;
  }
}

export function startMusic() {
  const a = audio();
  if (!a || playing) return;
  musicGraph(a);
  playing = true;
  nextTime = a.currentTime + 0.1;
  schedule();
  clearInterval(timer);
  timer = window.setInterval(schedule, 100);
  bus!.gain.cancelScheduledValues(a.currentTime);
  bus!.gain.setValueAtTime(bus!.gain.value, a.currentTime);
  bus!.gain.linearRampToValueAtTime(0.55, a.currentTime + 3);
}

export function stopMusic() {
  if (!ctx || !bus || !playing) return;
  playing = false;
  const t = ctx.currentTime;
  bus.gain.cancelScheduledValues(t);
  bus.gain.setValueAtTime(bus.gain.value, t);
  bus.gain.linearRampToValueAtTime(0, t + 0.8);
  window.setTimeout(() => { if (!playing) clearInterval(timer); }, 900);
}

/** Musik mulai setelah interaksi pertama, dan berhenti sementara saat tab disembunyikan. */
export function initMusic() {
  const first = () => { if (on) startMusic(); };
  addEventListener("pointerdown", first, { once: true });
  addEventListener("keydown", first, { once: true });
  const vis = () => {
    if (!ctx) return;
    if (document.hidden) void ctx.suspend();
    else if (on) void ctx.resume();
  };
  document.addEventListener("visibilitychange", vis);
  return () => {
    removeEventListener("pointerdown", first);
    removeEventListener("keydown", first);
    document.removeEventListener("visibilitychange", vis);
  };
}
