"""Membaca data VCT mentah menjadi komposisi 5 agent, lalu memeriksanya.

Satu baris = satu tim di satu map. Data yang tidak lolos pemeriksaan membuat pipeline berhenti,
supaya data rusak tidak pernah sampai ke model.
"""
import json
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parent.parent
KUNCI = ["Tournament", "Stage", "Match Type", "Match Name", "Map", "Team"]
TAHUN = (2023, 2024, 2025, 2026)


class DataTidakValid(ValueError):
    """Data gagal diperiksa. Pesannya memuat semua masalah yang ditemukan."""


# Map dan agent yang rilis setelah notebook 3 dibuat. Ditambahkan di belakang daftar lama,
# supaya hasil/meta_model.json (dipakai app.py dan model lama) tidak perlu diubah.
# Tulis persis seperti di data mentah; agent baru diberi perannya.
MAP_BARU = ["Summit"]
AGENT_BARU = {}   # contoh: {"hush": "Duelist"}


def baca_meta(akar=AKAR):
    """Daftar agent, map, dan peran dari hasil notebook 3, ditambah MAP_BARU dan AGENT_BARU."""
    meta = json.loads((Path(akar) / "hasil" / "meta_model.json").read_text(encoding="utf-8"))
    maps = meta["MAPS"] + [m for m in MAP_BARU if m not in meta["MAPS"]]
    agents = meta["AGENTS"] + [a for a in AGENT_BARU if a not in meta["AGENTS"]]
    role = {**meta["ROLE"], **AGENT_BARU}
    return agents, maps, meta["PERAN"], role


def baca_kalender(path=Path(__file__).with_name("kalender.json")):
    """Turnamen -> urutan waktu dalam satuan bulan (tahun * 12 + bulan)."""
    isi = json.loads(Path(path).read_text(encoding="utf-8"))
    return {t["turnamen"]: t["tahun"] * 12 + t["bulan"] for t in isi["turnamen"]}


def _baca_csv(akar, tahun, sub, nama):
    # keep_default_na=False: ada pemain dengan nama "nan" yang bukan data kosong
    return pd.read_csv(Path(akar) / f"vct_{tahun}" / sub / nama,
                       keep_default_na=False, na_values=[""], low_memory=False)


def baca_komposisi(akar=AKAR, tahun=TAHUN, kalender=None):
    """Menyusun komposisi dari overview.csv. Showmatch dibuang karena bukan pertandingan serius."""
    kalender = baca_kalender() if kalender is None else kalender
    bagian = []
    for t in tahun:
        df = _baca_csv(akar, t, "matches", "overview.csv")
        df = df[(df["Side"] == "both") & (df["Map"] != "All Maps")]
        df = df[(df["Stage"] != "Showmatch") & (df["Match Type"] != "All-Star Match")]
        bagian.append(df)
    pemain = pd.concat(bagian, ignore_index=True)
    pemain["Agents"] = pemain["Agents"].astype(str)
    komp = pemain.groupby(KUNCI, sort=True)["Agents"].agg(list).reset_index(name="agents")

    lengkap = komp["agents"].str.len() == 5       # tim dengan data pemain tidak lengkap dilewati
    komp = komp[lengkap].reset_index(drop=True)

    asing = sorted(set(komp["Tournament"]) - set(kalender))
    if asing:
        raise DataTidakValid(f"Turnamen belum ada di pipeline/kalender.json: {asing}")
    komp["bulan"] = komp["Tournament"].map(kalender)
    return komp.sort_values("bulan", kind="stable").reset_index(drop=True)


def periksa(komp, agents, maps, minimal=0):
    """Melempar DataTidakValid bila ada masalah. `minimal` = jumlah komposisi versi sebelumnya."""
    masalah = []
    if len(komp) < minimal:
        masalah.append(f"jumlah komposisi turun dari {minimal} ke {len(komp)}")
    ganda = komp["agents"].map(lambda a: len(a) != 5 or len(set(a)) != 5)
    if ganda.any():
        masalah.append(f"{int(ganda.sum())} komposisi tidak berisi 5 agent berbeda")
    agent_asing = sorted({a for baris in komp["agents"] for a in baris} - set(agents))
    if agent_asing:
        masalah.append(f"agent tidak dikenal: {agent_asing}")
    map_asing = sorted(set(komp["Map"]) - set(maps))
    if map_asing:
        masalah.append(f"map tidak dikenal: {map_asing}")
    kembar = int(komp.duplicated(KUNCI).sum())
    if kembar:
        masalah.append(f"{kembar} komposisi tercatat dua kali")
    if masalah:
        raise DataTidakValid("; ".join(masalah))
    return komp
