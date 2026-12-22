"use client";
// Efek suara UI yang dibuat langsung dengan Web Audio (tanpa file),
// ditambah voice line agent saat lock in bila file-nya ada di public/audio/voice.
// Suara baru bisa diputar setelah pengguna pertama kali klik/tekan tombol (aturan browser).

const KEY = "vlr-sound";
let ctx: AudioContext | null = null;
let master: GainNode | null = null;
let on = true;
const listeners = new Set<(v: boolean) => void>();
let lastHover = 0;
let voice: HTMLAudioElement | null = null;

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
  /** Voice line agent; diam saja bila file tidak ada */
  voice(agent: string) {
    if (!on) return;
    try {
      voice?.pause();
      voice = new Audio(`/audio/voice/${agent}.wav`);
      voice.volume = 0.55;
      void voice.play().catch(() => {});
    } catch { /* tidak ada file atau diblokir */ }
  },
};

export function soundOn() { return on; }
export function setSound(v: boolean) {
  on = v;
  try { localStorage.setItem(KEY, v ? "on" : "off"); } catch { /* abaikan */ }
  if (!v) voice?.pause();
  listeners.forEach((f) => f(v));
  if (v) sfx.click();
}
export function onSound(f: (v: boolean) => void) {
  listeners.add(f);
  return () => { listeners.delete(f); };
}
