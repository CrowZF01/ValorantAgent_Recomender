"""Modul bersama untuk notebook (03) dan aplikasi (app.py).

Isinya mengikuti Bagian E proposal:
  - TambahFiturMap : fitur kandidat "pick rate dan win rate agent pada map tersebut" (E.i)
  - skor_gabungan  : aturan keseimbangan peran dan skor akhir berbobot (E.iv langkah 3 dan 4)
  - isi_lineup     : mengisi slot kosong satu per satu sampai 5 agent (E.iv langkah 5)
Dipakai oleh notebook dan aplikasi supaya logikanya identik.
"""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

# Aturan peran dari hasil EDA:
#   Controller ada di 100% komposisi, Initiator ~99,8%, hanya ~1,7% tanpa Duelist -> WAJIB
#   Sentinel tidak ada di ~22,9% komposisi -> OPSIONAL
#   Komposisi pro tidak pernah memuat 3 Duelist atau lebih -> batas maksimum 2
PERAN_WAJIB = ["Controller", "Initiator", "Duelist"]
MAKS_PERAN = {"Duelist": 2}


class TambahFiturMap(BaseEstimator, TransformerMixin):
    """Menambah fitur pick rate dan win rate semua agent pada map terpilih, lalu (opsional) memilih kolom tertentu.

    Input harus berupa fitur dasar (map, agent terpilih, jumlah diketahui, hitungan peran).
    Matriks pick_rate dan win_rate berukuran (jumlah map x jumlah agent) dan dihitung dari data latih saja.
    """
    def __init__(self, n_dasar=46, n_map=12, pick_rate=None, win_rate=None, idx=None):
        self.n_dasar = n_dasar
        self.n_map = n_map
        self.pick_rate = pick_rate
        self.win_rate = win_rate
        self.idx = idx

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = np.asarray(X)
        m = X[:, :self.n_map].argmax(axis=1)
        gab = np.hstack([X[:, :self.n_dasar], self.pick_rate[m], self.win_rate[m]]).astype(np.float32)
        return gab if self.idx is None else gab[:, self.idx]


def proba_penuh(model, X, n_agent):
    """Probabilitas model untuk semua agent (agent yang tidak dikenal model mendapat 0)."""
    P = np.zeros((len(X), n_agent))
    P[:, model.classes_] = model.predict_proba(X)
    return P


def _skala(M, boleh):
    """Skala 0-1 per baris, hanya di antara kandidat yang diizinkan."""
    lo = np.where(boleh, M, np.inf).min(axis=1, keepdims=True)
    hi = np.where(boleh, M, -np.inf).max(axis=1, keepdims=True)
    rng = hi - lo
    return np.where(rng > 0, (M - lo) / np.where(rng > 0, rng, 1.0), 0.0)


def skor_gabungan(P, X, n_map, n_agent, role_idx, peran, wr_halus, n_main, alpha, min_match, aturan_peran,
                  peran_wajib=PERAN_WAJIB, maks_peran=MAKS_PERAN):
    """Skor akhir tiap agent untuk tiap situasi (baris X). Agent yang tidak boleh direkomendasikan bernilai -inf.

    1) agent yang sudah dipilih tidak boleh direkomendasikan lagi
    2) aturan peran (bila aktif): peran yang sudah mencapai batas maksimum disingkirkan,
       peran WAJIB yang masih kosong diprioritaskan saat sisa slot <= jumlah peran wajib yang kosong
    3) skor = (1 - alpha) * skor model + alpha * win rate halus di map itu (keduanya diskalakan 0-1 di antara kandidat).
       Win rate hanya dipakai bila agent dimainkan minimal `min_match` kali di map itu, selain itu dianggap netral (0,5).
    Mengembalikan (skor, probabilitas model ternormalisasi di antara kandidat, win rate yang dipakai).
    """
    X = np.asarray(X)
    NM, NA = n_map, n_agent
    sudah = X[:, NM:NM + NA] > 0
    k = X[:, NM + NA].astype(int)
    hitung = X[:, NM + NA + 1:NM + NA + 1 + len(peran)].astype(int)
    m = X[:, :NM].argmax(axis=1)

    boleh = ~sudah
    if aturan_peran:
        for nama, batas in maks_peran.items():
            j = peran.index(nama)
            penuh = hitung[:, j] >= batas
            boleh = boleh & ~(penuh[:, None] & (role_idx[None, :] == j))

    Pm = np.where(boleh, P, 0.0)
    tot = Pm.sum(axis=1, keepdims=True)
    Pn = np.divide(Pm, tot, out=np.zeros_like(Pm), where=tot > 0)
    WR = np.where(n_main[m] >= min_match, wr_halus[m], 0.5)

    skor = (1 - alpha) * _skala(Pn, boleh) + alpha * _skala(WR, boleh)

    if aturan_peran:
        sisa = 5 - k
        kosong = np.stack([hitung[:, peran.index(p)] == 0 for p in peran_wajib], axis=1)
        n_kosong = kosong.sum(axis=1)
        prioritas = (n_kosong > 0) & (sisa <= n_kosong)
        bonus = np.zeros_like(boleh)
        for c, p in enumerate(peran_wajib):
            j = peran.index(p)
            bonus |= (prioritas & kosong[:, c])[:, None] & (role_idx[None, :] == j)
        skor = skor + 10.0 * bonus

    return np.where(boleh, skor, -np.inf), Pn, WR


def isi_lineup(fn_skor, X, n_map, n_agent, role_idx):
    """Mengisi slot kosong satu per satu dengan agent berskor tertinggi sampai 5 agent.

    fn_skor(X_aktif) harus mengembalikan matriks skor (baris = situasi, kolom = agent, -inf bila tidak boleh).
    Mengembalikan salinan X yang sudah berisi 5 agent per baris.
    """
    X = np.array(X, copy=True)
    NM, NA = n_map, n_agent
    for _ in range(5):
        aktif = np.where(X[:, NM + NA] < 5)[0]
        if len(aktif) == 0:
            break
        S = fn_skor(X[aktif])
        a = S.argmax(axis=1)
        X[aktif, NM + a] = 1
        X[aktif, NM + NA] += 1
        X[aktif, NM + NA + 1 + role_idx[a]] += 1
    return X


def peran_seimbang(X, n_map, n_agent, peran, peran_wajib=PERAN_WAJIB, maks_peran=MAKS_PERAN):
    """True bila komposisi memenuhi aturan: semua peran wajib ada dan tidak ada peran melebihi batas maksimum."""
    X = np.asarray(X)
    hitung = X[:, n_map + n_agent + 1:n_map + n_agent + 1 + len(peran)].astype(int)
    ok = np.ones(len(X), dtype=bool)
    for p in peran_wajib:
        ok &= hitung[:, peran.index(p)] >= 1
    for p, b in maks_peran.items():
        ok &= hitung[:, peran.index(p)] <= b
    return ok
