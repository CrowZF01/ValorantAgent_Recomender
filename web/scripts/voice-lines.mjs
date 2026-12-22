// Mengunduh voice line "lock in" tiap agent dari valorant-api.com ke public/audio/voice.
// Ini aset milik Riot Games; boleh dipakai di proyek fan non-komersial dengan
// disclaimer "Legal Jibber Jabber" (sudah ada di halaman How it works).
//
// Jalankan dari folder web:  npm run voices
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dir = join(root, "public", "audio", "voice");
const meta = JSON.parse(await readFile(join(root, "public", "model", "meta.json"), "utf8"));
const key = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");

const r = await fetch("https://valorant-api.com/v1/agents?isPlayableCharacter=true");
if (!r.ok) throw new Error(`valorant-api.com answered ${r.status}`);
const agents = (await r.json()).data;
await mkdir(dir, { recursive: true });

const missing = [];
for (const a of meta.agent) {
  const hit = agents.find((x) => key(x.displayName) === key(a.nama));
  const url = hit?.voiceLine?.mediaList?.[0]?.wave;
  if (!url) { missing.push(a.nama); continue; }
  const res = await fetch(url);
  if (!res.ok) { missing.push(a.nama); continue; }
  const buf = Buffer.from(await res.arrayBuffer());
  await writeFile(join(dir, `${a.nama}.wav`), buf);
  console.log(`voice  ${a.nama.padEnd(10)} ${(buf.length / 1024).toFixed(0)} KB`);
}
console.log(missing.length ? `\nNo voice line for: ${missing.join(", ")} (they lock in silently)` : "\nAll voice lines saved.");
