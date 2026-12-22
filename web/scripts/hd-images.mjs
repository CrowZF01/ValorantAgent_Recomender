// Mengunduh gambar agent dan map resolusi tinggi dari valorant-api.com
// lalu menyimpannya sebagai WebP di public/img.
//
// Jalankan dari folder web:  npm run images
//
// Hasil:
//   public/img/portraits/<agent>.webp   portrait penuh, tepi transparan dipotong, tinggi 1400 px
//   public/img/icons/<agent>.webp       ikon 256 px
//   public/img/maps/<map>.webp          splash 2560 px (dipakai di layar utama)
//   public/img/maps/thumb/<map>.webp    splash 480 px (dipakai di kartu map)
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import sharp from "sharp";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const out = (...p) => join(root, "public", "img", ...p);
const meta = JSON.parse(await readFile(join(root, "public", "model", "meta.json"), "utf8"));
const key = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");

async function json(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} answered ${r.status}`);
  return (await r.json()).data;
}
async function image(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} answered ${r.status}`);
  return Buffer.from(await r.arrayBuffer());
}
async function save(buf, file) {
  await mkdir(dirname(file), { recursive: true });
  await writeFile(file, buf);
}

for (const dir of [out("portraits"), out("icons"), out("maps", "thumb")]) await mkdir(dir, { recursive: true });

const apiAgents = await json("https://valorant-api.com/v1/agents?isPlayableCharacter=true");
const apiMaps = await json("https://valorant-api.com/v1/maps");
const missing = [];

for (const a of meta.agent) {
  const hit = apiAgents.find((x) => key(x.displayName) === key(a.nama));
  if (!hit?.fullPortrait) { missing.push(`agent ${a.nama}`); continue; }
  const full = await image(hit.fullPortrait);
  const portrait = await sharp(full).trim({ threshold: 1 }).resize({ height: 1400, withoutEnlargement: true })
    .webp({ quality: 88, alphaQuality: 90 }).toBuffer();
  await save(portrait, out("portraits", `${a.nama}.webp`));
  const icon = await sharp(await image(hit.displayIcon)).resize(256, 256, { fit: "cover" }).webp({ quality: 90 }).toBuffer();
  await save(icon, out("icons", `${a.nama}.webp`));
  console.log(`agent  ${a.nama.padEnd(10)} portrait ${(portrait.length / 1024).toFixed(0)} KB`);
}

for (const m of meta.map) {
  const hit = apiMaps.find((x) => key(x.displayName) === key(m.nama) && x.splash);
  if (!hit) { missing.push(`map ${m.nama}`); continue; }
  const splash = await image(hit.splash);
  const big = await sharp(splash).resize({ width: 2560, withoutEnlargement: true }).webp({ quality: 84 }).toBuffer();
  const small = await sharp(splash).resize({ width: 480 }).webp({ quality: 80 }).toBuffer();
  await save(big, out("maps", `${m.file}.webp`));
  await save(small, out("maps", "thumb", `${m.file}.webp`));
  console.log(`map    ${m.nama.padEnd(10)} splash ${(big.length / 1024).toFixed(0)} KB`);
}

if (missing.length) {
  console.log(`\nNot found on valorant-api.com, old images kept: ${missing.join(", ")}`);
} else {
  console.log("\nAll images updated.");
}
