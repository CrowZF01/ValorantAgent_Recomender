import numpy as np
import pandas as pd
import pytest

from pipeline import data, ekspor, evaluasi, model
from pipeline.fitur import Fitur

AGENTS = ["jett", "omen", "sova", "cypher", "raze", "viper", "fade"]
ROLE = dict(zip(AGENTS, ["Duelist", "Controller", "Initiator", "Sentinel", "Duelist", "Controller", "Initiator"]))
PERAN = ["Duelist", "Initiator", "Controller", "Sentinel"]
MAPS = ["Ascent", "Bind"]


@pytest.fixture
def fitur():
    return Fitur(AGENTS, MAPS, PERAN, ROLE)


def komposisi(*baris):
    return pd.DataFrame([{"Tournament": "T", "Stage": "S", "Match Type": "R", "Match Name": f"M{i}", "Map": m,
                          "Team": "A", "agents": a, "bulan": b} for i, (m, a, b) in enumerate(baris)])


A = ["jett", "omen", "sova", "cypher", "raze"]
B = ["jett", "viper", "fade", "cypher", "raze"]


def test_situasi_lengkap_dan_konsisten(fitur):
    X, sisa = fitur.buat_situasi(komposisi(("Bind", A, 1), ("Ascent", B, 1)))
    assert X.shape == (62, 2 + 7 + 1 + 4)
    tahu = fitur.sudah_dipilih(X)
    assert not (tahu & sisa).any()                              # jawaban tidak pernah bocor ke fitur
    assert ((tahu | sisa).sum(axis=1) == 5).all()
    assert (fitur.jumlah_diketahui(X) == tahu.sum(axis=1)).all()
    assert (X[:, -4:].sum(axis=1) == tahu.sum(axis=1)).all()    # hitungan peran cocok
    assert X[:31, 1].all() and X[31:, 0].all()


def test_bobot_waktu():
    w = model.bobot_waktu([0, 3, 6], 6, 3)
    assert w[2] / w[1] == pytest.approx(2) and w[1] / w[0] == pytest.approx(2)
    assert w.mean() == pytest.approx(1)
    assert (model.bobot_waktu([0, 5], 6, None) == 1).all()
    with pytest.raises(ValueError):
        model.bobot_waktu([7], 6, 3)                            # data masa depan ditolak


def test_model_condong_ke_data_baru(fitur):
    komp = komposisi(*[("Bind", A, 0)] * 30, *[("Bind", B, 12)] * 30)
    X, _ = fitur.buat_situasi(komposisi(("Bind", B, 12)))
    P = model.skor_model(model.latih(fitur, komp, 13), fitur, X[:1])
    assert P[0, AGENTS.index("viper")] > P[0, AGENTS.index("omen")]
    assert P.sum() == pytest.approx(1)


def test_agent_terpilih_tidak_direkomendasikan(fitur):
    komp = komposisi(*[("Bind", A, 0)] * 20)
    X, _ = fitur.buat_situasi(komp[:1])
    P = model.skor_model(model.latih(fitur, komp, 1), fitur, X)
    assert (P[fitur.sudah_dipilih(X)] == 0).all()


@pytest.mark.parametrize("rusak, pesan", [
    (komposisi(("Bind", ["jett"] * 5, 1)), "5 agent berbeda"),
    (komposisi(("Bind", A[:4] + ["baru"], 1)), "agent tidak dikenal"),
    (komposisi(("MapBaru", A, 1)), "map tidak dikenal"),
    (pd.concat([komposisi(("Bind", A, 1))] * 2), "dua kali"),
])
def test_data_rusak_ditolak(rusak, pesan):
    with pytest.raises(data.DataTidakValid, match=pesan):
        data.periksa(rusak, AGENTS, MAPS)


def test_data_berkurang_ditolak():
    with pytest.raises(data.DataTidakValid, match="turun"):
        data.periksa(komposisi(("Bind", A, 1)), AGENTS, MAPS, minimal=2)


def test_syarat_terbit():
    pop = {"top3": .78}
    assert evaluasi.boleh_terbit({"top3": .87}, {"top3": .875}, pop)[0]
    assert not evaluasi.boleh_terbit({"top3": .85}, {"top3": .87}, pop)[0]
    assert not evaluasi.boleh_terbit({"top3": .77}, {"top3": .77}, pop)[0]


@pytest.mark.skipif(not (data.AKAR / "vct_2026").exists(), reason="data mentah tidak tersedia")
def test_sama_dengan_hasil_notebook():
    komp = data.baca_komposisi()
    lama = pd.read_csv(data.AKAR / "hasil" / "komposisi_valid_2023_2026.csv", keep_default_na=False)
    lama = lama[(lama["Stage"] != "Showmatch") & (lama["Match Type"] != "All-Star Match")]
    # Dataset Kaggle terus bertambah dan kadang mengganti nama tim (mis. "NRG Esports" -> "NRG"),
    # jadi yang dicek: setiap komposisi dari notebook masih ada di data baru, di turnamen,
    # tahap, dan map yang sama, dengan 5 agent yang sama. Data baru boleh lebih banyak.
    from collections import Counter
    kunci = ["Tournament", "Stage", "Match Type", "Map"]
    hitung = lambda d, ag: Counter(zip(*(d[k] for k in kunci), ag.map(lambda a: tuple(sorted(a)))))
    baru = hitung(komp, komp["agents"])
    lama_c = hitung(lama, lama["agents"].str.split("|"))
    hilang = sum((lama_c - baru).values())
    assert hilang <= 0.01 * len(lama), f"{hilang} komposisi notebook tidak ada lagi di data"


def test_nomor_kombinasi_sesuai_urutan():
    semua = ekspor.semua_kombinasi(29)
    assert len(semua) == 27841
    assert [ekspor.nomor_kombinasi(c, 29) for c in semua] == list(range(27841))
    assert ekspor.nomor_kombinasi([5, 2], 29) == ekspor.nomor_kombinasi([2, 5], 29)


def test_skor_ekspor_sama_dengan_model(fitur):
    komp = komposisi(*[("Bind", A, 0)] * 20, *[("Bind", B, 3)] * 20)
    rf = model.latih(fitur, komp, 3)
    X, _ = fitur.buat_situasi(komp[-1:])
    kombinasi = ekspor.semua_kombinasi(fitur.n_agent)
    Xk = ekspor.fitur_kombinasi(fitur, kombinasi, MAPS.index("Bind"))
    nomor = [ekspor.nomor_kombinasi(np.flatnonzero(b), fitur.n_agent) for b in fitur.sudah_dipilih(X)]
    assert (Xk[nomor] == X).all()
    P = model.skor_model(rf, fitur, Xk)
    assert np.abs((ekspor.ke_byte(P) / ekspor.SKALA) ** 2 - P).max() < 0.009
