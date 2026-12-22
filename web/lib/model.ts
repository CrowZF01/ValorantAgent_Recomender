// Membaca file hasil `python -m pipeline ekspor`. Formatnya dijelaskan di pipeline/ekspor.py.
export type Role = "Duelist" | "Initiator" | "Controller" | "Sentinel";
export const ROLES: Role[] = ["Duelist", "Initiator", "Controller", "Sentinel"];
export type Agent = { nama: string; peran: Role; dipakai: number };
export type MapInfo = { nama: string; file: string; aktif: boolean; komposisi: number; terbaru: number };
export type Accuracy = { top1: number; top3: number; top1_sisa1: number; top3_sisa1: number };
export type Meta = {
  dibuat: string; turnamen_terakhir: string[]; jumlah_komposisi: number; jendela_bulan: number; skala: number;
  agent: Agent[]; map: MapInfo[]; akurasi: Record<string, Accuracy> | null;
};
// [tim, lawan, skor tim, skor lawan, nomor turnamen, tahap, nomor agent]
export type ProComp = [string, string, number, number, number, string, number[]];
export type Evidence = { turnamen: string[]; komposisi: ProComp[] };

const choose = (n: number, k: number) => {
  if (k < 0 || k > n) return 0;
  let r = 1;
  for (let i = 0; i < k; i++) r = (r * (n - i)) / (i + 1);
  return Math.round(r);
};

export function comboCount(n: number) {
  return [0, 1, 2, 3, 4].reduce((s, k) => s + choose(n, k), 0);
}

export function comboIndex(ids: number[], n: number) {
  const a = [...ids].sort((x, y) => x - y);
  let idx = 0;
  for (let k = 0; k < a.length; k++) idx += choose(n, k);
  a.forEach((v, i) => (idx += choose(v, i + 1)));
  return idx;
}

export async function loadMeta(): Promise<Meta> {
  const r = await fetch("/model/meta.json");
  if (!r.ok) throw new Error("The model files are missing. Run `python -m pipeline ekspor` first.");
  return r.json();
}

async function gunzip(buf: ArrayBuffer) {
  const b = new Uint8Array(buf);
  // Beberapa server sudah membuka kompresinya sendiri
  if (b[0] !== 0x1f || b[1] !== 0x8b) return b;
  const stream = new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

const cache = new Map<string, Promise<[Uint8Array, Evidence]>>();
export function loadMap(file: string) {
  if (!cache.has(file)) {
    cache.set(
      file,
      Promise.all([
        fetch(`/model/skor/${file}.bin.gz`).then((r) => r.arrayBuffer()).then(gunzip),
        fetch(`/model/komposisi/${file}.json`).then((r) => r.json() as Promise<Evidence>),
      ]),
    );
  }
  return cache.get(file)!;
}

/** Peluang tiap agent menjadi pilihan berikutnya, diberi lineup saat ini. */
export function scores(bytes: Uint8Array, picks: number[], n: number, skala: number) {
  const total = comboCount(n);
  const row = comboIndex(picks, n);
  return Array.from({ length: n }, (_, a) => (picks.includes(a) ? 0 : (bytes[a * total + row] / skala) ** 2));
}

export function displayName(id: string) {
  if (id === "kayo") return "KAY/O";
  return id.charAt(0).toUpperCase() + id.slice(1);
}
