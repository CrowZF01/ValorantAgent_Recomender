"""Perintah: python -m pipeline periksa | evaluasi | ekspor"""
import argparse

import pandas as pd

from . import data, evaluasi, ekspor
from .fitur import Fitur


def main():
    p = argparse.ArgumentParser(prog="python -m pipeline")
    p.add_argument("perintah", choices=["periksa", "evaluasi", "ekspor"])
    p.add_argument("--mulai-tahun", type=int, default=2026, help="tahun pertama yang diuji (bawaan: 2026)")
    a = p.parse_args()

    agents, maps, peran, role = data.baca_meta()
    komp = data.periksa(data.baca_komposisi(), agents, maps)
    print(f"{len(komp)} komposisi, {komp['Tournament'].nunique()} turnamen, "
          f"{len(agents)} agent, {len(maps)} map: lolos pemeriksaan")
    fitur = Fitur(agents, maps, peran, role)
    tujuan = data.AKAR / "hasil" / "evaluasi_berjalan.csv"
    if a.perintah == "evaluasi":
        hasil = evaluasi.evaluasi_berjalan(komp, fitur, mulai=a.mulai_tahun * 12)
        hasil.round(4).to_csv(tujuan, index=False)
        print("\n" + evaluasi.ringkas(hasil).to_string())
        print(f"\nRincian per periode: {tujuan.relative_to(data.AKAR)}")
    if a.perintah == "ekspor":
        if not tujuan.exists():
            p.error("jalankan `python -m pipeline evaluasi` dulu, supaya akurasinya ikut diekspor")
        ringkasan = evaluasi.ringkas(pd.read_csv(tujuan))
        folder = data.AKAR / "web" / "public" / "model"
        ekspor.ekspor(komp, fitur, folder, akurasi=ringkasan.to_dict(orient="index"))
        print(f"\nFile website: {folder.relative_to(data.AKAR)}")


if __name__ == "__main__":
    main()
