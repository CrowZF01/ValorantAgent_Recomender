"""Menghitung semua jawaban di awal menjadi file statis, sehingga website tidak butuh server model.

Isi folder keluaran:
  meta.json             agent, peran, map, tanggal data, dan akurasi
  skor/<map>.bin.gz     skor semua kombinasi 0-4 agent (format di bawah)
  komposisi/<map>.json  komposisi pro terbaru, untuk alasan dan contoh pertandingan

Format skor: satu byte per nilai, disusun per agent (semua kombinasi agent 0, lalu agent 1, dst.)
karena lebih kecil setelah dikompresi. Letak = nomor agent * jumlah kombinasi + nomor kombinasi.
Nilai asli = (byte / 128) ** 2.
Nomor kombinasi a < b < c < d (nomor agent) dengan k anggota:
  awal[k] + C(a, 1) + C(b, 2) + C(c, 3) + C(d, 4)      awal[k] = jumlah kombinasi yang lebih kecil dari k
"""
import gzip
import json
from datetime import datetime, timezone
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

from . import data, model

SKALA = 128           # akar kuadrat menjaga ketelitian untuk nilai kecil
JENDELA_BULAN = 6     # komposisi yang ditampilkan sebagai bukti
MAP_AKTIF_BULAN = 3   # map dianggap aktif bila dimainkan dalam rentang ini


def nama_file(nama):
    return nama.lower().replace(" ", "-")


def nomor_kombinasi(agen, n_agent):
    """Nomor baris untuk sekumpulan nomor agent (urutan bebas)."""
    agen = sorted(agen)
    awal = sum(comb(n_agent, k) for k in range(len(agen)))
    return awal + sum(comb(a, i + 1) for i, a in enumerate(agen))


def semua_kombinasi(n_agent):
    """Semua kombinasi 0-4 agent, diurutkan menurut nomor_kombinasi."""
    hasil = []
    for k in range(5):
        hasil += sorted(combinations(range(n_agent), k), key=lambda c: c[::-1])
    return hasil


def fitur_kombinasi(fitur, kombinasi, i_map):
    nm, na = fitur.n_map, fitur.n_agent
    X = np.zeros((len(kombinasi), nm + na + 1 + len(fitur.peran)), np.uint8)
    X[:, i_map] = 1
    for i, c in enumerate(kombinasi):
        X[i, nm + na] = len(c)
        for a in c:
            X[i, nm + a] = 1
            X[i, nm + na + 1 + fitur.role_idx[a]] += 1
    return X


def ke_byte(P):
    return np.round(np.sqrt(P) * SKALA).astype(np.uint8)


def pertandingan(akar=data.AKAR, tahun=data.TAHUN):
    """Hasil tiap map: siapa menang dan skornya."""
    s = pd.concat([data._baca_csv(akar, t, "matches", "maps_scores.csv") for t in tahun], ignore_index=True)
    # Kolom Team A/B kadang memakai nama yang salah (NRG tercatat "Mega Minors"), jadi pakai Match Name
    nama = s["Match Name"].str.split(" vs ", n=1, expand=True)
    s["nama_a"], s["nama_b"] = nama[0], nama[1]
    return s


def komposisi_terbaru(komp, skor, fitur, i_map):
    """Daftar [tim, lawan, skor tim, skor lawan, nomor turnamen, tahap, [5 agent]], terbaru lebih dulu."""
    kunci = ["Tournament", "Stage", "Match Type", "Match Name", "Map"]
    k = komp[(komp["Map"] == fitur.maps[i_map]) & (komp["bulan"] > komp["bulan"].max() - JENDELA_BULAN)]
    g = k.merge(skor, on=kunci, how="left", validate="many_to_one")
    turnamen, baris = [], []
    for r in g.sort_values("bulan", ascending=False, kind="stable").to_dict("records"):
        if r["Team"] not in (r["Team A"], r["Team B"]):
            raise data.DataTidakValid(f"Skor tidak ditemukan: {r['Team']} di {r['Match Name']}, {r['Map']}")
        if r["Tournament"] not in turnamen:
            turnamen.append(r["Tournament"])
        sisi = (("nama_a", "Team A Score"), ("nama_b", "Team B Score"))
        kita, lawan = sisi if r["Team"] == r["Team A"] else sisi[::-1]
        baris.append([r[kita[0]], r[lawan[0]], int(r[kita[1]]), int(r[lawan[1]]),
                      turnamen.index(r["Tournament"]), f"{r['Stage']}, {r['Match Type']}",
                      sorted(fitur.agents.index(a) for a in r["agents"])])
    return {"turnamen": turnamen, "komposisi": baris}


def ekspor(komp, fitur, tujuan, akurasi=None, lapor=print):
    """Melatih model akhir pada semua data, lalu menulis file untuk website."""
    tujuan = Path(tujuan)
    (tujuan / "skor").mkdir(parents=True, exist_ok=True)
    (tujuan / "komposisi").mkdir(exist_ok=True)
    terakhir = float(komp["bulan"].max())
    rf = model.latih(fitur, komp, terakhir)
    kombinasi = semua_kombinasi(fitur.n_agent)
    skor_map = pertandingan()

    daftar_map = []
    for i, nama in enumerate(fitur.maps):
        P = model.skor_model(rf, fitur, fitur_kombinasi(fitur, kombinasi, i))
        # mtime=0 agar file tidak berubah bila isinya sama
        isi = gzip.compress(ke_byte(P).T.tobytes(), 9, mtime=0)
        (tujuan / "skor" / f"{nama_file(nama)}.bin.gz").write_bytes(isi)
        bukti = komposisi_terbaru(komp, skor_map, fitur, i)
        (tujuan / "komposisi" / f"{nama_file(nama)}.json").write_text(
            json.dumps(bukti, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        di_map = komp[komp["Map"] == nama]
        daftar_map.append({"nama": nama, "file": nama_file(nama),
                           "aktif": bool(di_map["bulan"].max() > terakhir - MAP_AKTIF_BULAN),
                           "komposisi": len(di_map), "terbaru": len(bukti["komposisi"])})
        lapor(f"{nama}: {len(isi) / 1024:.0f} KB, {len(bukti['komposisi'])} komposisi terbaru")

    pakai = pd.Series([a for baris in komp["agents"] for a in baris]).value_counts()
    meta = {
        "dibuat": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "turnamen_terakhir": sorted(komp.loc[komp["bulan"] == terakhir, "Tournament"].unique()),
        "jumlah_komposisi": len(komp),
        "jendela_bulan": JENDELA_BULAN,
        "skala": SKALA,
        "agent": [{"nama": a, "peran": fitur.peran[fitur.role_idx[i]], "dipakai": int(pakai.get(a, 0))}
                  for i, a in enumerate(fitur.agents)],
        "map": daftar_map,
        "akurasi": akurasi,
    }
    (tujuan / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return rf, meta
