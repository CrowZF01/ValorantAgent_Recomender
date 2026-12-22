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
    master.gain.value = 0.6;
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -18;
    comp.knee.value = 6;
    comp.ratio.value = 4;
    comp.attack.value = 0.002;
    comp.release.value = 0.12;
    master.connect(comp).connect(ctx.destination);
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

function noise(dur: number, vol: number, from: number, to: number, type: BiquadFilterType = "bandpass", delay = 0) {
  const a = audio();
  if (!a || !master) return;
  const t = a.currentTime + delay;
  const buf = a.createBuffer(1, Math.ceil(a.sampleRate * dur), a.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const src = a.createBufferSource();
  src.buffer = buf;
  const f = a.createBiquadFilter();
  f.type = type;
  f.Q.value = 1.2;
  f.frequency.setValueAtTime(from, t);
  f.frequency.exponentialRampToValueAtTime(to, t + dur);
  const g = a.createGain();
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol, t + 0.004);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  src.connect(f).connect(g).connect(master);
  src.start(t);
}

/** Dentuman bass: nada turun cepat, terasa seperti hentakan */
function thump(from: number, to: number, dur: number, vol: number, delay = 0) {
  tone(from, to, dur, "sine", vol, delay);
  tone(from * 2, to * 2, dur * 0.4, "triangle", vol * 0.25, delay);
}

/** Bunyi logam: beberapa nada tak harmonis yang hilang cepat */
function metal(base: number, dur: number, vol: number, delay = 0) {
  for (const [r, v] of [[1, 1], [2.76, 0.6], [5.4, 0.35], [8.93, 0.2]]) tone(base * r, base * r * 0.98, dur / r ** 0.3, "sine", vol * v, delay);
}

export const sfx = {
  /** Tik tajam saat kursor masuk ke tile atau kartu */
  hover() {
    const now = performance.now();
    if (now - lastHover < 45) return;
    lastHover = now;
    noise(0.025, 0.12, 6000, 4000, "highpass");
    tone(3200, 2600, 0.03, "square", 0.025);
  },
  /** Klik tombol: transien tegas + ketukan pendek */
  click() {
    noise(0.04, 0.3, 3500, 1800, "bandpass");
    thump(260, 120, 0.08, 0.35);
  },
  /** Ganti map: sapuan udara lalu hentakan */
  map() {
    noise(0.32, 0.22, 400, 4500, "bandpass");
    thump(140, 50, 0.4, 0.55, 0.22);
    metal(420, 0.35, 0.05, 0.22);
  },
  /** Lock in: tarikan naik, hentakan berat, dan dentang logam */
  lock() {
    noise(0.16, 0.25, 900, 7000, "bandpass");
    tone(160, 900, 0.14, "sawtooth", 0.07);
    thump(150, 42, 0.5, 0.9, 0.13);
    noise(0.09, 0.45, 2600, 900, "bandpass", 0.13);
    metal(610, 0.6, 0.09, 0.14);
  },
  /** Agent dikeluarkan: ketukan turun */
  remove() {
    noise(0.05, 0.25, 2200, 700, "bandpass");
    thump(320, 90, 0.18, 0.4);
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
// Dua progresi orisinal (2 bar per akor) yang dipakai bergantian: [bass, nada pad...] dalam nomor MIDI
const PROG = [
  [[38, 50, 53, 57, 60, 64], [34, 46, 50, 53, 57, 62], [43, 46, 50, 53, 57, 62], [45, 45, 50, 52, 57, 64]],
  [[38, 50, 53, 57, 62, 64], [41, 48, 53, 57, 60, 64], [36, 48, 52, 55, 59, 62], [45, 49, 52, 57, 61, 64]],
];
// Pola arpeggio berganti tiap putaran supaya tidak terdengar berulang
const ARPS = [[0, 2, 4, 3, 1, 4, 2, 5], [4, 3, 2, 0, 2, 3, 4, 5], [0, 4, 2, 5, 1, 3, 2, 4]];
// Bagian lagu per 8 bar: pad saja, + bass, + hi-hat & arpeggio, penuh, lalu jeda tipis
const SECTIONS = [
  { bass: false, hat: false, arp: false },
  { bass: true, hat: false, arp: false },
  { bass: true, hat: true, arp: true },
  { bass: true, hat: true, arp: true },
  { bass: false, hat: false, arp: true },
  { bass: true, hat: true, arp: false },
];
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
  f.frequency.setValueAtTime(900, t);
  f.frequency.linearRampToValueAtTime(2400, t + dur * 0.5);
  f.frequency.linearRampToValueAtTime(1100, t + dur);
  const g = a.createGain();
  g.gain.setValueAtTime(0.0001, t);
  g.gain.linearRampToValueAtTime(0.075, t + 1.6);
  g.gain.setValueAtTime(0.075, t + dur - 1.2);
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
  g.gain.setValueAtTime(0.007, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);
  s.connect(f).connect(g).connect(bus!);
  s.start(t);
}

// Menjadwalkan nada sedikit di depan agar tempo tetap rapi
function schedule() {
  const a = ctx!;
  // Setelah tab kembali aktif, jangan menumpuk nada yang tertinggal
  if (nextTime < a.currentTime - 0.2) nextTime = a.currentTime + 0.05;
  while (nextTime < a.currentTime + 0.4) {
    const bar = Math.floor(step / 4);
    const cycle = Math.floor(bar / 8);            // satu putaran = 8 bar
    const beat = step % 32;
    const prog = PROG[cycle % 2 === 1 && cycle % 4 !== 3 ? 1 : 0];
    const sec = SECTIONS[cycle % SECTIONS.length];
    const arp = ARPS[cycle % ARPS.length];
    const chord = prog[Math.floor(beat / 8)];
    if (beat % 8 === 0) pad(a, chord.slice(1), nextTime, BEAT * 8);
    if (sec.bass) {
      pluck(a, hz(chord[0]), nextTime, BEAT * 0.9, beat % 4 === 0 ? 0.16 : 0.1, "sine");
      pluck(a, hz(chord[0] + 12), nextTime, BEAT * 0.5, beat % 4 === 0 ? 0.04 : 0.025, "triangle");
    } else if (beat % 8 === 0) pluck(a, hz(chord[0]), nextTime, BEAT * 3, 0.13, "sine");
    if (sec.hat && beat % 2 === 1) hat(a, nextTime + BEAT / 2);
    if (sec.arp && beat % 2 === 1) {
      const pad = chord.length - 1;                 // jumlah nada pad (5)
      const n = chord[1 + (arp[(step >> 1) % arp.length] % pad)] + 12;
      pluck(a, hz(n), nextTime + BEAT / 2, BEAT * 1.4, 0.055, "triangle", true);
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
  // Coba langsung putar saat halaman dibuka. Browser biasanya menahan suara sampai ada
  // klik/tombol pertama; begitu itu terjadi, musik yang sudah disiapkan langsung jalan.
  if (on) startMusic();
  const first = () => {
    if (!on) return;
    if (ctx?.state === "suspended") void ctx.resume();
    startMusic();
  };
  const events = ["pointerdown", "pointerup", "keydown", "touchend"] as const;
  events.forEach((e) => addEventListener(e, first, { once: true }));
  const vis = () => {
    if (!ctx) return;
    if (document.hidden) void ctx.suspend();
    else if (on) { void ctx.resume(); if (playing) { clearInterval(timer); timer = window.setInterval(schedule, 100); } }
  };
  document.addEventListener("visibilitychange", vis);
  return () => {
    events.forEach((e) => removeEventListener(e, first));
    document.removeEventListener("visibilitychange", vis);
  };
}
