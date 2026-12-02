# Valorant AI Agent Draft Recommender

> **Sistem Rekomendasi Komposisi Agent Valorant Berbasis Machine Learning (VCT 2023–2026)**

Aplikasi analitik dan sistem rekomendasi pemilihan agent Valorant tingkat profesional berbasis **Streamlit** dan **Random Forest Classifier**. Model dievaluasi secara *out-of-time* dari **8.192 komposisi match turnamen resmi Valorant Champions Tour (VCT)** tahun **2023–2026**.

---

## Ringkasan Proyek

- **Dataset:** 8.192 komposisi tim valid (12 map, 29 agent, 4 peran) dari VCT 2023–2026:
  - **Data Latih (2023–2025):** 6.420 komposisi diekspansi menjadi 199.020 situasi draft (513.600 sampel latih).
  - **Data Uji *Out-of-Time* (2026):** 1.772 komposisi diekspansi menjadi 54.932 situasi pengujian.
- **Arsitektur Dua Tahap (*Two-Stage*):**
  1. **Model ML (46 Fitur):** `12` one-hot Map + `29` multi-hot Agent terpilih + `1` jumlah agent diketahui + `4` hitungan peran (Duelist, Initiator, Controller, Sentinel).
  2. **Re-ranking & Aturan Peran (`rekomendasi.py`):** Menggabungkan probabilitas model dengan *Bayesian smoothed win rate* per map ($K=10$, bobot optimal $\alpha = 0.20$ hasil validasi 2025 bebas *leakage*), serta aturan peran dari temuan EDA (Controller $\ge 1$, Initiator $\ge 1$, Duelist $1\text{–}2$).
- **Hasil Evaluasi (*Out-of-Time* VCT 2026):**
  - **Random Forest (Model Murni):** Top-3 **85.1%** | Top-1 **65.2%** | Macro-F1 **0.263** (mengungguli Baseline 1 Top-3 57.4%, Baseline 2 Top-3 79.0%, Logistic Regression 84.3%, dan MLP 83.4%).
  - **Sistem Rekomendasi Lengkap (RF + $\alpha=0.20$ + Aturan Peran):** Top-3 **85.4%** | Rata-rata Win Rate **50.33%** (setara pilihan asli pro **50.31%**) | Peran Seimbang **100.0%**.

---

## Persyaratan Sistem & Instalasi

### 1. Prasyarat
- Python 3.10 atau versi lebih baru (direkomendasikan Python 3.11 / 3.12).
- `pip` (Python Package Manager).

### 2. Instalasi Dependensi
Jalankan perintah berikut di terminal:
```bash
pip install -r requirements.txt
```

Isi dari `requirements.txt`:
- `streamlit>=1.35.0`
- `scikit-learn>=1.4.0`
- `pandas>=2.0.0`
- `numpy>=1.24.0`
- `joblib>=1.3.0`
- `matplotlib>=3.7.0`
- `Pillow>=10.0.0`

---

## Cara Menjalankan Aplikasi

Jalankan perintah berikut di direktori proyek:
```bash
streamlit run app_claud.py
```
Aplikasi dashboard interaktif akan terbuka di browser (default: `http://localhost:8501`).

---

## Struktur Direktori Proyek

```text
Project_Valorant_Agent/
├── assets/
│   └── images/                        # Aset gambar ikon, portrait agent, dan map (.webp)
├── hasil/
│   ├── model_final_2023_2026.joblib   # Model Random Forest akhir (latih 2023–2026) untuk aplikasi
│   ├── model_terbaik_2023_2025.joblib # Model Random Forest evaluasi (latih 2023–2025)
│   ├── matriks_final.npz              # Matriks win rate halus & jumlah match (2023–2026)
│   ├── config_rekomendasi.json        # Konfigurasi model, alpha (0.2), dan aturan peran
│   ├── meta_model.json                # Kamus daftar AGENTS, MAPS, PERAN, FITUR, ROLE
│   ├── data_model.npz                 # Dataset latih & uji hasil ekspansi fitur
│   ├── komposisi_valid_2023_2026.csv  # Data komposisi 5-pemain bersih dari tahap EDA
│   ├── peran_agent.csv                # Tabel pemetaan agent dan perannya
│   ├── winrate_agent_per_map.csv      # Statistik win rate per map (2023–2026)
│   ├── winrate_halus_train.csv        # Statistik win rate halus data latih (2023–2025)
│   ├── hasil_top1.csv                 # Tabel evaluasi Top-1 Accuracy per slot (Uji 2026)
│   ├── hasil_top3.csv                 # Tabel evaluasi Top-3 Accuracy per slot (Uji 2026)
│   ├── hasil_kualitas_rekomendasi.csv # Tabel perbandingan sistem lengkap vs Baseline 2 & Pro
│   ├── gambar_valorant.json           # Referensi aset gambar URL
│   └── gambar_valorant_local.json     # Referensi aset gambar lokal
├── vct_2023/ ... vct_2026/            # Dataset mentah turnamen resmi VCT 2023–2026
├── 1_CekData_vct.ipynb                # Verifikasi & audit integritas data mentah VCT
├── 2_EDAvct_2023-2026_Ori.ipynb       # Exploratory Data Analysis (EDA) & aturan peran pro
├── 3_Preprocess_fiture.ipynb          # Feature engineering (46 fitur) & ekspansi situasi draft
├── 4_Valo_Model.ipynb                 # Validasi berurutan, pemodelan, evaluasi, & ekspor artefak
├── rekomendasi.py                     # Modul bersama skor gabungan, aturan peran, & simulasi lineup
├── app_claud.py                       # Aplikasi web interaktif Streamlit
├── requirements.txt                   # Daftar dependensi Python
├── .gitignore                         # Pengabaian file besar/cache untuk GitHub
└── README.md                          # Dokumentasi proyek
```
