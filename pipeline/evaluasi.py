"""Evaluasi berjalan: latih sampai periode sebelumnya, uji pada periode berikutnya, lalu ulangi."""
import numpy as np
import pandas as pd

from . import model

METRIK = ["top1", "top3", "top1_sisa1", "top3_sisa1"]


def ukur(skor, sisa, fitur, X):
    """top1/top3 = tebakan benar di antara 1/3 agent teratas. *_sisa1 = hanya saat tinggal 1 slot."""
    urut = np.argsort(-skor, axis=1, kind="stable")[:, :3]
    kena = np.take_along_axis(sisa, urut, axis=1)
    satu = fitur.jumlah_diketahui(X) == 4
    t1, t3 = kena[:, 0], kena.any(axis=1)
    return dict(zip(METRIK, (t1.mean(), t3.mean(), t1[satu].mean(), t3[satu].mean())))


def evaluasi_berjalan(komp, fitur, mulai, sampai=None, lapor=print):
    """Membandingkan model lama dan baru pada setiap periode dari `mulai` (satuan bulan)."""
    hasil = []
    awal = komp[komp["bulan"] < mulai]
    lama_beku = model.latih(fitur, awal, mulai, model.PENGATURAN_LAMA)   # tidak pernah diperbarui
    for t in sorted(b for b in komp["bulan"].unique() if b >= mulai and (sampai is None or b < sampai)):
        latih, uji = komp[komp["bulan"] < t], komp[komp["bulan"] == t]
        X, sisa = fitur.buat_situasi(uji)
        kandidat = {
            "terpopuler per map": model.skor_populer(fitur, latih, X),
            "lama, tanpa pembaruan": model.skor_model(lama_beku, fitur, X),
            "lama, dilatih ulang": model.skor_model(
                model.latih(fitur, latih, t, model.PENGATURAN_LAMA), fitur, X),
            "baru": model.skor_model(model.latih(fitur, latih, t), fitur, X),
        }
        for nama, skor in kandidat.items():
            hasil.append({"bulan": t, "komposisi": len(uji), "model": nama, **ukur(skor, sisa, fitur, X)})
        lapor(f"periode {int(t // 12)}-{t % 12:04.1f}: {len(uji)} komposisi selesai")
    return pd.DataFrame(hasil)


def ringkas(hasil):
    """Rata-rata tertimbang jumlah komposisi, dalam persen."""
    def rata(g):
        return pd.Series({m: np.average(g[m], weights=g["komposisi"]) * 100 for m in METRIK})
    return pd.DataFrame({n: rata(g) for n, g in hasil.groupby("model", sort=False)}).T.round(1)


def boleh_terbit(baru, tayang, populer, toleransi=0.01):
    """Syarat terbit dari plan.md. Mengembalikan (boleh, alasan)."""
    if baru["top3"] <= populer["top3"]:
        return False, "tidak mengalahkan tebakan terpopuler per map"
    if baru["top3"] < tayang["top3"] - toleransi:
        return False, f"Top-3 turun {100 * (tayang['top3'] - baru['top3']):.1f} poin dari model yang tayang"
    return True, "lolos"
