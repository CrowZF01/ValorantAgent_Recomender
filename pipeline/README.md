# Pipeline model

Menggantikan alur notebook 2-4 untuk pelatihan rutin. Notebook, `rekomendasi.py`, dan `app.py` tidak diubah.

## Menjalankan

Dari folder utama proyek:

```bash
pip install -r requirements.txt pytest
python -m pipeline periksa     # baca dan periksa data mentah
python -m pipeline evaluasi    # uji ulang semua periode 2026 (beberapa menit)
python -m pytest               # tes
```

## Hasil pada data 2026

Tiap periode diuji dengan model yang hanya melihat periode sebelumnya. Total 1.772 komposisi, dalam persen.

| Model | Top-1 | Top-3 | Top-1, sisa 1 slot | Top-3, sisa 1 slot |
|---|---|---|---|---|
| Terpopuler per map | 59,1 | 79,5 | 32,8 | 52,1 |
| Lama, tanpa pembaruan | 64,5 | 85,3 | 46,9 | 66,1 |
| Lama, dilatih ulang tiap periode | 67,3 | 87,3 | 50,4 | 71,3 |
| **Baru** | **70,3** | **88,8** | **53,7** | **75,0** |

"Lama" memakai pengaturan `4_Valo_Model.ipynb` tanpa bobot win rate dan aturan peran. Rincian: `hasil/evaluasi_berjalan.csv`.

## Yang berubah dari model lama

| | Lama | Baru |
|---|---|---|
| Bobot data | Semua sama | Setengahnya tiap 3 bulan |
| `min_samples_leaf` | 10 | 3 |
| Win rate dalam skor | 20% | Tidak dipakai |
| Showmatch | Ikut | Dibuang (8 komposisi) |

Pengaturan dipilih pada 10 periode dari Stage 1 2024 sampai Champions 2025, tanpa melihat data 2026
(rata-rata antarperiode, 60-80 pohon):

| Pilihan | Top-1 | Top-3 |
|---|---|---|
| Tanpa bobot waktu, daun 10 | 78,0 | 92,6 |
| Waktu paruh 12 bulan, daun 10 | 79,7 | 93,6 |
| Waktu paruh 5 bulan, daun 3 | 81,0 | 94,0 |
| **Waktu paruh 3 bulan, daun 3** | **81,4** | **94,1** |
| ... ditambah win rate 20% | 81,2 | 93,8 |
| ... ditambah aturan peran | 81,2 | 94,1 |
| Logistic Regression | 77,8 | 93,4 |
| Gabungan RF + Extra Trees + LR | 81,5 | 94,4 |

Win rate tidak menaikkan akurasi, jadi cukup ditampilkan sebagai informasi. Gabungan tiga model sedikit lebih baik,
tetapi selisihnya terlalu kecil untuk kerumitannya.

## Keterbatasan

- Data mentah tidak memuat tanggal. `kalender.json` berisi perkiraan awal tiap turnamen.
- Turnamen baru harus ditambahkan ke `kalender.json`. Bila lupa, pipeline berhenti dengan pesan yang jelas.
- Model meniru pilihan tim pro. Akurasi di atas bukan peluang menang.
