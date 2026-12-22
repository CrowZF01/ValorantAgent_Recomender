"""Model rekomendasi: Random Forest dengan bobot lebih besar untuk pertandingan terbaru.

Nilai di PENGATURAN dipilih pada 10 periode turnamen 2024-2025 (lihat pipeline/README.md),
tanpa melihat data 2026.
"""
from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import RandomForestClassifier


@dataclass(frozen=True)
class Pengaturan:
    waktu_paruh: float | None = 3.0   # bulan; bobot data menjadi setengah tiap 3 bulan. None = semua sama
    min_daun: int = 3
    n_pohon: int = 100
    benih: int = 42


PENGATURAN = Pengaturan()
PENGATURAN_LAMA = Pengaturan(waktu_paruh=None, min_daun=10)   # sama dengan 4_Valo_Model.ipynb


def bobot_waktu(bulan, sekarang, waktu_paruh):
    """Bobot tiap komposisi menurut umurnya, dengan rata-rata 1."""
    bulan = np.asarray(bulan, dtype=float)
    if waktu_paruh is None:
        return np.ones(len(bulan))
    umur = sekarang - bulan
    if (umur < 0).any():
        raise ValueError("Ada data latih yang lebih baru dari waktu acuan (kebocoran data)")
    w = 0.5 ** (umur / waktu_paruh)
    return w / w.mean()


def latih(fitur, komp, sekarang, atur=PENGATURAN):
    """Tiap pasangan (situasi, agent sisa) menjadi satu sampel latih."""
    X, sisa = fitur.buat_situasi(komp)
    baris, y = np.nonzero(sisa)
    w = np.repeat(bobot_waktu(komp["bulan"], sekarang, atur.waktu_paruh), 31)[baris]
    rf = RandomForestClassifier(n_estimators=atur.n_pohon, min_samples_leaf=atur.min_daun,
                                random_state=atur.benih, n_jobs=-1)
    return rf.fit(X[baris], y, sample_weight=w)


def skor_model(rf, fitur, X):
    """Probabilitas tiap agent (jumlah per baris = 1). Agent yang sudah dipilih bernilai 0."""
    P = np.zeros((len(X), fitur.n_agent))
    P[:, rf.classes_] = rf.predict_proba(X)
    P[fitur.sudah_dipilih(X)] = 0
    total = P.sum(axis=1, keepdims=True)
    return np.divide(P, total, out=np.zeros_like(P), where=total > 0)


def skor_populer(fitur, komp, X):
    """Pembanding sederhana: agent yang paling sering dipakai di map itu."""
    hitung = np.zeros((fitur.n_map, fitur.n_agent))
    for m, agents in zip(komp["Map"], komp["agents"]):
        for a in agents:
            hitung[fitur.maps.index(m), fitur.agents.index(a)] += 1
    S = hitung[X[:, :fitur.n_map].argmax(axis=1)] + 1.0
    S[fitur.sudah_dipilih(X)] = 0
    return S
