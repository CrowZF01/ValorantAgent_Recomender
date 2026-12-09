# Valorant AI Agent Draft Recommender

> **Sistem Rekomendasi Komposisi Agent Valorant Berbasis Machine Learning (VCT 2023–2026)**

Aplikasi **Streamlit** yang merekomendasikan agent berikutnya saat tim menyusun komposisi di sebuah map. Pengguna memilih map dan agent yang sudah diambil rekan setim (0–4 agent). Sistem lalu menampilkan **3 agent teratas** untuk slot berikutnya dan dapat melengkapi lineup sampai 5 agent.

Rekomendasi berasal dari model **Random Forest** yang dilatih pada **8.192 komposisi tim** di turnamen resmi Valorant Champions Tour (VCT) 2023–2026. Model dievaluasi secara *out-of-time*: dilatih dengan data 2023–2025, lalu diuji dengan data 2026.

---

## Daftar Isi

- [Ringkasan Hasil](#ringkasan-hasil)
- [Cara Kerja Sistem](#cara-kerja-sistem)
- [Dataset](#dataset)
- [Hasil Evaluasi](#hasil-evaluasi)
- [Instalasi](#instalasi)
- [Menjalankan Aplikasi](#menjalankan-aplikasi)
- [Mereproduksi Pemodelan](#mereproduksi-pemodelan)
- [Struktur Direktori](#struktur-direktori)
- [Keterbatasan](#keterbatasan)

---

## Ringkasan Hasil

Evaluasi pada data uji VCT 2026 (54.932 situasi draft):

| Metode | Top-1 | Top-3 | Avg Win Rate | Peran Seimbang |
|---|---|---|---|---|
| Tebakan acak (teori) | 10,9% | 29,6% | – | – |
| Baseline 1 (terpopuler umum) | 34,9% | 57,4% | – | – |
| Baseline 2 (terpopuler per map) | 54,5% | 79,0% | 50,23% | 89,9% |
| **Random Forest (model murni)** | **65,2%** | **85,1%** | – | – |
| **Sistem lengkap (RF + win rate + aturan peran)** | – | **85,4%** | **50,33%** | **100,0%** |
| Pilihan asli pemain pro | – | – | 50,31% | 99,5% |

---

## Cara Kerja Sistem

Sistem bekerja dalam **dua tahap**.

### 1. Model Machine Learning (46 fitur)

Setiap situasi draft diubah menjadi vektor 46 fitur:

| Kelompok fitur | Jumlah | Keterangan |
|---|---|---|
| `map_*` | 12 | One-hot map yang dimainkan |
| `ada_*` | 29 | Multi-hot agent yang sudah dipilih |
| `jumlah_diketahui` | 1 | Banyaknya agent yang sudah dipilih (0–4) |
| `peran_*` | 4 | Jumlah Duelist, Initiator, Controller, Sentinel yang sudah ada |

Random Forest (`n_estimators=100`, `min_samples_leaf=10`) menghasilkan probabilitas untuk setiap agent.

### 2. Re-ranking dan Aturan Peran (`rekomendasi.py`)

Probabilitas model digabung dengan *Bayesian smoothed win rate* agent di map tersebut (K=10):

$$\text{Skor} = (1 - \alpha)\cdot\text{Skala}(P_\text{model}) + \alpha\cdot\text{Skala}(\text{Win Rate}_\text{map})$$

- **α = 0,20** (80% model, 20% win rate). Nilai ini dipilih pada data validasi 2025 tanpa melihat data 2026. Kriterianya: α terbesar yang menurunkan Top-3 tidak lebih dari 0,5 poin persen.
- Win rate hanya dipakai bila agent sudah dimainkan **minimal 15 kali** di map tersebut. Di bawah itu, win rate dianggap netral (50%).

Aturan peran diambil dari temuan EDA:

| Aturan | Dasar dari EDA |
|---|---|
| Controller ≥ 1 | Ada di 100% komposisi pro |
| Initiator ≥ 1 | Ada di 99,8% komposisi pro |
| Duelist ≥ 1 | Hanya 1,7% komposisi pro tanpa Duelist |
| Duelist ≤ 2 | Tidak ada komposisi pro dengan 3 Duelist atau lebih |
| Sentinel opsional | 22,9% komposisi pro tanpa Sentinel |

---

## Dataset

Sumber data adalah statistik pertandingan VCT per tahun di folder `vct_<tahun>/`. Yang dipakai terutama:

- `matches/overview.csv`, untuk menyusun komposisi 5 agent per tim per map.
- `agents/teams_picked_agents.csv`, untuk menghitung win rate agent per map.

| Tahun | Turnamen | Komposisi valid | Agent | Peran |
|---|---|---|---|---|
| 2023 | 10 | 1.660 | 21 | Latih |
| 2024 | 15 | 2.208 | 24 | Latih |
| 2025 | 15 | 2.552 | 27 | Latih |
| 2026 | 10 | 1.772 | 29 | Uji |
| **Total** | | **8.192** | **29** | |

Data 2021–2022 tidak dipakai. Isinya sangat banyak turnamen regional dan kualifikasi (142 dan 58 turnamen), sedangkan agent yang tersedia masih sedikit (16 dan 19). Hal ini diverifikasi di `1_CekData_vct.ipynb`.

**Ekspansi situasi draft.** Dari satu komposisi dibuat 31 situasi, yaitu semua kemungkinan 0–4 agent yang sudah diketahui. Agent yang tersisa menjadi jawaban yang benar.

- Data latih: 6.420 komposisi → 199.020 situasi → **513.600 sampel latih** (satu baris per agent sisa).
- Data uji: 1.772 komposisi → **54.932 situasi**. Setiap situasi dinilai benar bila rekomendasi ada di antara agent sisa.

---

## Hasil Evaluasi

### Pemilihan hyperparameter (validasi bergulir)

| Fold | Latih | Validasi |
|---|---|---|
| 1 | 2023 | 2024 |
| 2 | 2023–2024 | 2025 |

| Model | Kandidat | Top-3 validasi | Terpilih |
|---|---|---|---|
| Logistic Regression | C = 0,1 / 1,0 | 0,855 / 0,857 | C = 1,0 |
| Random Forest | leaf = 10 / 20 / 50 | 0,848 / 0,847 / 0,839 | leaf = 10 |
| MLP | hidden = (32,) / (64,) | 0,844 / 0,842 | (32,) |

Seleksi fitur juga diuji pada validasi 2025. Fitur lengkap (46) menghasilkan Top-3 0,847, sedangkan SelectKBest ANOVA k=35 menghasilkan 0,843. Karena itu semua fitur dipertahankan.

### Akurasi per jumlah agent diketahui (uji 2026)

**Top-3**

| Model | 0 | 1 | 2 | 3 | 4 | Semua |
|---|---|---|---|---|---|---|
| Baseline 2 (per map) | 0,970 | 0,938 | 0,875 | 0,752 | 0,515 | 0,790 |
| Logistic Regression | 0,972 | 0,941 | 0,900 | 0,826 | 0,641 | 0,843 |
| **Random Forest** | 0,970 | 0,941 | 0,896 | **0,845** | **0,661** | **0,851** |
| MLP | 0,968 | 0,934 | 0,886 | 0,819 | 0,635 | 0,834 |

**Top-1**

| Model | 0 | 1 | 2 | 3 | 4 | Semua |
|---|---|---|---|---|---|---|
| Baseline 2 (per map) | 0,748 | 0,703 | 0,620 | 0,492 | 0,301 | 0,545 |
| Logistic Regression | 0,693 | 0,701 | 0,667 | 0,605 | 0,416 | 0,613 |
| **Random Forest** | 0,748 | 0,739 | **0,710** | **0,630** | **0,473** | **0,652** |
| MLP | **0,817** | **0,749** | 0,638 | 0,543 | 0,412 | 0,595 |

**Macro-F1** pada situasi 4 agent diketahui: RF **0,263**, MLP 0,238, LR 0,232.

Akurasi menurun seiring bertambahnya agent yang diketahui. Hal ini wajar karena jawaban benar menyusut dari 5 agent menjadi tinggal 1 agent spesifik.

Semua tabel tersimpan di `hasil/hasil_top1.csv`, `hasil/hasil_top3.csv`, dan `hasil/hasil_kualitas_rekomendasi.csv`.

---

## Instalasi

**Prasyarat:** Python 3.10 atau lebih baru (disarankan 3.11/3.12) dan `pip`.

```bash
pip install -r requirements.txt
```

Isi `requirements.txt`:

```
streamlit>=1.35.0
scikit-learn>=1.4.0
pandas>=2.0.0
numpy>=1.24.0
joblib>=1.3.0
matplotlib>=3.7.0
Pillow>=10.0.0
```

> Model `.joblib` disimpan dengan scikit-learn. Bila muncul peringatan versi saat memuat model, samakan versi scikit-learn dengan versi yang dipakai saat pelatihan, atau jalankan ulang `4_Valo_Model.ipynb`.

---

## Menjalankan Aplikasi

Dari folder proyek:

```bash
streamlit run app.py
```

Aplikasi akan terbuka di `http://localhost:8501` dan berisi tiga tab:

1. **Draft Recommender**: pilih map dan agent rekan setim, lalu lihat 3 rekomendasi teratas beserta skor model dan win rate. Tab ini juga bisa melengkapi lineup sampai 5 agent. Bobot α dan aturan peran dapat diatur.
2. **Map Agent Tier & WR**: peringkat win rate agent di tiap map, dengan filter jumlah match minimum.
3. **Agent Performance**: profil agent, berisi total match, win rate global, dan rincian win rate per map.

Aplikasi membutuhkan file berikut di folder `hasil/`:

- `meta_model.json`
- `model_final_2023_2026.joblib` (bila tidak ada, aplikasi memakai `model_terbaik_2023_2025.joblib`)
- `config_rekomendasi.json`
- `matriks_final.npz`
- `winrate_agent_per_map.csv`
- `peran_agent.csv`
- `gambar_valorant_local.json`

Aplikasi juga membutuhkan gambar di folder `assets/images/`.

---

## Mereproduksi Pemodelan

Jalankan notebook secara berurutan dari folder proyek. Setiap notebook membaca output notebook sebelumnya dari folder `hasil/`.

| No | Notebook | Fungsi | Output utama |
|---|---|---|---|
| 1 | `1_CekData_vct.ipynb` | Audit struktur dan integritas data mentah 2021–2026 | – |
| 2 | `2_EDAvct_2023-2026_Ori.ipynb` | EDA: distribusi agent dan map, pick rate, win rate, pola peran | `komposisi_valid_2023_2026.csv`, `winrate_agent_per_map.csv` |
| 3 | `3_Preprocess_fiture.ipynb` | Split waktu, 46 fitur, ekspansi situasi draft, win rate halus data latih | `data_model.npz`, `meta_model.json`, `peran_agent.csv`, `winrate_halus_train.csv` |
| 4 | `4_Valo_Model.ipynb` | Baseline, validasi bergulir, pelatihan LR/RF/MLP, pemilihan α, evaluasi, pelatihan ulang model final | Model `.joblib`, `matriks_final.npz`, `config_rekomendasi.json`, tabel hasil |

> Folder `vct_2021/` dan `vct_2022/` hanya dibutuhkan notebook 1. Folder ini diabaikan Git karena beberapa file berukuran lebih dari 100 MB. Ekstrak dari `vct_2021.zip` dan `vct_2022.zip` bila diperlukan.

---

## Struktur Direktori

```text
Project_Valorant_Agent/
├── app.py                             # Aplikasi web Streamlit
├── rekomendasi.py                     # Modul bersama: skor gabungan, aturan peran, pengisian lineup
├── 1_CekData_vct.ipynb                # Audit integritas data mentah VCT
├── 2_EDAvct_2023-2026_Ori.ipynb       # Exploratory Data Analysis & aturan peran
├── 3_Preprocess_fiture.ipynb          # Feature engineering (46 fitur) & ekspansi situasi draft
├── 4_Valo_Model.ipynb                 # Validasi, pemodelan, evaluasi, ekspor artefak
├── requirements.txt                   # Dependensi Python
├── README.md
├── .gitignore
├── assets/
│   └── images/
│       ├── agents/icons/              # Ikon agent (.webp)
│       ├── agents/portraits/          # Portrait agent (.webp)
│       └── maps/                      # Gambar map (.webp)
├── hasil/
│   ├── model_final_2023_2026.joblib   # RF final (latih 2023–2026), dipakai aplikasi
│   ├── model_terbaik_2023_2025.joblib # RF evaluasi (latih 2023–2025)
│   ├── matriks_final.npz              # Matriks win rate halus & jumlah match (2023–2026)
│   ├── config_rekomendasi.json        # Konfigurasi model, alpha, min_match, aturan peran
│   ├── meta_model.json                # Daftar AGENTS, MAPS, PERAN, FITUR, ROLE
│   ├── data_model.npz                 # Data latih & uji hasil ekspansi
│   ├── komposisi_valid_2023_2026.csv  # Komposisi 5 agent bersih hasil EDA
│   ├── peran_agent.csv                # Pemetaan agent → peran
│   ├── winrate_agent_per_map.csv      # Win rate agent per map (2023–2026)
│   ├── winrate_halus_train.csv        # Win rate halus data latih (2023–2025)
│   ├── hasil_top1.csv                 # Top-1 per jumlah agent diketahui (uji 2026)
│   ├── hasil_top3.csv                 # Top-3 per jumlah agent diketahui (uji 2026)
│   ├── hasil_kualitas_rekomendasi.csv # Sistem lengkap vs Baseline 2 vs pilihan pro
│   ├── gambar_valorant.json           # Referensi URL gambar
│   └── gambar_valorant_local.json     # Referensi path gambar lokal
├── all_ids/                           # Tabel ID gabungan (tim, pemain, turnamen, match)
└── vct_2021/ … vct_2026/              # Dataset mentah VCT per tahun
```

---

## Keterbatasan

- **Win rate rekomendasi praktis sama dengan pilihan pro.** Sistem menghasilkan 50,33%, pilihan pro 50,31%, dan Baseline 2 50,23%. Sistem ini menyamai pola pemain pro, bukan meningkatkan peluang menang secara nyata. Win rate di level pro memang selalu dekat 50% karena tim yang bertanding relatif seimbang.
- **Agent jarang dan agent baru sulit direkomendasikan.** Pada situasi 4 agent diketahui, recall Chamber, Harbor, Phoenix, Sage, dan Veto adalah 0%, dan Waylay hanya 1,7%. Miks dan Veto baru muncul pada 2026, jadi model evaluasi belum pernah melihatnya. Model final untuk aplikasi sudah dilatih ulang dengan data 2026.
- **Pemilihan model akhir.** Pada validasi bergulir, Top-3 Logistic Regression sedikit lebih tinggi dari RF (0,857 vs 0,848). RF dipilih karena Top-1 dan Macro-F1-nya lebih baik pada data uji 2026.
- **Tidak mempertimbangkan komposisi lawan, gaya tim, atau patch game.** Rekomendasi hanya berdasarkan map dan agent rekan setim.
