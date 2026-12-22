"""Perintah: python -m pipeline periksa | evaluasi"""
import argparse

from . import data, evaluasi
from .fitur import Fitur


def main():
    p = argparse.ArgumentParser(prog="python -m pipeline")
    p.add_argument("perintah", choices=["periksa", "evaluasi"])
    p.add_argument("--mulai-tahun", type=int, default=2026, help="tahun pertama yang diuji (bawaan: 2026)")
    a = p.parse_args()

    agents, maps, peran, role = data.baca_meta()
    komp = data.periksa(data.baca_komposisi(), agents, maps)
    print(f"{len(komp)} komposisi, {komp['Tournament'].nunique()} turnamen, "
          f"{len(agents)} agent, {len(maps)} map: lolos pemeriksaan")
    if a.perintah == "evaluasi":
        fitur = Fitur(agents, maps, peran, role)
        hasil = evaluasi.evaluasi_berjalan(komp, fitur, mulai=a.mulai_tahun * 12)
        tujuan = data.AKAR / "hasil" / "evaluasi_berjalan.csv"
        hasil.round(4).to_csv(tujuan, index=False)
        print("\n" + evaluasi.ringkas(hasil).to_string())
        print(f"\nRincian per periode: {tujuan.relative_to(data.AKAR)}")


if __name__ == "__main__":
    main()
