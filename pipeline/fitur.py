"""Mengubah komposisi menjadi situasi draft. Susunan 46 fiturnya sama dengan notebook 3."""
from itertools import combinations

import numpy as np

# Semua cara mengetahui 0-4 dari 5 agent: 1 + 5 + 10 + 10 + 5 = 31 situasi per komposisi
SITUASI = [c for k in range(5) for c in combinations(range(5), k)]


class Fitur:
    def __init__(self, agents, maps, peran, role):
        self.agents, self.maps, self.peran = list(agents), list(maps), list(peran)
        self.n_map, self.n_agent = len(maps), len(agents)
        self.role_idx = np.array([self.peran.index(role[a]) for a in self.agents])
        self._a = {a: i for i, a in enumerate(self.agents)}
        self._m = {m: i for i, m in enumerate(self.maps)}

    def buat_situasi(self, komp):
        """Mengembalikan (X, sisa). Baris ke-i milik komposisi ke-(i // 31)."""
        n, nm, na = len(komp), self.n_map, self.n_agent
        ag = np.array([[self._a[a] for a in baris] for baris in komp["agents"]]).reshape(n, 5)
        peta = np.array([self._m[m] for m in komp["Map"]], dtype=int)
        X = np.zeros((n * 31, nm + na + 1 + len(self.peran)), np.uint8)
        sisa = np.zeros((n * 31, na), bool)
        urut = np.arange(n)
        for j, tahu in enumerate(SITUASI):
            baris = urut * 31 + j
            X[baris, peta] = 1
            X[baris, nm + na] = len(tahu)
            for p in range(5):
                if p in tahu:
                    X[baris, nm + ag[:, p]] = 1
                    X[baris, nm + na + 1 + self.role_idx[ag[:, p]]] += 1
                else:
                    sisa[baris, ag[:, p]] = True
        return X, sisa

    def sudah_dipilih(self, X):
        return X[:, self.n_map:self.n_map + self.n_agent] > 0

    def jumlah_diketahui(self, X):
        return X[:, self.n_map + self.n_agent].astype(int)
