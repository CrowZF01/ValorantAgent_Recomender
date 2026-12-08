import json
import base64
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import streamlit as st

import rekomendasi as rk   # fungsi bersama dengan 4_Valo_Model.ipynb (skor gabungan, aturan peran)


st.set_page_config(
    page_title="Valorant Tracker | Draft AI Recommender",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS: Tracker.gg Valorant UI
st.markdown("""
<style>
    /* Sembunyikan sidebar dan kontrolnya */
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }
    
    /* Beri jarak atas agar konten tidak tertabrak header bawaan Streamlit */
    .block-container {
        max-width: 1400px;
        padding-top: 3.5rem !important;
        padding-bottom: 1.5rem;
        padding-left: 1.5rem;
        padding-right: 1.5rem;
    }

    /* Tracker.gg Hero Header */
    .tracker-hero {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: linear-gradient(180deg, #121824 0%, #0E131C 100%);
        border: 1px solid #1E2738;
        border-radius: 8px;
        padding: 14px 20px;
        margin-bottom: 12px;
    }
    .hero-left {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .hero-title {
        font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
        font-size: 22px;
        font-weight: 900;
        letter-spacing: 1.5px;
        color: #FFFFFF;
        margin: 0;
        line-height: 1;
        text-transform: uppercase;
    }
    .hero-title .highlight-red {
        color: #FF4655;
    }
    .hero-subtitle {
        font-size: 12px;
        color: #8B97A8;
        margin-top: 4px;
        letter-spacing: 0.4px;
    }
    .hero-roles {
        display: flex;
        gap: 12px;
        align-items: center;
    }
    .role-pill-trn {
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        color: #CBD5E1;
        background: #161D2B;
        border: 1px solid #232D3F;
        padding: 4px 10px;
        border-radius: 4px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .dot-duelist { width: 7px; height: 7px; border-radius: 50%; background: #FF4655; display: inline-block; }
    .dot-initiator { width: 7px; height: 7px; border-radius: 50%; background: #00B4D8; display: inline-block; }
    .dot-controller { width: 7px; height: 7px; border-radius: 50%; background: #8B5CF6; display: inline-block; }
    .dot-sentinel { width: 7px; height: 7px; border-radius: 50%; background: #2EC4B6; display: inline-block; }

    /* 3. Navigation Tabs Tracker.gg */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        border-bottom: 1px solid #1E2738;
        margin-bottom: 12px;
        background: transparent;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 0.8px;
        text-transform: uppercase;
        color: #8B97A8;
        padding: 8px 18px;
        border-radius: 4px 4px 0 0;
        background: transparent;
    }
    .stTabs [aria-selected="true"] {
        color: #FFFFFF !important;
        border-bottom: 2px solid #FF4655 !important;
        background: rgba(255, 70, 85, 0.06) !important;
    }

    /* 4. Card Containers & Headers */
    .tracker-card-header {
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1px;
        text-transform: uppercase;
        color: #8B97A8;
        margin-bottom: 8px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    
    /* 5. 5-Slot Team Roster Cards */
    .tracker-slot {
        background: #141A25;
        border: 1px solid #232C3C;
        border-radius: 6px;
        padding: 8px 4px;
        text-align: center;
        min-height: 108px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .tracker-slot:hover {
        border-color: #38465C;
    }
    .tracker-slot-empty {
        background: #0D121A;
        border: 1px dashed #2C384B;
    }
    .tracker-slot-avatar {
        border-radius: 50%;
        margin-bottom: 4px;
        border: 1.5px solid #2D3748;
    }
    .tracker-slot-name {
        font-size: 12px;
        font-weight: 800;
        color: #FFFFFF;
    }
    .tracker-role-pill {
        font-size: 8px;
        font-weight: 800;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        padding: 1px 6px;
        border-radius: 3px;
        color: #FFFFFF;
        margin-top: 3px;
        display: inline-block;
    }
    
    /* Team Composition Status Row */
    .comp-bar {
        display: flex;
        justify-content: space-between;
        background: #0E131C;
        border: 1px solid #1C2432;
        border-radius: 4px;
        padding: 8px 14px;
        margin-top: 10px;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 0.5px;
        text-transform: uppercase;
    }
    
    /* 6. Tracker.gg Leaderboard Row */
    .tracker-rec-row {
        background: #141A25;
        border: 1px solid #1E2737;
        border-radius: 6px;
        padding: 8px 12px;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        transition: background 0.15s ease, border-color 0.15s ease;
    }
    .tracker-rec-row:hover {
        background: #18202D;
        border-color: #38465C;
    }
    .rec-rank-badge {
        font-size: 13px;
        font-weight: 900;
        min-width: 24px;
    }
    .rec-rank-1 { color: #EAB308; } /* Gold #1 */
    .rec-rank-2 { color: #00B4D8; } /* Silver / Cyan */
    .rec-rank-3 { color: #8B5CF6; } /* Purple */
    .rec-rank-4 { color: #64748B; }
    .rec-rank-5 { color: #64748B; }
    .rec-rank-6 { color: #64748B; }
    
    .rec-agent-meta {
        display: flex;
        align-items: center;
        gap: 10px;
        flex: 1;
    }
    .rec-stats-box {
        text-align: right;
        min-width: 120px;
        padding-right: 10px;
    }
    .rec-prob-val {
        font-size: 15px;
        font-weight: 900;
        color: #FFFFFF;
        line-height: 1.1;
    }
    .rec-prob-bar-bg {
        background: #202938;
        border-radius: 2px;
        height: 3px;
        width: 100%;
        margin-top: 3px;
        overflow: hidden;
    }
    .rec-prob-bar-fill {
        background: #FF4655;
        height: 100%;
    }
    .rec-wr-text {
        font-size: 10px;
        font-weight: 700;
        margin-top: 2px;
    }
    .wr-positive { color: #10B981; }
    .wr-average { color: #F59E0B; }
    
    /* 7. Tracker.gg Button */
    .stButton > button {
        background-color: #1A2332 !important;
        color: #CBD5E1 !important;
        border: 1px solid #28354A !important;
        border-radius: 4px !important;
        font-size: 11px !important;
        font-weight: 800 !important;
        letter-spacing: 0.6px !important;
        text-transform: uppercase !important;
        padding: 5px 12px !important;
        transition: all 0.15s ease !important;
    }
    .stButton > button:hover {
        background-color: #FF4655 !important;
        border-color: #FF4655 !important;
        color: #FFFFFF !important;
    }
    
    /* 8. Callout Banner */
    .tracker-callout {
        background: #0E131C;
        border-left: 3px solid #00B4D8;
        border-radius: 4px;
        padding: 8px 12px;
        font-size: 11px;
        color: #CBD5E1;
        letter-spacing: 0.3px;
        margin-bottom: 10px;
    }
    .tracker-callout-red {
        border-left-color: #FF4655;
    }
    
    /* 9. Slot Action Buttons (Hapus & Pilih Popover) */
    div[data-testid="stColumn"] div[data-testid="stPopover"] > button {
        background-color: #121824 !important;
        color: #8B97A8 !important;
        border: 1px dashed #28354A !important;
        border-radius: 4px !important;
        font-size: 10px !important;
        font-weight: 700 !important;
        height: 26px !important;
        min-height: 26px !important;
        margin-top: 4px !important;
        padding: 2px 4px !important;
        letter-spacing: 0.5px !important;
        text-transform: uppercase !important;
    }
    div[data-testid="stColumn"] div[data-testid="stPopover"] > button:hover {
        border-color: #00B4D8 !important;
        color: #FFFFFF !important;
        background-color: #1A2334 !important;
    }

    /* Lebar penuh lewat CSS (tidak memakai use_container_width, yang berubah antar versi Streamlit) */
    .stButton > button { width: 100% !important; }
    div[data-testid="stPopover"] > button { width: 100% !important; }
    [data-testid="stImage"] img { width: 100%; }

    /* Pengganti ikon agent bila gambar tidak tersedia */
    .avatar-ph {
        display: flex; align-items: center; justify-content: center;
        border-radius: 50%; border: 1.5px solid #2D3748;
        background: #1A2332; color: #CBD5E1; font-weight: 800; font-size: 14px;
        margin: 0 auto 4px auto;
    }

    /* Lineup lengkap yang disarankan */
    .lineup-row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
    .lineup-chip {
        background: #141A25; border: 1px solid #232C3C; border-radius: 6px;
        padding: 8px 10px; min-width: 92px; text-align: center;
    }
    .lineup-name { font-size: 12px; font-weight: 800; color: #FFFFFF; margin-top: 2px; }
    .lineup-tag { font-size: 8px; font-weight: 800; letter-spacing: 0.6px; color: #FF4655; margin-top: 3px; }
    .score-note { font-size: 10px; color: #8B97A8; margin: 2px 0 8px 0; letter-spacing: 0.3px; }
</style>
""", unsafe_allow_html=True)

HASIL_DIR = Path("hasil")

# ==============================================================================
# PENGATURAN REKOMENDASI
# Nilai di bawah adalah nilai awal. Bila hasil 4_Valo_Model.ipynb tersedia (config_rekomendasi.json),
# bobot, batas minimum match, top-k, dan aturan peran dibaca dari sana.
# ==============================================================================
TOP_K = 3                  # jumlah rekomendasi yang ditampilkan (proposal: top-3)
K_SMOOTH = 10              # penghalusan win rate (sama dengan notebook)
MIN_MATCH = 15             # batas minimum jumlah match agar win rate dipakai
ALPHA_DEFAULT = 0.20       # bobot win rate optimal hasil validasi 2025
PERAN_WAJIB = list(rk.PERAN_WAJIB)
MAKS_PERAN = dict(rk.MAKS_PERAN)

# ==============================================================================
# LOAD MODEL & ASSETS
# ==============================================================================
@st.cache_resource
def load_assets():
    with open(HASIL_DIR / "meta_model.json", "r", encoding="utf-8") as f:
        meta = json.load(f)

    if (HASIL_DIR / "model_final_2023_2026.joblib").exists():
        model = joblib.load(HASIL_DIR / "model_final_2023_2026.joblib")
    else:
        model = joblib.load(HASIL_DIR / "model_terbaik_2023_2025.joblib")

    config = {}
    if (HASIL_DIR / "config_rekomendasi.json").exists():
        with open(HASIL_DIR / "config_rekomendasi.json", "r", encoding="utf-8") as f:
            config = json.load(f)
    k_smooth = int(config.get("k_smooth", K_SMOOTH))

    df_wr = pd.read_csv(HASIL_DIR / "winrate_agent_per_map.csv")
    df_role = pd.read_csv(HASIL_DIR / "peran_agent.csv")
    df_wr_full = df_wr.merge(df_role, left_on="Agent", right_on="agent", how="left").drop(columns=["agent"])
    df_wr_full["win_rate_halus"] = (df_wr_full["Total Wins By Map"] + k_smooth * 0.5) / (df_wr_full["dimainkan"] + k_smooth)

    gambar_data = {"agents": {}, "maps": {}}
    if (HASIL_DIR / "gambar_valorant_local.json").exists():
        with open(HASIL_DIR / "gambar_valorant_local.json", "r", encoding="utf-8") as f:
            gambar_data = json.load(f)
    elif (HASIL_DIR / "gambar_valorant.json").exists():
        with open(HASIL_DIR / "gambar_valorant.json", "r", encoding="utf-8") as f:
            gambar_data = json.load(f)

    matriks = None
    if (HASIL_DIR / "matriks_final.npz").exists():
        z = np.load(HASIL_DIR / "matriks_final.npz")
        matriks = (z["wr_halus"], z["n_main"])

    return meta, model, df_wr_full, gambar_data, config, matriks

try:
    meta, model, df_wr_full, GAMBAR, CONFIG, MATRIKS = load_assets()
    AGENTS = meta["AGENTS"]
    MAPS = meta["MAPS"]
    FITUR = meta["FITUR"]
    PERAN = meta.get("PERAN", ["Duelist", "Initiator", "Controller", "Sentinel"])
    ROLE_DICT = meta.get("ROLE", {})
    NM, NA = len(MAPS), len(AGENTS)
except Exception as e:
    st.error(f"Gagal memuat aset model dari folder 'hasil/': {e}")
    st.stop()

ALPHA_DEFAULT = min(max(float(CONFIG.get("alpha", ALPHA_DEFAULT)), 0.0), 0.6)
K_SMOOTH = int(CONFIG.get("k_smooth", K_SMOOTH))
MIN_MATCH = int(CONFIG.get("min_match", MIN_MATCH))
TOP_K = int(CONFIG.get("top_k", TOP_K))
PERAN_WAJIB = list(CONFIG.get("peran_wajib", PERAN_WAJIB))
MAKS_PERAN = dict(CONFIG.get("maks_peran", MAKS_PERAN))

ROLE_IDX = np.array([PERAN.index(ROLE_DICT[a]) for a in AGENTS])

# Matriks win rate halus dan jumlah dimainkan (map x agent), dari 4_Valo_Model.ipynb bila ada
if MATRIKS is not None:
    WR_HALUS, N_MAIN = MATRIKS
else:
    WR_HALUS, N_MAIN = np.full((NM, NA), 0.5), np.zeros((NM, NA))
    for r in df_wr_full.itertuples():
        if r.Map in MAPS and r.Agent in AGENTS:
            WR_HALUS[MAPS.index(r.Map), AGENTS.index(r.Agent)] = r.win_rate_halus
            N_MAIN[MAPS.index(r.Map), AGENTS.index(r.Agent)] = r.dimainkan

# (map, agent) -> (win rate halus, jumlah dimainkan), untuk tampilan
WR_LOOKUP = {(mp, ag): (float(WR_HALUS[i, j]), int(N_MAIN[i, j]))
             for i, mp in enumerate(MAPS) for j, ag in enumerate(AGENTS)}

# Warna Peran Resmi Tracker.gg
ROLE_COLORS = {
    "Duelist": "#FF4655",     # Merah Duelist
    "Initiator": "#00B4D8",   # Biru Langit Initiator
    "Controller": "#8B5CF6",  # Ungu Controller
    "Sentinel": "#2EC4B6"     # Hijau Teal Sentinel
}

# ==============================================================================
# LOGIKA REKOMENDASI (memakai fungsi yang sama dengan 4_Valo_Model.ipynb)
# ==============================================================================
def bangun_x(map_name, picked):
    """Fitur dasar satu situasi (1 x 46), susunannya sama dengan data latih."""
    x = np.zeros((1, len(FITUR)), dtype=np.float32)
    x[0, MAPS.index(map_name)] = 1.0
    x[0, NM + NA] = len(picked)
    for ag in picked:
        x[0, NM + AGENTS.index(ag)] = 1.0
        x[0, NM + NA + 1 + PERAN.index(ROLE_DICT[ag])] += 1.0
    return x

def hitung_rekomendasi(map_name, picked, alpha, aturan_peran):
    """Urutan kandidat agent untuk slot berikutnya.

    Model memberi probabilitas, lalu rk.skor_gabungan menerapkan aturan peran dan menggabungkannya dengan
    win rate halus di map ini: skor = (1 - alpha) * skor model + alpha * win rate (keduanya diskalakan 0-1).
    """
    x = bangun_x(map_name, picked)
    P = rk.proba_penuh(model, x, NA)
    skor, Pn, WR = rk.skor_gabungan(P, x, NM, NA, ROLE_IDX, PERAN, WR_HALUS, N_MAIN, alpha, MIN_MATCH, aturan_peran,
                                    PERAN_WAJIB, MAKS_PERAN)
    hasil = []
    for i in np.argsort(-skor[0]):
        if not np.isfinite(skor[0, i]):
            continue
        s = float(skor[0, i])
        s_tampil = s - 10.0 if s >= 5.0 else s          # bonus prioritas peran tidak ikut ditampilkan
        hasil.append((int(i), s_tampil, float(Pn[0, i]), float(WR[0, i])))

    counts = {p: 0 for p in PERAN}
    for ag in picked:
        counts[ROLE_DICT[ag]] += 1
    penuh = [p for p, batas in MAKS_PERAN.items() if counts.get(p, 0) >= batas] if aturan_peran else []
    wajib_kosong = [p for p in PERAN_WAJIB if counts.get(p, 0) == 0] if aturan_peran else []
    prioritas = bool(wajib_kosong) and (5 - len(picked)) <= len(wajib_kosong)
    info = {"penuh": penuh, "wajib_kosong": wajib_kosong, "prioritas": prioritas, "counts": counts}
    return hasil, info

@st.cache_data(show_spinner=False)
def susun_lineup(map_name, picked, alpha, aturan_peran):
    """Mengisi slot kosong satu per satu dengan agent teratas, sampai 5 agent."""
    lineup = list(picked)
    while len(lineup) < 5:
        hasil, _ = hitung_rekomendasi(map_name, lineup, alpha, aturan_peran)
        lineup.append(AGENTS[hasil[0][0]])
    return lineup

# ==============================================================================
# FUNGSI BANTU TAMPILAN
# ==============================================================================
@st.cache_data
def get_base64_data_uri(file_path):
    if not file_path:
        return ""
    p = Path(file_path)
    if p.exists():
        with open(p, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        ext = p.suffix.lstrip(".").lower()
        mime = "image/webp" if ext == "webp" else f"image/{ext}"
        return f"data:{mime};base64,{encoded}"
    return str(file_path) if str(file_path).startswith("http") else ""

def _gambar_valid(path):
    """Kembalikan path/URL hanya bila file benar-benar ada (supaya st.image tidak error)."""
    if not path:
        return None
    if str(path).startswith("http"):
        return str(path)
    if Path(path).exists():
        return str(Path(path))
    return None

def get_agent_icon(agent_name):
    ag_data = GAMBAR.get("agents", {}).get(agent_name.lower(), {})
    return get_base64_data_uri(ag_data.get("icon"))

def get_agent_portrait(agent_name):
    ag_data = GAMBAR.get("agents", {}).get(agent_name.lower(), {})
    return _gambar_valid(ag_data.get("portrait") or ag_data.get("icon"))

def get_map_splash(map_name):
    m_data = GAMBAR.get("maps", {}).get(map_name, {})
    return _gambar_valid(m_data.get("splash"))

def format_agent_name(name):
    if not name:
        return ""
    if name.lower() == "kayo":
        return "KAY/O"
    return name.capitalize()

def agent_img_html(agent_name, size, color, square=False):
    """Ikon agent; bila gambar tidak ada, tampilkan lingkaran dengan huruf pertama."""
    icon = get_agent_icon(agent_name)
    if icon:
        radius = "4px" if square else "50%"
        return f"<img src='{icon}' width='{size}' class='tracker-slot-avatar' style='border-color:{color}; border-radius:{radius};'>"
    return f"<div class='avatar-ph' style='width:{size}px; height:{size}px; border-color:{color};'>{format_agent_name(agent_name)[:1]}</div>"

# Inisialisasi Session State Formasi Tim (awal: kosong, hanya map yang wajib dipilih)
if "picked_multiselect" not in st.session_state:
    st.session_state["picked_multiselect"] = []

def add_agent_to_roster(ag):
    curr = list(st.session_state.get("picked_multiselect", []))
    if ag not in curr and len(curr) < 5:
        st.session_state["picked_multiselect"] = curr + [ag]

def remove_agent_from_roster(ag):
    curr = list(st.session_state.get("picked_multiselect", []))
    if ag in curr:
        st.session_state["picked_multiselect"] = [a for a in curr if a != ag]

def reset_roster():
    st.session_state["picked_multiselect"] = []

def pilih_dari_popover(i):
    """Dipanggil saat agent dipilih lewat popover slot kosong (callback, jadi aman mengubah session state)."""
    ag = st.session_state.get(f"sel_cand_slot_{i}")
    if ag:
        add_agent_to_roster(ag)
    st.session_state[f"sel_cand_slot_{i}"] = None

# ==============================================================================
# HEADER TRACKER.GG (100% KHUSUS VALORANT)
# ==============================================================================
st.markdown(
    """
    <div class="tracker-hero">
        <div class="hero-left">
            <svg width="34" height="26" viewBox="0 0 100 80" fill="#FF4655" style="filter: drop-shadow(0 0 6px rgba(255,70,85,0.4));">
                <path d="M0 0 L40 0 L100 80 L60 80 Z" opacity="0.95"/>
                <path d="M72 0 L100 0 L100 38 Z"/>
            </svg>
            <div>
                <h1 class="hero-title">VALORANT <span class="highlight-red">DRAFT AI</span></h1>
                <div class="hero-subtitle">Pro Esports Match Intelligence &bull; VCT Official Tournament 2023–2026</div>
            </div>
        </div>
        <div class="hero-roles">
            <span class="role-pill-trn"><span class="dot-duelist"></span> DUELIST</span>
            <span class="role-pill-trn"><span class="dot-initiator"></span> INITIATOR</span>
            <span class="role-pill-trn"><span class="dot-controller"></span> CONTROLLER</span>
            <span class="role-pill-trn"><span class="dot-sentinel"></span> SENTINEL</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# ==============================================================================
# 3. NAVIGASI TAB TRACKER.GG
# ==============================================================================
tab_rekomendasi, tab_leaderboard, tab_profil, tab_tentang = st.tabs([
    "Draft Recommender",
    "Map Agent Tier & WR",
    "Agent Performance",
    "Model Insights"
])

# ==============================================================================
# TAB 1: DRAFT RECOMMENDER
# ==============================================================================
with tab_rekomendasi:
    col_setup, col_recs = st.columns([5.2, 4.8], gap="large")

    # --------------------------------------------------------------------------
    # KOLOM KIRI: SETUP TIM & FORMASI
    # --------------------------------------------------------------------------
    with col_setup:
        col_m_ctrl, col_m_img = st.columns([2.0, 1.2], vertical_alignment="center")
        with col_m_ctrl:
            st.markdown("<div style='font-size:11px; font-weight:800; letter-spacing:0.8px; color:#8B97A8; text-transform:uppercase; margin-bottom:4px;'>COMPETITIVE MAP POOL (WAJIB)</div>", unsafe_allow_html=True)
            selected_map = st.selectbox(
                "Map Selection:",
                MAPS,
                index=MAPS.index("Ascent") if "Ascent" in MAPS else 0,
                label_visibility="collapsed"
            )
        with col_m_img:
            map_img = get_map_splash(selected_map)
            if map_img:
                st.image(map_img)

        st.markdown("<div style='margin-top:6px;'></div>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:11px; font-weight:800; letter-spacing:0.8px; color:#8B97A8; text-transform:uppercase; margin-bottom:4px;'>CURRENT TEAM ROSTER (OPSIONAL, MAX 5)</div>", unsafe_allow_html=True)
        current_picked = st.multiselect(
            "Select Picked Agents:",
            options=sorted(AGENTS),
            key="picked_multiselect",
            max_selections=5,
            format_func=format_agent_name,
            label_visibility="collapsed"
        )

        k_picked = len(current_picked)
        slot_sisa = 5 - k_picked

        slot_cols = st.columns(5)
        roles_current = {"Duelist": 0, "Initiator": 0, "Controller": 0, "Sentinel": 0}
        for ag in current_picked:
            r = ROLE_DICT.get(ag)
            if r in roles_current:
                roles_current[r] += 1

        for i in range(5):
            with slot_cols[i]:
                if i < k_picked:
                    ag_name = current_picked[i]
                    ag_role = ROLE_DICT.get(ag_name, "-")
                    r_color = ROLE_COLORS.get(ag_role, "#64748B")
                    st.markdown(
                        f"""
                        <div class='tracker-slot' style='border-top: 3px solid {r_color};'>
                            {agent_img_html(ag_name, 38, r_color)}
                            <span class='tracker-slot-name'>{format_agent_name(ag_name)}</span><br>
                            <span class='tracker-role-pill' style='background-color:{r_color};'>{ag_role}</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    st.button(
                        "✕ Hapus",
                        key=f"btn_del_slot_{ag_name}_{i}",
                        on_click=remove_agent_from_roster,
                        args=(ag_name,)
                    )
                else:
                    st.markdown(
                        f"""
                        <div class='tracker-slot tracker-slot-empty'>
                            <div style='font-size:20px; color:#64748B; font-weight:300; line-height:1;'>+</div>
                            <span style='font-size:11px; color:#8B97A8; font-weight:700; margin-top:2px;'>SLOT #{i+1}</span>
                            <span style='font-size:9px; color:#546274; text-transform:uppercase;'>VACANT</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    with st.popover(f"+ Pilih #{i+1}"):
                        st.markdown(f"<div style='font-size:11px; font-weight:800; color:#CBD5E1; text-transform:uppercase; margin-bottom:6px;'>PILIH AGEN SLOT #{i+1}</div>", unsafe_allow_html=True)
                        available_for_slot = [a for a in sorted(AGENTS) if a not in current_picked]
                        st.selectbox(
                            f"Pilih Agen Slot #{i+1}:",
                            available_for_slot,
                            index=None,
                            placeholder="Cari nama agen...",
                            format_func=lambda a: f"{format_agent_name(a)} ({ROLE_DICT.get(a, '-')})",
                            key=f"sel_cand_slot_{i}",
                            on_change=pilih_dari_popover,
                            args=(i,),
                            label_visibility="collapsed"
                        )

        st.markdown(
            f"""
            <div class='comp-bar'>
                <div><span style='color:{ROLE_COLORS["Duelist"]};'>&bull;</span> DUELIST: <span style='color:#FFFFFF;'>{roles_current["Duelist"]}</span></div>
                <div><span style='color:{ROLE_COLORS["Initiator"]};'>&bull;</span> INITIATOR: <span style='color:#FFFFFF;'>{roles_current["Initiator"]}</span></div>
                <div><span style='color:{ROLE_COLORS["Controller"]};'>&bull;</span> CONTROLLER: <span style='color:#FFFFFF;'>{roles_current["Controller"]}</span></div>
                <div><span style='color:{ROLE_COLORS["Sentinel"]};'>&bull;</span> SENTINEL: <span style='color:#FFFFFF;'>{roles_current["Sentinel"]}</span></div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Aturan peran dan bobot win rate otomatis memakai hasil eksperimen optimal
        aturan_peran = True
        alpha = ALPHA_DEFAULT

        if k_picked > 0:
            st.markdown("<div style='margin-top:14px;'></div>", unsafe_allow_html=True)
            st.button("RESET ROSTER", on_click=reset_roster)

    # --------------------------------------------------------------------------
    # KOLOM KANAN: REKOMENDASI
    # --------------------------------------------------------------------------
    with col_recs:
        st.markdown(
            f"""
            <div class='tracker-card-header'>
                <span>TOP {TOP_K} AI RECOMMENDATIONS</span>
                <span>REMAINING SLOTS: <b style='color:#FF4655;'>{slot_sisa}</b> / 5</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        if k_picked >= 5:
            st.markdown(
                f"""
                <div class='tracker-callout' style='border-left-color: #10B981;'>
                    <b>TEAM FORMATION COMPLETE (5/5 AGENTS)</b><br>
                    All 5 roster slots are locked for <b>{selected_map}</b>.
                </div>
                """,
                unsafe_allow_html=True
            )
            team_summary = []
            for ag in current_picked:
                wr_val, matches_cnt = WR_LOOKUP.get((selected_map, ag), (0.5, 0))
                team_summary.append({
                    "Agent": format_agent_name(ag),
                    "Role": ROLE_DICT.get(ag, "-"),
                    "Map Win Rate (%)": f"{wr_val * 100:.1f}%",
                    "VCT Matches": matches_cnt
                })
            st.markdown("<div style='font-size:11px; font-weight:800; letter-spacing:0.8px; color:#8B97A8; text-transform:uppercase; margin-top:10px; margin-bottom:6px;'>LOCKED ROSTER STATS ON THIS MAP</div>", unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(team_summary), hide_index=True)
        else:
            hasil, info = hitung_rekomendasi(selected_map, current_picked, alpha, aturan_peran)

            if info["prioritas"]:
                st.markdown(
                    f"<div class='tracker-callout tracker-callout-red'><b>ROLE PRIORITY:</b> peran wajib yang masih kosong (<b>{', '.join(info['wajib_kosong'])}</b>) diprioritaskan karena sisa slot terbatas.</div>",
                    unsafe_allow_html=True
                )
            else:
                catatan_penuh = f" Peran penuh: <b>{', '.join(info['penuh'])}</b>." if info["penuh"] else ""
                st.markdown(
                    f"<div class='tracker-callout'><b>ROLE RULES ACTIVE:</b> batas maksimum peran diterapkan.{catatan_penuh}</div>",
                    unsafe_allow_html=True
                )
            st.markdown(
                f"<div class='score-note'>SKOR = {(1 - alpha) * 100:.0f}% MODEL + {alpha * 100:.0f}% WIN RATE DI MAP INI</div>",
                unsafe_allow_html=True
            )

            for rank_no, (idx, skor, p_n, wr_v) in enumerate(hasil[:TOP_K], start=1):
                ag_name = AGENTS[idx]
                ag_role = ROLE_DICT.get(ag_name, "-")
                r_color = ROLE_COLORS.get(ag_role, "#64748B")
                main_cnt = WR_LOOKUP.get((selected_map, ag_name), (0.5, 0))[1]
                wr_class = "wr-positive" if wr_v >= 0.5 else "wr-average"

                r_col1, r_col2 = st.columns([3.8, 1.2], vertical_alignment="center")
                with r_col1:
                    st.markdown(
                        f"""
                        <div class='tracker-rec-row'>
                            <div class='rec-agent-meta'>
                                <span class='rec-rank-badge rec-rank-{rank_no}'>#{rank_no}</span>
                                {agent_img_html(ag_name, 40, r_color, square=True)}
                                <div>
                                    <div style='font-size:14px; font-weight:800; color:#FFFFFF;'>{format_agent_name(ag_name)}</div>
                                    <span class='tracker-role-pill' style='background:{r_color}; font-size:8px;'>{ag_role}</span>
                                </div>
                            </div>
                            <div class='rec-stats-box'>
                                <div class='rec-prob-val'>{skor * 100:.0f}</div>
                                <div class='rec-prob-bar-bg'>
                                    <div class='rec-prob-bar-fill' style='width:{min(skor * 100, 100.0):.1f}%;'></div>
                                </div>
                                <div class='rec-wr-text {wr_class}'>Model {p_n * 100:.1f}% &bull; {wr_v * 100:.1f}% WR &bull; {main_cnt} M</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                with r_col2:
                    st.button(
                        "+ PICK",
                        key=f"btn_pick_{ag_name}",
                        on_click=add_agent_to_roster,
                        args=(ag_name,)
                    )

            # Lineup lengkap yang disarankan (slot kosong diisi satu per satu)
            lineup = susun_lineup(selected_map, tuple(current_picked), alpha, aturan_peran)
            chips = ""
            for ag in lineup:
                r = ROLE_DICT.get(ag, "-")
                warna = ROLE_COLORS.get(r, "#64748B")
                baru = ag not in current_picked
                tepi = "#FF4655" if baru else "#232C3C"
                tag = "<div class='lineup-tag'>SUGGESTED</div>" if baru else ""
                chips += (
                    f"<div class='lineup-chip' style='border-color:{tepi}; border-top:3px solid {warna};'>"
                    f"{agent_img_html(ag, 30, warna)}"
                    f"<div class='lineup-name'>{format_agent_name(ag)}</div>"
                    f"<span class='tracker-role-pill' style='background:{warna};'>{r}</span>{tag}</div>"
                )
            st.markdown(
                "<div class='tracker-card-header' style='margin-top:12px;'><span>SUGGESTED FULL LINEUP</span></div>"
                f"<div class='lineup-row'>{chips}</div>",
                unsafe_allow_html=True
            )

            with st.expander("DETAILED SCORE MATRIX", expanded=False):
                tabel_data = []
                for r_i, (idx, skor, p_n, wr_v) in enumerate(hasil[:12], start=1):
                    ag = AGENTS[idx]
                    ag_role = ROLE_DICT.get(ag, "-")
                    is_prio = info["prioritas"] and ag_role in info["wajib_kosong"]
                    tabel_data.append({
                        "Rank": f"#{r_i}",
                        "Agent": format_agent_name(ag),
                        "Role": ag_role,
                        "Priority": "Wajib" if is_prio else "-",
                        "Model (%)": round(p_n * 100, 2),
                        "Map Win Rate (%)": round(wr_v * 100, 2),
                        "Score": round(skor * 100, 1)
                    })
                st.dataframe(pd.DataFrame(tabel_data), hide_index=True)

# ==============================================================================
# TAB 2: MAP AGENT TIER & WIN RATE
# ==============================================================================
with tab_leaderboard:
    st.markdown("<div class='tracker-card-header'><span>MAP PERFORMANCE & AGENT WIN RATES</span></div>", unsafe_allow_html=True)

    col_lb_ctrl1, col_lb_ctrl2 = st.columns([1.5, 2])
    with col_lb_ctrl1:
        map_lb = st.selectbox("Select Map Pool:", MAPS, key="lb_map")
    with col_lb_ctrl2:
        min_main_lb = st.slider("Minimum Matches Filter:", min_value=1, max_value=50, value=5)

    sub_map = df_wr_full[df_wr_full["Map"] == map_lb].copy()
    sub_map = sub_map[sub_map["dimainkan"] >= min_main_lb].sort_values("win_rate_halus", ascending=False).reset_index(drop=True)
    sub_map["Peringkat"] = range(1, len(sub_map) + 1)

    col_chart, col_tbl = st.columns([1.8, 2.2], gap="medium")
    with col_chart:
        st.markdown(f"<div style='font-size:12px; font-weight:800; color:#8B97A8; text-transform:uppercase; margin-bottom:6px;'>TOP 10 WIN RATES ON {map_lb.upper()}</div>", unsafe_allow_html=True)
        top10_plot = sub_map.head(10)[["Agent", "win_rate_halus"]].copy()
        top10_plot["Agent"] = top10_plot["Agent"].apply(format_agent_name)
        top10_plot["WR (%)"] = top10_plot["win_rate_halus"] * 100
        st.bar_chart(data=top10_plot.set_index("Agent")["WR (%)"], height=280)

    with col_tbl:
        st.markdown("<div style='font-size:12px; font-weight:800; color:#8B97A8; text-transform:uppercase; margin-bottom:6px;'>LEADERBOARD TABLE</div>", unsafe_allow_html=True)
        table_lb = sub_map[["Peringkat", "Agent", "peran", "dimainkan", "win_rate_halus"]].copy()
        table_lb.columns = ["Rank", "Agent", "Role", "Matches", "Win Rate Halus (%)"]
        table_lb["Agent"] = table_lb["Agent"].apply(format_agent_name)
        table_lb["Win Rate Halus (%)"] = (table_lb["Win Rate Halus (%)"] * 100).round(2)
        st.dataframe(table_lb, hide_index=True, height=280)

# ==============================================================================
# TAB 3: AGENT PERFORMANCE PROFILE
# ==============================================================================
with tab_profil:
    st.markdown("<div class='tracker-card-header'><span>INDIVIDUAL AGENT METRICS</span></div>", unsafe_allow_html=True)

    selected_agent = st.selectbox(
        "Select Agent:",
        sorted(AGENTS),
        index=sorted(AGENTS).index("jett") if "jett" in AGENTS else 0,
        format_func=format_agent_name,
        label_visibility="collapsed"
    )

    col_ag_pic, col_ag_info = st.columns([1, 3], gap="medium")

    with col_ag_pic:
        ag_portrait = get_agent_portrait(selected_agent)
        if ag_portrait:
            st.image(ag_portrait)

    with col_ag_info:
        sub_agent = df_wr_full[df_wr_full["Agent"] == selected_agent].sort_values("win_rate_halus", ascending=False).reset_index(drop=True)
        total_played = sub_agent["dimainkan"].sum()
        total_won = sub_agent["Total Wins By Map"].sum()
        overall_wr = (total_won / total_played * 100) if total_played > 0 else 0.0
        ag_role = ROLE_DICT.get(selected_agent, "-")
        r_badge_col = ROLE_COLORS.get(ag_role, "#64748B")

        st.markdown(
            f"""
            <div style='display:flex; align-items:center; gap:12px; margin-bottom:10px;'>
                <h2 style='margin:0; font-size:24px; font-weight:900; color:#FFFFFF; text-transform:uppercase;'>{format_agent_name(selected_agent)}</h2>
                <span class='tracker-role-pill' style='background-color:{r_badge_col}; font-size:10px; padding:3px 8px;'>{ag_role}</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        m_c1, m_c2, m_c3 = st.columns(3)
        m_c1.metric("Total Matches (VCT)", f"{total_played:,}")
        m_c2.metric("Total Wins", f"{total_won:,}")
        m_c3.metric("Global Win Rate", f"{overall_wr:.2f}%")

        st.markdown("<div style='font-size:11px; font-weight:800; color:#8B97A8; text-transform:uppercase; margin-top:10px; margin-bottom:4px;'>MAP WIN RATE BREAKDOWN</div>", unsafe_allow_html=True)
        sub_agent_chart = sub_agent[["Map", "win_rate_halus"]].copy()
        sub_agent_chart["Win Rate (%)"] = sub_agent_chart["win_rate_halus"] * 100
        st.bar_chart(data=sub_agent_chart.set_index("Map")["Win Rate (%)"], height=190)

# ==============================================================================
# TAB 4: MODEL INSIGHTS & BATASAN MODEL
# ==============================================================================
NAMA_MODEL = {"LR": "Logistic Regression", "RF": "Random Forest", "MLP": "MLP"}

def baca_tabel(nama, **kw):
    p = HASIL_DIR / nama
    return pd.read_csv(p, **kw) if p.exists() else None

with tab_tentang:
    st.markdown("<div class='tracker-card-header'><span>MODEL, DATASET & LIMITATIONS</span></div>", unsafe_allow_html=True)

    col_t1, col_t2 = st.columns([1, 1], gap="large")

    with col_t1:
        nama_model = NAMA_MODEL.get(CONFIG.get("model", ""), CONFIG.get("model", "model terbaik"))
        fs = CONFIG.get("seleksi_fitur", {})
        st.markdown(
            f"""#### Model dan Metodologi
Sistem merekomendasikan agent berikutnya pada fase pemilihan agent, berdasarkan pola komposisi tim pada turnamen **VCT 2023–2026**.

- **Jenis model:** klasifikasi multi-kelas (*Two-Stage Architecture*). Satu situasi punya beberapa jawaban yang sama-sama benar, yaitu agent-agent sisa di komposisi aslinya.
- **Model terpilih:** {nama_model}, dengan hyperparameter disetel lewat validasi berurutan (latih 2023 diuji 2024, lalu latih 2023–2024 diuji 2025) dan unggul pada evaluasi *out-of-time* 2026. Seleksi fitur: {fs.get('metode', '-')}, k = {fs.get('k', '-')}.
- **Evaluasi:** model dilatih dengan data 2023–2025 dan diuji pada 2026. Model yang dipakai aplikasi ini dilatih ulang dengan data 2023–2026, jadi tabel di bawah adalah perkiraan dari model yang dievaluasi, bukan model yang persis sama.
- **Top-1 dan top-3:** benar bila tebakan teratas (atau salah satu dari tiga teratas) ada di sisa komposisi asli.
- **Fitur model (46 fitur):** one-hot map (12), multi-hot agent yang sudah dipilih (29), jumlah agent yang sudah dipilih (1), dan hitungan peran (4). Statistik *win rate* dipisahkan ke tahap *re-ranking* pasca-model."""
        )
        t3 = baca_tabel("hasil_top3.csv", index_col=0)
        t1 = baca_tabel("hasil_top1.csv", index_col=0)
        if t3 is not None:
            st.markdown("<div style='font-size:11px; font-weight:800; color:#8B97A8; text-transform:uppercase; margin-top:8px;'>TOP-3 (UJI 2026), PER JUMLAH AGENT DIKETAHUI</div>", unsafe_allow_html=True)
            st.dataframe(t3)
        if t1 is not None:
            st.markdown("<div style='font-size:11px; font-weight:800; color:#8B97A8; text-transform:uppercase; margin-top:8px;'>TOP-1 (UJI 2026)</div>", unsafe_allow_html=True)
            st.dataframe(t1)
        tq = baca_tabel("hasil_kualitas_rekomendasi.csv")
        if tq is not None:
            st.markdown("<div style='font-size:11px; font-weight:800; color:#8B97A8; text-transform:uppercase; margin-top:8px;'>KUALITAS REKOMENDASI (UJI 2026)</div>", unsafe_allow_html=True)
            st.dataframe(tq, hide_index=True)
        if t3 is None and t1 is None:
            st.info("Tabel hasil evaluasi belum ditemukan di folder 'hasil/'. Jalankan 4_Valo_Model.ipynb.")

        st.markdown(
            f"""#### Dataset
- **8.192 komposisi** tim (5 agent berbeda per tim).
- Tiap komposisi dikembangkan menjadi 31 situasi (0 sampai 4 agent diketahui), lalu tiap agent sisa menjadi satu sampel latih.

#### Cara Rekomendasi Disusun
1. Model memberi probabilitas untuk tiap agent yang belum dipilih.
2. **Aturan peran:** agent dari peran yang sudah penuh (Duelist maksimal 2) dibuang, dan peran wajib ({', '.join(PERAN_WAJIB)}) yang masih kosong diprioritaskan saat sisa slot sebanyak peran wajib yang kosong. Batas ini diambil dari komposisi tim profesional pada hasil EDA.
3. **Skor akhir** = (1 − bobot) × skor model + bobot × win rate halus di map terpilih. Keduanya diskalakan 0–1 di antara kandidat. Win rate hanya dipakai bila agent dimainkan minimal **{MIN_MATCH}** kali di map itu, selain itu dianggap netral.
4. **Lineup lengkap** disusun dengan mengisi slot kosong satu per satu memakai agent teratas."""
        )
        st.markdown(
            r"""Win rate dihaluskan agar sampel kecil tidak menyesatkan:
$$\text{Win Rate Halus} = \frac{\text{Menang} + 10 \times 0{,}5}{\text{Dimainkan} + 10}$$"""
        )

    with col_t2:
        bobot_eksperimen = (
            f"5. **Bobot win rate ({ALPHA_DEFAULT:g}) ditentukan lewat eksperimen** pada data validasi 2025, dengan batas penurunan top-3 yang dipilih kelompok. Aturan peran diambil dari hasil EDA."
            if CONFIG else
            "5. **Bobot win rate dan aturan peran dipilih manual** dan belum dievaluasi secara terpisah."
        )
        st.markdown(
            f"""#### Batasan
1. **Data turnamen profesional.** Model dilatih dari pertandingan VCT dan belum diuji pada data ranked publik, yang pola pemilihan agent-nya bisa berbeda.

2. **Meta berubah.** Agent dan peta berubah dari waktu ke waktu (patch, agent baru, rotasi peta). Data mencerminkan tren historis, bukan kondisi patch terkini.

3. **Agent dan peta dengan data sedikit.** Veto dan Miks hanya ada di data 2026, dan peta Corrode punya data paling sedikit, sehingga rekomendasi untuk mereka kurang andal.

4. **Win rate dipengaruhi kekuatan tim**, tidak hanya komposisi agent, dan bisa berisik bila sampel kecil.

{bobot_eksperimen}

6. **Faktor yang tidak dimodelkan:** kenyamanan pemain dengan agent tertentu, counter-pick terhadap agent lawan, dan urutan menyerang atau bertahan."""
        )