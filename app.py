"""
Dashboard Penjadwalan Cerdas Berbasis Algoritma Graph Greedy (Graph Coloring)
Mini Project EAS — Matematika Diskrit (S1 Sains Data ITS)
"""

from __future__ import annotations

import csv
import html
import io
import json
import random
from typing import Any

import networkx as nx
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.algorithms import (
    ALGORITHM_META,
    build_conflict_graph,
    compare_algorithms,
    run_algorithm,
)
from src.exporter import (
    build_schedule_dataframe,
    export_to_csv_bytes,
    export_to_excel_bytes,
)
from src.presets import (
    DEFAULT_DAYS,
    DEFAULT_SESSIONS,
    PRESETS,
    generate_csv_template,
    get_color_style,
    get_preset_items,
    get_slot_info,
    get_slot_label,
    hex_to_rgba,
    parse_uploaded_csv,
)
from src.visualizer import (
    compute_deterministic_layout,
    create_comparison_chart,
    create_plotly_graph,
    create_pyvis_html,
)

# =============================================================================
# KONFIGURASI IDENTITAS MAHASISWA / PROYEK (Ubah di sini)
# =============================================================================
PROJECT_IDENTITY: dict[str, str] = {
    "nama": "Bahrur Rizqi",
    "nrp": "5052251029",
    "mata_kuliah": "Matematika Diskrit (Mini Project EAS)",
    "prodi": "S1 Sains Data — ITS",
}

CURRICULUM_URL = (
    "https://www.its.ac.id/statistika/akademik/program-studi/s1-sains-data/kurikulum-2023-2028/"
)

# =============================================================================
# KONFIGURASI HALAMAN & GAYA RINGAN (CLEAN MODERN LIGHT)
# =============================================================================
st.set_page_config(
    page_title="Penjadwalan Cerdas — Graph Greedy (Sains Data ITS)",
    page_icon="🗓️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 3.8rem;
        padding-bottom: 2.0rem;
        max-width: 1440px;
    }

    .hero-banner {
        background: linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);
        border: 1px solid #DBEAFE;
        border-radius: 12px;
        padding: 0.65rem 1.05rem;
        margin-bottom: 0.65rem;
    }
    .hero-head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.4rem 0.75rem;
    }
    .hero-title {
        font-size: 1.26rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0;
        line-height: 1.25;
    }
    .hero-subtitle {
        font-size: 0.84rem;
        color: #475569;
        margin: 0.2rem 0 0 0;
    }
    .pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
    }
    .info-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        font-size: 0.76rem;
        font-weight: 600;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        color: #1E293B;
    }
    .info-pill.primary {
        background: #DBEAFE;
        border-color: #93C5FD;
        color: #1E3A8A;
    }
    .load-strip {
        display: flex;
        flex-wrap: wrap;
        gap: 0.42rem;
        margin: 0.35rem 0 0.75rem 0;
    }
    .load-chip {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 0.22rem 0.62rem;
        border-radius: 8px;
        border: 1px solid transparent;
    }
    .load-dot {
        width: 8px;
        height: 8px;
        border-radius: 999px;
        display: inline-block;
    }

    /* Kartu KPI st.metric */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetricLabel"] p {
        font-size: 0.81rem;
        font-weight: 600;
        color: #475569;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.48rem;
        font-weight: 700;
        color: #0F172A;
    }

    /* Kartu narasi langkah greedy */
    .step-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid #2563EB;
        border-radius: 12px;
        padding: 0.95rem 1rem;
        margin-top: 0.65rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .step-badge {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 700;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        color: #FFFFFF;
        margin-bottom: 0.45rem;
    }
    .step-node-title {
        font-size: 1.03rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0.12rem 0 0.42rem 0;
    }
    .step-reason {
        font-size: 0.89rem;
        line-height: 1.5;
        color: #1E293B;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 0.62rem 0.72rem;
        margin: 0.5rem 0;
    }
    .step-meta-list {
        font-size: 0.82rem;
        color: #475569;
        margin: 0.32rem 0 0 0;
        line-height: 1.55;
    }
    .slot-chip {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 600;
        padding: 0.14rem 0.5rem;
        border-radius: 6px;
        margin: 0.1rem 0.2rem 0.1rem 0;
    }

    /* Grid Kalender Jadwal */
    .cal-table-wrap {
        overflow-x: auto;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        background: #FFFFFF;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .cal-table {
        width: 100%;
        border-collapse: collapse;
        min-width: 700px;
        font-size: 0.85rem;
    }
    .cal-table th {
        background: #1E3A8A;
        color: #FFFFFF;
        font-weight: 600;
        padding: 0.68rem 0.75rem;
        text-align: left;
        border: 1px solid #1E40AF;
    }
    .cal-table td {
        vertical-align: top;
        padding: 0.62rem;
        border: 1px solid #E2E8F0;
        background: #FFFFFF;
    }
    .cal-session-cell {
        background: #F8FAFC !important;
        font-weight: 600;
        color: #1E293B;
        width: 155px;
        white-space: nowrap;
    }
    .cal-slot-box {
        border-radius: 10px;
        padding: 0.52rem 0.62rem;
        border: 1px solid transparent;
    }
    .cal-slot-tag {
        display: inline-block;
        font-size: 0.71rem;
        font-weight: 700;
        color: #FFFFFF;
        padding: 0.12rem 0.48rem;
        border-radius: 999px;
        margin-bottom: 0.42rem;
    }
    .cal-item-card {
        background: rgba(255, 255, 255, 0.9);
        border-radius: 7px;
        padding: 0.36rem 0.48rem;
        margin-bottom: 0.34rem;
        border-left: 3px solid transparent;
    }
    .cal-item-card:last-child {
        margin-bottom: 0;
    }
    .cal-item-name {
        font-weight: 600;
        color: #0F172A;
        font-size: 0.83rem;
    }
    .cal-item-meta {
        font-size: 0.73rem;
        color: #475569;
    }
    .cal-empty {
        color: #94A3B8;
        font-size: 0.82rem;
        text-align: center;
        padding: 0.85rem 0;
    }

    /* Footer identitas sidebar */
    .identity-box {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.75rem 0.85rem;
        font-size: 0.8rem;
        color: #334155;
        line-height: 1.55;
    }
    .identity-box strong {
        color: #0F172A;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_clean_html(raw_html: str) -> None:
    """Render HTML tanpa indentasi/baris kosong agar Markdown tidak mengubah tag menjadi blok kode."""
    compact = "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


# =============================================================================
# FUNGSI CACHING (MENCEGAH KOMPUTASI BERULANG SAAT INTERAKSI / AUTO-PLAY)
# =============================================================================
@st.cache_data(show_spinner=False)
def cached_layout(items_json: str) -> dict[str, tuple[float, float]]:
    """Cache koordinat graf deterministik berdasarkan daftar item."""
    items = json.loads(items_json)
    graph = build_conflict_graph(items)
    return compute_deterministic_layout(graph, seed=42)


@st.cache_data(show_spinner=False)
def cached_comparison(
    items_json: str,
    max_per_slot: int | None,
    days_tuple: tuple[str, ...],
    sessions_tuple: tuple[str, ...],
) -> list[dict[str, Any]]:
    """Cache hasil benchmark 3 algoritma agar tidak dihitung ulang tiap langkah simulasi."""
    items = json.loads(items_json)
    graph = build_conflict_graph(items)
    days_list = list(days_tuple)
    sessions_list = list(sessions_tuple)
    slot_fn = lambda c: get_slot_label(c, days=days_list, sessions=sessions_list)
    return compare_algorithms(graph=graph, max_per_slot=max_per_slot, slot_label_fn=slot_fn)


@st.cache_data(show_spinner=False)
def cached_clique_number(items_json: str) -> int | None:
    """Hitung Clique Number ω(G) sebagai batas bawah teoritis jumlah slot (untuk graf ≤ 40 vertex)."""
    items = json.loads(items_json)
    graph = build_conflict_graph(items)
    n = graph.number_of_nodes()
    if n == 0:
        return 0
    if n > 40:
        return None
    return max((len(clique) for clique in nx.find_cliques(graph)), default=0)


def items_to_csv_bytes(items: list[dict[str, Any]]) -> bytes:
    """Ekspor daftar kegiatan & konflik saat ini menjadi file CSV siap unggah ulang."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Item", "Kategori_Opsional", "Konflik"])
    for it in items:
        writer.writerow(
            [
                str(it.get("name", "")).strip(),
                str(it.get("category", "Umum") or "Umum").strip(),
                ";".join(str(c).strip() for c in it.get("conflicts", []) if str(c).strip()),
            ]
        )
    return output.getvalue().encode("utf-8-sig")


@st.cache_data(show_spinner=False)
def cached_export_bytes(
    items_json: str,
    algo_key: str,
    max_per_slot: int | None,
    days_tuple: tuple[str, ...],
    sessions_tuple: tuple[str, ...],
    dataset_label: str,
) -> tuple[bytes, bytes]:
    """Cache file CSV dan Excel (.xlsx) agar tidak dibangun ulang pada setiap rerun UI."""
    items = json.loads(items_json)
    graph = build_conflict_graph(items)
    days_list = list(days_tuple)
    sessions_list = list(sessions_tuple)
    slot_fn = lambda c: get_slot_label(c, days=days_list, sessions=sessions_list)
    res = run_algorithm(graph, algo_key, max_per_slot=max_per_slot, slot_label_fn=slot_fn)
    df = build_schedule_dataframe(graph, res["coloring"], days=days_list, sessions=sessions_list)
    meta = {
        "algorithm": res["algorithm"],
        "dataset": dataset_label,
        "num_colors": res["metrics"]["num_colors"],
        "conflict_count": res["metrics"]["conflict_count"],
        "max_per_slot": max_per_slot,
    }
    return export_to_csv_bytes(df), export_to_excel_bytes(
        df=df,
        days=days_list,
        sessions=sessions_list,
        metadata=meta,
    )


# =============================================================================
# INISIALISASI SESSION STATE
# =============================================================================
def init_session_state() -> None:
    """Inisialisasi state aplikasi — langsung memuat EAS Semester 3 Sains Data ITS agar siap demo."""
    if "active_preset_id" not in st.session_state:
        st.session_state["active_preset_id"] = "eas_kecil"
    if "manual_items" not in st.session_state:
        st.session_state["manual_items"] = get_preset_items("eas_kecil")
    if "manual_feedback" not in st.session_state:
        st.session_state["manual_feedback"] = None
    if "manual_edit_rev" not in st.session_state:
        st.session_state["manual_edit_rev"] = 0
    if "uploaded_items" not in st.session_state:
        st.session_state["uploaded_items"] = None
    if "uploaded_filename" not in st.session_state:
        st.session_state["uploaded_filename"] = ""
    if "days_text" not in st.session_state:
        st.session_state["days_text"] = ", ".join(DEFAULT_DAYS)
    if "sessions_text" not in st.session_state:
        st.session_state["sessions_text"] = "\n".join(DEFAULT_SESSIONS)
    if "sim_step" not in st.session_state:
        st.session_state["sim_step"] = None
    if "sim_signature" not in st.session_state:
        st.session_state["sim_signature"] = ""
    if "auto_play" not in st.session_state:
        st.session_state["auto_play"] = False
    if "autoplay_speed" not in st.session_state:
        st.session_state["autoplay_speed"] = "Cepat (0,8 dtk)"
    if "schedule_days_sig" not in st.session_state:
        st.session_state["schedule_days_sig"] = ()


def parse_days_and_sessions() -> tuple[list[str], list[str]]:
    """Ambil daftar hari unik dan sesi yang valid dari pengaturan sidebar."""
    raw_days = st.session_state.get("days_text", ", ".join(DEFAULT_DAYS))
    days = list(dict.fromkeys(d.strip() for d in raw_days.split(",") if d.strip())) or list(DEFAULT_DAYS)

    raw_sessions = st.session_state.get("sessions_text", "\n".join(DEFAULT_SESSIONS))
    sessions = [s.strip() for s in raw_sessions.splitlines() if s.strip()] or list(DEFAULT_SESSIONS)
    return days, sessions


def make_run_signature(
    items_json: str,
    algo_key: str,
    max_per_slot: int | None,
) -> str:
    """Buat tanda tangan deterministik untuk mendeteksi perubahan data/algoritma."""
    return f"{algo_key}|{max_per_slot}|{items_json}"


# =============================================================================
# SIDEBAR — SUMBER DATA, ALGORITMA, KAPASITAS, & PROGRESSIVE DISCLOSURE
# =============================================================================
def _handle_add_manual_item() -> None:
    """Callback aman untuk menambah kegiatan baru sekaligus mengosongkan kotak input."""
    clean_name = st.session_state.get("manual_new_name", "").strip()
    clean_cat = st.session_state.get("manual_new_cat", "").strip() or "Umum"
    selected_confs = list(st.session_state.get("manual_new_conflicts", []))
    existing_names = [it["name"] for it in st.session_state["manual_items"]]

    if not clean_name:
        st.session_state["manual_feedback"] = ("warning", "Nama kegiatan tidak boleh kosong.")
        return
    if clean_name.lower() in {n.lower() for n in existing_names}:
        st.session_state["manual_feedback"] = ("warning", f"Kegiatan '{clean_name}' sudah ada di daftar.")
        return

    st.session_state["manual_items"].append(
        {
            "name": clean_name,
            "category": clean_cat,
            "conflicts": selected_confs,
        }
    )
    for it in st.session_state["manual_items"]:
        if it["name"] in selected_confs and clean_name not in it["conflicts"]:
            it["conflicts"].append(clean_name)

    # Kosongkan form input agar siap menerima masukan berikutnya
    st.session_state["manual_new_name"] = ""
    st.session_state["manual_new_cat"] = "Semester 3"
    st.session_state["manual_new_conflicts"] = []
    st.session_state["manual_edit_rev"] = st.session_state.get("manual_edit_rev", 0) + 1
    st.session_state["manual_feedback"] = ("success", f"'{clean_name}' berhasil ditambahkan.")


def _handle_reset_schedule_cfg() -> None:
    """Callback aman untuk mengembalikan daftar hari dan sesi ke konfigurasi bawaan."""
    st.session_state["days_text"] = ", ".join(DEFAULT_DAYS)
    st.session_state["sessions_text"] = "\n".join(DEFAULT_SESSIONS)


def _handle_shuffle_manual_items() -> None:
    """Acak urutan input vertex untuk mendemonstrasikan sensitivitas urutan pada Basic Greedy."""
    items_copy = list(st.session_state["manual_items"])
    if len(items_copy) > 1:
        random.shuffle(items_copy)
        st.session_state["manual_items"] = items_copy
        st.session_state["manual_feedback"] = (
            "info",
            "Urutan input vertex diacak — cek dampaknya pada jumlah slot Basic Greedy!",
        )


def _handle_load_padat_preset() -> None:
    """Callback pintas untuk langsung memuat preset Padat (16 MK) dari Tab Perbandingan."""
    st.session_state["data_source_mode"] = "Dataset Preset"
    st.session_state["active_preset_id"] = "eas_padat"
    st.session_state["preset_selector"] = "eas_padat"


def render_sidebar() -> tuple[list[dict[str, Any]], str, str, int | None, list[str], list[str]]:
    """Render sidebar dan kembalikan konfigurasi aktif."""
    with st.sidebar:
        st.markdown("### ⚙️ Konfigurasi Penjadwalan")
        st.caption("Pilih dataset, algoritma Graph Coloring, dan aturan ruangan.")

        # 1. Sumber Data
        data_source = st.radio(
            "Sumber Data",
            options=["Dataset Preset", "Edit Manual", "Upload CSV"],
            index=0,
            key="data_source_mode",
        )

        active_items: list[dict[str, Any]] = []
        dataset_label = ""

        if data_source == "Dataset Preset":
            preset_keys = list(PRESETS.keys())
            default_idx = preset_keys.index(st.session_state["active_preset_id"])
            selected_preset = st.selectbox(
                "Pilih Dataset Preset",
                options=preset_keys,
                index=default_idx,
                format_func=lambda k: PRESETS[k]["title"],
                key="preset_selector",
            )
            st.session_state["active_preset_id"] = selected_preset
            st.caption(PRESETS[selected_preset]["description"])
            active_items = get_preset_items(selected_preset)
            dataset_label = PRESETS[selected_preset]["title"]

        elif data_source == "Edit Manual":
            st.caption("Tambah, ubah konflik, acak urutan input, atau hapus kegiatan secara langsung.")

            fb = st.session_state.get("manual_feedback")
            if fb:
                level, msg = fb
                if level == "success":
                    st.success(msg)
                elif level == "warning":
                    st.warning(msg)
                else:
                    st.info(msg)
                st.session_state["manual_feedback"] = None

            with st.expander("➕ Tambah Kegiatan Baru", expanded=False):
                existing_names = [it["name"] for it in st.session_state["manual_items"]]
                if "manual_new_cat" not in st.session_state:
                    st.session_state["manual_new_cat"] = "Semester 3"
                st.text_input(
                    "Nama Kegiatan / Mata Kuliah",
                    key="manual_new_name",
                    placeholder="Contoh: Komputasi Statistik",
                )
                st.text_input("Kategori (Opsional)", key="manual_new_cat")
                st.multiselect(
                    "Konflik Dengan",
                    options=existing_names,
                    key="manual_new_conflicts",
                    placeholder="Pilih kegiatan yang bentrok...",
                )
                st.button(
                    "Tambahkan Kegiatan",
                    type="primary",
                    width="stretch",
                    key="btn_add_manual",
                    on_click=_handle_add_manual_item,
                )

            with st.expander("✏️ Kelola, Acak Urutan, / Hapus Kegiatan", expanded=False):
                current_items = st.session_state["manual_items"]
                if not current_items:
                    st.info("Daftar kegiatan masih kosong.")
                else:
                    all_names = [it["name"] for it in current_items]
                    target_name = st.selectbox("Pilih Kegiatan", options=all_names, key="manual_edit_target")
                    target_obj = next(it for it in current_items if it["name"] == target_name)
                    other_names = [n for n in all_names if n != target_name]
                    current_confs = [c for c in target_obj.get("conflicts", []) if c in other_names]

                    edit_rev = st.session_state.get("manual_edit_rev", 0)
                    updated_confs = st.multiselect(
                        "Daftar Konflik",
                        options=other_names,
                        default=current_confs,
                        key=f"edit_confs_{target_name}_{edit_rev}",
                    )
                    col_save, col_del = st.columns(2)
                    with col_save:
                        if st.button("Simpan Konflik", width="stretch", key="btn_save_confs"):
                            target_obj["conflicts"] = list(updated_confs)
                            for it in current_items:
                                if it["name"] == target_name:
                                    continue
                                if it["name"] in updated_confs:
                                    if target_name not in it["conflicts"]:
                                        it["conflicts"].append(target_name)
                                else:
                                    it["conflicts"] = [c for c in it["conflicts"] if c != target_name]
                            st.session_state["manual_edit_rev"] = edit_rev + 1
                            st.session_state["manual_feedback"] = ("success", "Konflik berhasil diperbarui.")
                            st.rerun()
                    with col_del:
                        if st.button("Hapus", width="stretch", key="btn_del_manual"):
                            st.session_state["manual_items"] = [
                                {
                                    "name": it["name"],
                                    "category": it["category"],
                                    "conflicts": [c for c in it["conflicts"] if c != target_name],
                                }
                                for it in current_items
                                if it["name"] != target_name
                            ]
                            st.session_state["manual_edit_rev"] = edit_rev + 1
                            st.session_state["manual_feedback"] = ("success", f"'{target_name}' dihapus.")
                            st.rerun()

                    st.button(
                        "🔀 Acak Urutan Input Vertex",
                        width="stretch",
                        key="btn_shuffle_manual",
                        on_click=_handle_shuffle_manual_items,
                        help="Mengacak urutan input membantu mengamati sensitivitas Basic Greedy terhadap urutan data.",
                    )
                    st.download_button(
                        label="⬇️ Simpan Data Manual ke CSV",
                        data=items_to_csv_bytes(current_items),
                        file_name="data_manual_jadwal.csv",
                        mime="text/csv",
                        width="stretch",
                        key="btn_export_manual_csv",
                    )

                st.divider()
                reload_preset = st.selectbox(
                    "Salin ulang dari preset",
                    options=list(PRESETS.keys()),
                    format_func=lambda k: PRESETS[k]["short_title"],
                    key="manual_reload_preset",
                )
                if st.button("Muat Preset ke Editor Manual", width="stretch", key="btn_reload_manual"):
                    st.session_state["manual_items"] = get_preset_items(reload_preset)
                    st.session_state["manual_edit_rev"] = st.session_state.get("manual_edit_rev", 0) + 1
                    st.rerun()

            active_items = st.session_state["manual_items"]
            dataset_label = f"Data Manual ({len(active_items)} Kegiatan)"

        else:  # Upload CSV
            with st.expander("📤 Upload File CSV & Template", expanded=True):
                st.download_button(
                    label="⬇️ Unduh Template CSV (Sem. 3 Sains Data)",
                    data=generate_csv_template().encode("utf-8-sig"),
                    file_name="template_jadwal_sains_data_its.csv",
                    mime="text/csv",
                    width="stretch",
                )
                st.caption("Format kolom: `Item,Kategori_Opsional,Konflik` (pisah konflik dengan `;`).")
                uploaded = st.file_uploader("Unggah file CSV", type=["csv"], key="csv_uploader")

                if uploaded is not None:
                    parsed_items, err_msg, warn_list = parse_uploaded_csv(uploaded.getvalue())
                    if err_msg:
                        st.error(err_msg)
                    elif parsed_items is not None:
                        st.session_state["uploaded_items"] = parsed_items
                        st.session_state["uploaded_filename"] = uploaded.name
                        st.success(f"Berhasil memuat {len(parsed_items)} kegiatan dari `{uploaded.name}`.")
                        for w in warn_list:
                            st.warning(w)
                else:
                    # Reset data CSV lama saat pengguna menghapus file dari uploader (tombol ×)
                    st.session_state["uploaded_items"] = None
                    st.session_state["uploaded_filename"] = ""
                    st.caption("Belum ada CSV diunggah — menggunakan preset default sementara.")

            if st.session_state["uploaded_items"]:
                active_items = st.session_state["uploaded_items"]
                dataset_label = f"CSV: {st.session_state['uploaded_filename']}"
            else:
                active_items = get_preset_items(st.session_state["active_preset_id"])
                dataset_label = f"Default ({PRESETS[st.session_state['active_preset_id']]['short_title']})"

        st.divider()

        # 2. Pilih Algoritma Utama
        algo_keys = list(ALGORITHM_META.keys())
        selected_algo = st.selectbox(
            "Algoritma Utama",
            options=algo_keys,
            index=0,
            format_func=lambda k: ALGORITHM_META[k]["name"],
            key="selected_algo",
        )
        st.caption(
            f"{ALGORITHM_META[selected_algo]['description']} "
            f"Kompleksitas: `{ALGORITHM_META[selected_algo]['complexity']}`."
        )

        # 3. Toggle Batas Kapasitas Ruangan
        enable_cap = st.toggle(
            "Aktifkan Batas Kapasitas Ruangan per Slot",
            value=False,
            key="enable_capacity",
            help="Membatasi jumlah kegiatan maksimal yang dapat berjalan paralel pada satu slot waktu.",
        )
        max_per_slot: int | None = None
        if enable_cap:
            max_per_slot = int(
                st.number_input(
                    "Maksimal kegiatan per slot waktu",
                    min_value=1,
                    max_value=25,
                    value=3,
                    step=1,
                    key="capacity_value",
                )
            )

        st.divider()

        # 4. Progressive Disclosure: Pengaturan Hari & Sesi Waktu
        with st.expander("🗓️ Pengaturan Hari & Sesi Waktu", expanded=False):
            st.text_input(
                "Daftar Hari (pisahkan dengan koma)",
                key="days_text",
                help="Contoh: Senin, Selasa, Rabu, Kamis, Jumat",
            )
            st.text_area(
                "Daftar Sesi per Hari (1 sesi per baris)",
                key="sessions_text",
                height=105,
                help="Jika kebutuhan slot melebihi daftar ini, label otomatis dibuat sebagai 'Hari ke-N Sesi M'.",
            )
            st.button(
                "Kembalikan Jadwal Default",
                width="stretch",
                key="btn_reset_schedule_cfg",
                on_click=_handle_reset_schedule_cfg,
            )

        days, sessions = parse_days_and_sessions()

        # 5. Footer Identitas Proyek (NRP & Prodi Sains Data ITS)
        with st.expander("🎓 Identitas Proyek", expanded=False):
            render_clean_html(
                f"""
                <div class="identity-box">
                    <strong>Nama:</strong> {html.escape(PROJECT_IDENTITY['nama'])}<br>
                    <strong>NRP:</strong> {html.escape(PROJECT_IDENTITY['nrp'])}<br>
                    <strong>Mata Kuliah:</strong> {html.escape(PROJECT_IDENTITY['mata_kuliah'])}<br>
                    <strong>Prodi:</strong> {html.escape(PROJECT_IDENTITY['prodi'])}
                </div>
                """
            )

    return active_items, dataset_label, selected_algo, max_per_slot, days, sessions


# =============================================================================
# KOMPONEN BANTU VISUALISASI TAB
# =============================================================================
def render_step_narrative_card(
    step_num: int,
    total_steps: int,
    steps: list[dict[str, Any]],
    algo_name: str,
    days: list[str],
    sessions: list[str],
) -> None:
    """Render kartu narasi real-time untuk langkah simulasi aktif."""
    if total_steps == 0:
        st.info("Tidak ada kegiatan untuk disimulasikan.")
        return

    if step_num <= 0:
        render_clean_html(
            f"""
            <div class="step-card" style="border-left-color: #64748B;">
                <span class="step-badge" style="background: #64748B;">Langkah 0 / {total_steps} · Kondisi Awal</span>
                <div class="step-node-title">Semua Vertex Belum Dijadwalkan</div>
                <div class="step-reason">
                    Graf konflik telah terbentuk dengan {total_steps} kegiatan. Klik <strong>Next</strong>,
                    geser slider, atau tekan <strong>Auto-Play</strong> untuk melihat bagaimana algoritma
                    <strong>{html.escape(algo_name)}</strong> menetapkan slot waktu langkah demi langkah.
                </div>
            </div>
            """
        )
        return

    step_data = steps[step_num - 1]
    assigned_color = step_data["assigned_color"]
    slot_info = get_slot_info(assigned_color, days=days, sessions=sessions)
    c_style = slot_info["color"]

    if step_data["forbidden_colors"]:
        chips = []
        for fc in step_data["forbidden_colors"]:
            f_info = get_slot_info(fc, days=days, sessions=sessions)
            fc_style = f_info["color"]
            chips.append(
                f'<span class="slot-chip" style="background:{fc_style["bg"]}; color:{fc_style["text"]}; '
                f'border:1px solid {fc_style["border"]};">{html.escape(f_info["short_label"])}</span>'
            )
        forbidden_html = "".join(chips)
    else:
        forbidden_html = '<span style="color:#64748B;">Tidak ada (belum ada tetangga terjadwal)</span>'

    full_html = ""
    if step_data.get("full_colors"):
        fchips = []
        for fc in step_data["full_colors"]:
            f_info = get_slot_info(fc, days=days, sessions=sessions)
            fchips.append(
                f'<span class="slot-chip" style="background:#FEE2E2; color:#991B1B; '
                f'border:1px solid #FCA5A5;">{html.escape(f_info["short_label"])} (Penuh)</span>'
            )
        full_html = f"<br><strong>Dilewati (Kapasitas Penuh):</strong> {''.join(fchips)}"

    neighbors_str = ", ".join(step_data["neighbors"]) if step_data["neighbors"] else "Tidak ada"

    render_clean_html(
        f"""
        <div class="step-card" style="border-left-color: {c_style['fill']};">
            <span class="step-badge" style="background: {c_style['fill']};">
                Langkah {step_num} / {total_steps} · Slot {assigned_color + 1}
            </span>
            <div class="step-node-title">{html.escape(step_data['current_node'])}</div>
            <div class="step-reason">{html.escape(step_data['reason'])}</div>
            <div class="step-meta-list">
                <strong>Slot Terpilih:</strong>
                <span class="slot-chip" style="background:{c_style['fill']}; color:#FFFFFF;">
                    {html.escape(slot_info['label'])}
                </span><br>
                <strong>Jumlah Konflik (Degree):</strong> {step_data['degree']}
                &nbsp;|&nbsp; <strong>Saturasi:</strong> {step_data['saturation_degree']}<br>
                <strong>Slot Terlarang (Tetangga):</strong> {forbidden_html}{full_html}<br>
                <strong>Tetangga Konflik:</strong> {html.escape(neighbors_str)}
            </div>
        </div>
        """
    )


def _render_simulation_body(
    graph: Any,
    steps: list[dict[str, Any]],
    algo_name: str,
    pos: dict[str, tuple[float, float]],
    days: list[str],
    sessions: list[str],
    advance_tick: bool = False,
) -> None:
    """Isi panel Simulasi Graph Greedy — dijalankan dalam @st.fragment agar ringan & mulus."""
    total_steps = len(steps)

    if advance_tick and st.session_state.get("auto_play", False):
        if not st.session_state.pop("_skip_next_tick", False):
            if int(st.session_state["sim_step"]) < total_steps:
                next_val = int(st.session_state["sim_step"]) + 1
                st.session_state["sim_step"] = next_val
                st.session_state["sim_step_slider"] = next_val
                if next_val >= total_steps:
                    # Selesai di langkah terakhir -> hentikan timer pada siklus berikutnya
                    st.session_state["auto_play"] = False
                    st.rerun(scope="app")
            else:
                st.session_state["auto_play"] = False
                st.rerun(scope="app")

    top_left, top_right = st.columns([2, 1])
    with top_left:
        viz_mode = st.radio(
            "Mode Visualisasi Graf",
            options=["Plotly Interaktif (Default)", "PyVis Drag-and-Drop"],
            horizontal=True,
            key="viz_mode_radio",
        )
    with top_right:
        st.caption(
            "Angka di lingkaran = nomor slot · Border hitam = node aktif · Garis merah = konflik aktif."
        )

    col_graph, col_ctrl = st.columns([2, 1], gap="medium")

    current_step = max(0, min(int(st.session_state["sim_step"]), total_steps))
    if current_step == 0 or total_steps == 0:
        active_snapshot: dict[str, int] = {}
        active_node: str | None = None
    else:
        step_obj = steps[current_step - 1]
        active_snapshot = step_obj["coloring_snapshot"]
        active_node = step_obj["current_node"]

    with col_graph:
        if viz_mode == "Plotly Interaktif (Default)":
            fig = create_plotly_graph(
                graph=graph,
                coloring_snapshot=active_snapshot,
                current_node=active_node,
                pos=pos,
                days=days,
                sessions=sessions,
                height=560,
            )
            st.plotly_chart(
                fig,
                width="stretch",
                config={"displayModeBar": True, "scrollZoom": True, "displaylogo": False},
            )
        else:
            if graph.number_of_nodes() == 0:
                st.info("Belum ada kegiatan pada graf.")
            else:
                pyvis_html = create_pyvis_html(
                    graph=graph,
                    coloring_snapshot=active_snapshot,
                    current_node=active_node,
                    pos=pos,
                    days=days,
                    sessions=sessions,
                    height="560px",
                )
                if hasattr(st, "iframe"):
                    st.iframe(pyvis_html, height=580)
                else:
                    components.html(pyvis_html, height=580, scrolling=False)
                st.caption(
                    "ℹ️ Saat mode PyVis aktif, menekan **Auto-Play** otomatis beralih ke mode Plotly Interaktif agar animasi bebas kedip."
                )

    with col_ctrl:
        st.markdown("#### 🎛️ Kontrol Simulasi")

        def _on_slider_change() -> None:
            st.session_state["auto_play"] = False
            st.session_state["sim_step"] = int(st.session_state["sim_step_slider"])

        def _go_prev() -> None:
            st.session_state["auto_play"] = False
            new_v = max(0, int(st.session_state["sim_step"]) - 1)
            st.session_state["sim_step"] = new_v
            st.session_state["sim_step_slider"] = new_v

        def _go_next() -> None:
            st.session_state["auto_play"] = False
            new_v = min(total_steps, int(st.session_state["sim_step"]) + 1)
            st.session_state["sim_step"] = new_v
            st.session_state["sim_step_slider"] = new_v

        def _go_reset() -> None:
            st.session_state["auto_play"] = False
            st.session_state["sim_step"] = 0
            st.session_state["sim_step_slider"] = 0

        if total_steps > 0:
            # Pastikan nilai widget slider selalu selaras & berada dalam rentang [0, total_steps]
            if (
                "sim_step_slider" not in st.session_state
                or st.session_state["sim_step_slider"] != current_step
            ):
                st.session_state["sim_step_slider"] = current_step

            st.slider(
                "Langkah Simulasi (0 s/d N)",
                min_value=0,
                max_value=total_steps,
                step=1,
                key="sim_step_slider",
                on_change=_on_slider_change,
                help="Geser untuk meninjau keputusan pewarnaan di setiap langkah tanpa reload halaman.",
            )
            st.progress(current_step / total_steps if total_steps > 0 else 0.0)

        b1, b2, b3 = st.columns(3)
        with b1:
            st.button(
                "◀ Prev",
                on_click=_go_prev,
                disabled=(current_step <= 0),
                width="stretch",
                key="btn_sim_prev",
            )
        with b2:
            st.button(
                "Next ▶",
                on_click=_go_next,
                disabled=(current_step >= total_steps),
                width="stretch",
                key="btn_sim_next",
            )
        with b3:
            st.button(
                "↺ Reset",
                on_click=_go_reset,
                disabled=(total_steps == 0),
                width="stretch",
                key="btn_sim_reset",
            )

        def _toggle_autoplay() -> None:
            if bool(st.session_state.get("auto_play", False)):
                st.session_state["auto_play"] = False
            else:
                if st.session_state.get("viz_mode_radio") != "Plotly Interaktif (Default)":
                    st.session_state["viz_mode_radio"] = "Plotly Interaktif (Default)"
                if int(st.session_state["sim_step"]) >= total_steps:
                    st.session_state["sim_step"] = 0
                    st.session_state["sim_step_slider"] = 0
                st.session_state["auto_play"] = True
                st.session_state["_skip_next_tick"] = True

        def _on_speed_change() -> None:
            st.session_state["_autoplay_speed_changed"] = True
            st.session_state["_skip_next_tick"] = True

        st.radio(
            "Kecepatan Auto-Play",
            options=["Cepat (0,8 dtk)", "Presentasi (1,8 dtk)"],
            horizontal=True,
            key="autoplay_speed",
            on_change=_on_speed_change,
        )
        if st.session_state.pop("_autoplay_speed_changed", False) and st.session_state.get("auto_play", False):
            st.session_state["_skip_next_tick"] = True
            st.rerun(scope="app")

        is_playing = bool(st.session_state.get("auto_play", False))
        play_label = "⏹️ Hentikan Auto-Play" if is_playing else "▶️ Auto-Play Simulasi"
        if st.button(
            play_label,
            type="primary" if not is_playing else "secondary",
            disabled=(total_steps == 0),
            width="stretch",
            key="btn_sim_autoplay",
            on_click=_toggle_autoplay,
        ):
            st.rerun(scope="app")

        render_step_narrative_card(
            step_num=current_step,
            total_steps=total_steps,
            steps=steps,
            algo_name=algo_name,
            days=days,
            sessions=sessions,
        )

    with st.expander("📝 Lihat Seluruh Riwayat Langkah (Trace Log)", expanded=False):
        if steps:
            trace_rows = [
                {
                    "Langkah": s["step"],
                    "Kegiatan (Vertex)": s["current_node"],
                    "Konflik (Degree)": s["degree"],
                    "Saturasi": s["saturation_degree"],
                    "Slot Terpilih": s["assigned_label"],
                    "Penjelasan Keputusan": s["reason"],
                }
                for s in steps
            ]
            st.dataframe(pd.DataFrame(trace_rows), hide_index=True, width="stretch")
        else:
            st.info("Belum ada langkah simulasi.")


@st.fragment
def simulation_fragment_idle(
    graph: Any,
    steps: list[dict[str, Any]],
    algo_name: str,
    pos: dict[str, tuple[float, float]],
    days: list[str],
    sessions: list[str],
) -> None:
    """Fragment simulasi mode normal (tanpa polling)."""
    _render_simulation_body(graph, steps, algo_name, pos, days, sessions, advance_tick=False)


@st.fragment(run_every=0.8)
def simulation_fragment_autoplay_fast(
    graph: Any,
    steps: list[dict[str, Any]],
    algo_name: str,
    pos: dict[str, tuple[float, float]],
    days: list[str],
    sessions: list[str],
) -> None:
    """Fragment simulasi Auto-Play mode Cepat (0,8 detik per langkah)."""
    _render_simulation_body(graph, steps, algo_name, pos, days, sessions, advance_tick=True)


@st.fragment(run_every=1.8)
def simulation_fragment_autoplay_present(
    graph: Any,
    steps: list[dict[str, Any]],
    algo_name: str,
    pos: dict[str, tuple[float, float]],
    days: list[str],
    sessions: list[str],
) -> None:
    """Fragment simulasi Auto-Play mode Presentasi (1,8 detik per langkah)."""
    _render_simulation_body(graph, steps, algo_name, pos, days, sessions, advance_tick=True)


def render_calendar_grid_html(
    filtered_df: pd.DataFrame,
    days: list[str],
    sessions: list[str],
    max_slot_idx: int,
) -> None:
    """Render tampilan Grid Kalender (Hari × Sesi) dengan kartu berwarna konsisten."""
    if filtered_df.empty:
        st.info("Tidak ada kegiatan yang cocok dengan filter pencarian atau filter hari.")
        return

    all_slot_infos = [get_slot_info(i, days=days, sessions=sessions) for i in range(max_slot_idx + 1)]
    visible_days = list(dict.fromkeys(filtered_df["Hari"].tolist()))
    day_order = [d for d in dict.fromkeys(info["day"] for info in all_slot_infos) if d in visible_days]
    session_order = list(dict.fromkeys(info["session"] for info in all_slot_infos))

    grid_data: dict[tuple[str, str], tuple[int, list[dict[str, Any]]]] = {}
    for _, row in filtered_df.iterrows():
        key = (str(row["Hari"]), str(row["Sesi / Waktu"]))
        s_idx = int(row["_slot_idx"])
        entry = {
            "name": str(row["Nama Kegiatan"]),
            "category": str(row["Kategori"]),
            "degree": int(row["Konflik (Degree)"]),
        }
        if key not in grid_data:
            grid_data[key] = (s_idx, [entry])
        else:
            grid_data[key][1].append(entry)

    headers_html = "<th>Sesi / Waktu</th>" + "".join(f"<th>{html.escape(d)}</th>" for d in day_order)
    body_rows = []
    for sess in session_order:
        cells = [f'<td class="cal-session-cell">{html.escape(sess)}</td>']
        for d in day_order:
            if (d, sess) in grid_data:
                s_idx, items_in_slot = grid_data[(d, sess)]
                c_style = get_color_style(s_idx)
                border_soft = hex_to_rgba(c_style["border"], 0.28)
                cards_html = [
                    f'<div class="cal-item-card" style="border-left-color: {c_style["fill"]};">'
                    f'<div class="cal-item-name">{html.escape(it["name"])}</div>'
                    f'<div class="cal-item-meta">{html.escape(it["category"])} · {it["degree"]} konflik</div>'
                    f"</div>"
                    for it in items_in_slot
                ]
                cell_content = (
                    f'<div class="cal-slot-box" style="background:{c_style["bg"]}; border-color:{border_soft};">'
                    f'<span class="cal-slot-tag" style="background:{c_style["fill"]};">'
                    f"Slot {s_idx + 1} · {len(items_in_slot)} kegiatan</span>"
                    f"{''.join(cards_html)}"
                    f"</div>"
                )
                cells.append(f"<td>{cell_content}</td>")
            else:
                cells.append('<td><div class="cal-empty">—</div></td>')
        body_rows.append("<tr>" + "".join(cells) + "</tr>")

    table_html = (
        '<div class="cal-table-wrap">'
        '<table class="cal-table">'
        f"<thead><tr>{headers_html}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody>"
        "</table>"
        "</div>"
    )
    render_clean_html(table_html)


def style_schedule_dataframe(filtered_df: pd.DataFrame) -> Any:
    """Beri warna baris & badge Slot pada Tabel Terstruktur menggunakan warna CSS standar yang aman."""
    display_cols = [
        "No",
        "Slot Ke-",
        "Hari",
        "Sesi / Waktu",
        "Nama Kegiatan",
        "Kategori",
        "Konflik (Degree)",
        "Konflik Dengan",
    ]
    slot_indices = filtered_df["_slot_idx"].tolist()
    view_df = filtered_df[display_cols].reset_index(drop=True)

    def _row_styler(row: pd.Series) -> list[str]:
        s_idx = slot_indices[row.name]
        c_style = get_color_style(s_idx)
        row_tint = hex_to_rgba(c_style["bg"], 0.55)
        styles = []
        for col in view_df.columns:
            if col == "Slot Ke-":
                styles.append(f"background-color: {c_style['fill']}; color: #FFFFFF; font-weight: 700;")
            elif col in ("Hari", "Sesi / Waktu"):
                styles.append(f"background-color: {c_style['bg']}; color: {c_style['text']}; font-weight: 600;")
            else:
                styles.append(f"background-color: {row_tint}; color: #0F172A;")
        return styles

    return view_df.style.apply(_row_styler, axis=1)


# =============================================================================
# ALUR UTAMA APLIKASI
# =============================================================================
def main() -> None:
    init_session_state()

    items, dataset_label, selected_algo, max_per_slot, days, sessions = render_sidebar()
    items_json = json.dumps(items, sort_keys=True, ensure_ascii=False)
    days_tuple = tuple(days)
    sessions_tuple = tuple(sessions)

    # Bangun graf dan jalankan algoritma terpilih
    graph = build_conflict_graph(items)
    slot_label_fn = lambda c: get_slot_label(c, days=days, sessions=sessions)
    result = run_algorithm(
        graph=graph,
        algorithm_key=selected_algo,
        max_per_slot=max_per_slot,
        slot_label_fn=slot_label_fn,
    )
    metrics = result["metrics"]
    steps = result["steps"]
    total_steps = len(steps)

    # Sinkronkan sim_step & slider saat dataset/algoritma/kapasitas berubah
    sig = make_run_signature(items_json, selected_algo, max_per_slot)
    if st.session_state["sim_signature"] != sig or st.session_state["sim_step"] is None:
        st.session_state["sim_signature"] = sig
        st.session_state["sim_step"] = total_steps
        st.session_state["sim_step_slider"] = total_steps
        st.session_state["auto_play"] = False

    st.session_state["sim_step"] = max(0, min(int(st.session_state["sim_step"]), total_steps))

    # Layout deterministik di-cache agar instan
    pos = cached_layout(items_json)

    # -------------------------------------------------------------------------
    # HEADER & 4 KARTU KPI
    # -------------------------------------------------------------------------
    pills_html = [f'<span class="info-pill primary">📂 {html.escape(dataset_label)}</span>']
    if max_per_slot:
        pills_html.append(f'<span class="info-pill">🏫 Maks {max_per_slot}/slot</span>')

    render_clean_html(
        f"""
        <div class="hero-banner">
            <div class="hero-head">
                <div class="hero-title">Sistem Penjadwalan Cerdas — Algoritma Graph Greedy</div>
                <div class="pill-row">{''.join(pills_html)}</div>
            </div>
            <p class="hero-subtitle">
                Simulasi penjadwalan bebas bentrok (<em>Graph Coloring</em>) · Kurikulum 2023–2028 S1 Sains Data ITS.
            </p>
        </div>
        """
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Total Kegiatan (Vertices)", f"{metrics['num_vertices']}")
    with k2:
        st.metric("Total Konflik (Edges)", f"{metrics['num_edges']}")
    with k3:
        st.metric(
            "Slot Waktu Dibutuhkan (Colors)",
            f"{metrics['num_colors']} Slot",
            help=f"Utilisasi slot: {metrics['slot_utilization_pct']}% · Rata-rata {metrics['avg_per_slot']} kegiatan/slot",
        )
    with k4:
        if metrics["is_valid"]:
            st.metric("Status Validasi", "0 Bentrok", delta="Valid", delta_color="normal")
        else:
            st.metric(
                "Status Validasi",
                f"{metrics['conflict_count']} Bentrok",
                delta="Perlu Cek",
                delta_color="inverse",
            )

    st.write("")

    # -------------------------------------------------------------------------
    # 4 TAB UTAMA
    # -------------------------------------------------------------------------
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "🔍 Simulasi Graph Greedy",
            "📅 Hasil Jadwal & Export",
            "📊 Perbandingan Algoritma",
            "📖 Cara Kerja & Panduan",
        ]
    )

    # =========================================================================
    # TAB 1: SIMULASI GRAPH GREEDY (DIBUNGKUS @st.fragment)
    # =========================================================================
    with tab1:
        if st.session_state.get("auto_play", False):
            if st.session_state.get("autoplay_speed") == "Presentasi (1,8 dtk)":
                simulation_fragment_autoplay_present(
                    graph=graph,
                    steps=steps,
                    algo_name=result["algorithm"],
                    pos=pos,
                    days=days,
                    sessions=sessions,
                )
            else:
                simulation_fragment_autoplay_fast(
                    graph=graph,
                    steps=steps,
                    algo_name=result["algorithm"],
                    pos=pos,
                    days=days,
                    sessions=sessions,
                )
        else:
            simulation_fragment_idle(
                graph=graph,
                steps=steps,
                algo_name=result["algorithm"],
                pos=pos,
                days=days,
                sessions=sessions,
            )

    # =========================================================================
    # TAB 2: HASIL JADWAL & EXPORT
    # =========================================================================
    with tab2:
        calendar_capacity = len(days) * len(sessions)
        if metrics["num_colors"] > calendar_capacity:
            st.warning(
                f"Kebutuhan slot (**{metrics['num_colors']} slot**) melebihi kapasitas kalender saat ini "
                f"(**{calendar_capacity} slot** = {len(days)} hari × {len(sessions)} sesi), sehingga sistem otomatis "
                "menambahkan label `Hari ke-N`. Anda dapat menambah daftar hari atau sesi melalui expander "
                "**Pengaturan Hari & Sesi Waktu** di sidebar."
            )

        schedule_df = build_schedule_dataframe(
            graph=graph,
            coloring=result["coloring"],
            days=days,
            sessions=sessions,
        )

        available_days = list(dict.fromkeys(schedule_df["Hari"].tolist())) if not schedule_df.empty else []
        days_sig = tuple(available_days)

        # PERBAIKAN BUG FILTER HARI: sinkronkan otomatis saat daftar hari berubah
        if st.session_state["schedule_days_sig"] != days_sig:
            st.session_state["schedule_days_sig"] = days_sig
            st.session_state["schedule_day_filter"] = list(available_days)
        elif "schedule_day_filter" in st.session_state:
            st.session_state["schedule_day_filter"] = [
                d for d in st.session_state["schedule_day_filter"] if d in available_days
            ]

        ctrl_c1, ctrl_c2, ctrl_c3 = st.columns([1.4, 1.4, 1.2])
        with ctrl_c1:
            view_type = st.radio(
                "Tampilan Jadwal",
                options=["Grid Kalender (Hari × Sesi)", "Tabel Terstruktur"],
                horizontal=True,
                key="schedule_view_type",
            )
        with ctrl_c2:
            search_query = st.text_input(
                "Cari Kegiatan / Kategori",
                placeholder="Ketik nama mata kuliah, kode MK, atau hari...",
                key="schedule_search",
            )
        with ctrl_c3:
            selected_days = st.multiselect(
                "Filter Hari",
                options=available_days,
                key="schedule_day_filter",
                placeholder="Pilih hari...",
            )

        filtered_df = schedule_df.copy()
        if available_days:
            filtered_df = filtered_df[filtered_df["Hari"].isin(selected_days)]
        if search_query.strip():
            q = search_query.strip().lower()
            filtered_df = filtered_df[
                filtered_df["Nama Kegiatan"].str.lower().str.contains(q, na=False, regex=False)
                | filtered_df["Kategori"].str.lower().str.contains(q, na=False, regex=False)
                | filtered_df["Hari"].str.lower().str.contains(q, na=False, regex=False)
            ]

        # Tombol Export CSV & Excel berwarna (di-cache agar ringan)
        exp_c1, exp_c2, exp_c3 = st.columns([1, 1, 2])
        csv_bytes, excel_bytes = cached_export_bytes(
            items_json=items_json,
            algo_key=selected_algo,
            max_per_slot=max_per_slot,
            days_tuple=days_tuple,
            sessions_tuple=sessions_tuple,
            dataset_label=dataset_label,
        )

        with exp_c1:
            st.download_button(
                label="⬇️ Download CSV",
                data=csv_bytes,
                file_name=f"jadwal_{selected_algo}.csv",
                mime="text/csv",
                width="stretch",
                disabled=schedule_df.empty,
            )
        with exp_c2:
            st.download_button(
                label="📊 Download Excel (.xlsx)",
                data=excel_bytes,
                file_name=f"jadwal_{selected_algo}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
                type="primary",
                disabled=schedule_df.empty,
            )
        with exp_c3:
            st.caption(
                f"Menampilkan **{len(filtered_df)}** dari **{len(schedule_df)}** kegiatan · "
                "Tombol **Download CSV** & **Excel (.xlsx)** mengekspor **seluruh jadwal aktif** "
                "(tidak terpotong oleh filter tampilan), dengan warna slot sinkron terhadap warna node Graph."
            )

        # Ringkasan distribusi beban per slot (terutama membantu verifikasi batas kapasitas ruangan)
        if metrics["slot_counts"]:
            load_chips = []
            for s_idx, cnt in metrics["slot_counts"].items():
                s_info = get_slot_info(s_idx, days=days, sessions=sessions)
                c_style = s_info["color"]
                if max_per_slot:
                    status_tag = f"{cnt}/{max_per_slot} (Penuh)" if cnt >= max_per_slot else f"{cnt}/{max_per_slot}"
                else:
                    status_tag = f"{cnt} kegiatan"
                load_chips.append(
                    f'<span class="load-chip" style="background:{c_style["bg"]}; color:{c_style["text"]}; '
                    f'border-color:{hex_to_rgba(c_style["border"], 0.35)};">'
                    f'<span class="load-dot" style="background:{c_style["fill"]};"></span>'
                    f'Slot {s_idx + 1} ({html.escape(s_info["short_label"])}): {status_tag}'
                    f"</span>"
                )
            render_clean_html(f'<div class="load-strip">{"".join(load_chips)}</div>')

        if available_days and not selected_days:
            st.info("Pilih minimal satu hari pada **Filter Hari** di atas untuk menampilkan jadwal.")
        elif view_type == "Grid Kalender (Hari × Sesi)":
            max_slot_idx = int(schedule_df["_slot_idx"].max()) if not schedule_df.empty else 0
            render_calendar_grid_html(
                filtered_df=filtered_df,
                days=days,
                sessions=sessions,
                max_slot_idx=max_slot_idx,
            )
        else:
            if filtered_df.empty:
                st.info("Tidak ada data yang sesuai filter.")
            else:
                st.dataframe(
                    style_schedule_dataframe(filtered_df),
                    hide_index=True,
                    width="stretch",
                )

    # =========================================================================
    # TAB 3: PERBANDINGAN ALGORITMA
    # =========================================================================
    with tab3:
        if graph.number_of_nodes() == 0:
            st.info("Tambahkan minimal 1 kegiatan untuk menjalankan perbandingan algoritma.")
        else:
            comparison = cached_comparison(
                items_json=items_json,
                max_per_slot=max_per_slot,
                days_tuple=days_tuple,
                sessions_tuple=sessions_tuple,
            )

            greedy_slots = comparison[0]["metrics"]["num_colors"]
            all_slot_counts = [r["metrics"]["num_colors"] for r in comparison]
            min_slots = min(all_slot_counts)
            max_slots = max(all_slot_counts)
            best_algos = [r["algorithm"] for r in comparison if r["metrics"]["num_colors"] == min_slots]
            higher_algos = [
                f"{r['algorithm']} ({r['metrics']['num_colors']} slot)"
                for r in comparison
                if r["metrics"]["num_colors"] > min_slots
            ]

            clique_num = cached_clique_number(items_json)

            # PERBAIKAN KESIMPULAN BENCHMARK: akurat di semua skenario + bukti optimalitas ω(G)
            opt_suffix = ""
            if clique_num is not None and max_per_slot is None and min_slots == clique_num:
                opt_suffix = f" Hasil ini terbukti **100% optimal secara teoritis** ($\\chi(G) = \\omega(G) = {clique_num}$)."

            if greedy_slots > min_slots:
                saved = greedy_slots - min_slots
                pct = (saved / greedy_slots) * 100.0
                st.success(
                    f"**Hasil Benchmark:** {', '.join(best_algos)} menghasilkan jadwal paling ringkas "
                    f"(**{min_slots} slot**), menghemat **{saved} slot ({pct:.1f}%)** dibanding Basic Greedy "
                    f"(**{greedy_slots} slot**) dengan **0 bentrok**!{opt_suffix}"
                )
            elif max_slots > min_slots:
                st.info(
                    f"**Hasil Benchmark:** {', '.join(best_algos)} mencapai hasil paling efisien "
                    f"(**{min_slots} slot**, 0 bentrok), sedangkan {', '.join(higher_algos)} membutuhkan "
                    f"lebih banyak slot karena sifat heuristik pengurutan statis.{opt_suffix} "
                    "Coba preset **Ujian EAS Gasal Sains Data ITS — Padat (16 MK)** untuk melihat "
                    "perbedaan jumlah slot yang lebih kontras."
                )
                if st.session_state.get("active_preset_id") != "eas_padat" or st.session_state.get("data_source_mode") != "Dataset Preset":
                    st.button(
                        "🚀 Muat Preset Padat (16 MK) untuk Lihat Kontras",
                        on_click=_handle_load_padat_preset,
                        key="btn_jump_padat_alt",
                    )
            else:
                st.info(
                    f"Pada dataset saat ini, ketiga algoritma mencapai hasil sama efisien (**{min_slots} slot**, 0 bentrok).{opt_suffix} "
                    "Coba preset **Ujian EAS Gasal Sains Data ITS — Padat (16 MK)** untuk melihat "
                    "perbedaan jumlah slot yang paling kontras antara Basic Greedy vs Welsh-Powell & DSatur."
                )
                if st.session_state.get("active_preset_id") != "eas_padat" or st.session_state.get("data_source_mode") != "Dataset Preset":
                    st.button(
                        "🚀 Muat Preset Padat (16 MK) untuk Lihat Kontras",
                        on_click=_handle_load_padat_preset,
                        key="btn_jump_padat",
                    )

            if clique_num is not None:
                cap_lb = (
                    (graph.number_of_nodes() + max_per_slot - 1) // max_per_slot
                    if max_per_slot
                    else 0
                )
                effective_lb = max(clique_num, cap_lb)
                lb_note = (
                    f"Batas bawah teoritis: **Clique Number $\\omega(G) = {clique_num}$ slot**"
                    + (
                        f" · Batas kapasitas ruangan: **$\\lceil {graph.number_of_nodes()}/{max_per_slot} \\rceil = {cap_lb}$ slot** "
                        f"→ Minimum mutlak: **{effective_lb} slot**."
                        if max_per_slot
                        else f" (teorema $\\chi(G) \\ge \\omega(G)$ — mustahil kurang dari {clique_num} slot tanpa bentrok)."
                    )
                )
                st.caption(f"📐 {lb_note}")

            bench_rows = []
            for r in comparison:
                m = r["metrics"]
                eff_str = (
                    "Baseline"
                    if r["algorithm_key"] == "basic_greedy"
                    else (
                        f"+{m['efficiency_vs_greedy_pct']:.1f}% ({m['slots_saved_vs_greedy']} slot lebih sedikit)"
                        if m["slots_saved_vs_greedy"] > 0
                        else (
                            "Sama (0%)"
                            if m["slots_saved_vs_greedy"] == 0
                            else f"{m['efficiency_vs_greedy_pct']:.1f}% ({abs(m['slots_saved_vs_greedy'])} slot lebih banyak)"
                        )
                    )
                )
                bench_rows.append(
                    {
                        "Algoritma": r["algorithm"],
                        "Jumlah Slot Waktu": m["num_colors"],
                        "Jumlah Konflik": m["conflict_count"],
                        "Status": "Valid ✓" if m["is_valid"] else "Tidak Valid",
                        "Waktu Eksekusi (ms)": f"{m['execution_time_ms']:.3f}",
                        "Utilisasi Slot (%)": f"{m['slot_utilization_pct']:.1f}%",
                        "Efisiensi vs Basic Greedy": eff_str,
                    }
                )

            st.markdown("#### 📋 Tabel Ringkasan Benchmark")
            st.dataframe(pd.DataFrame(bench_rows), hide_index=True, width="stretch")

            comp_fig = create_comparison_chart(comparison, height=380)
            st.plotly_chart(comp_fig, width="stretch", config={"displaylogo": False})

            with st.expander("🔎 Lihat Perbedaan Urutan Pemrosesan Vertex Antar Algoritma", expanded=False):
                st.caption(
                    "Urutan pemilihan vertex sangat memengaruhi jumlah warna (slot waktu) yang dibutuhkan algoritma Greedy."
                )
                c_bg, c_wp, c_ds = st.columns(3)
                for col, r in zip([c_bg, c_wp, c_ds], comparison):
                    with col:
                        st.markdown(f"**{r['algorithm']}** ({r['metrics']['num_colors']} slot)")
                        order_rows = [
                            {
                                "Urutan": s["step"],
                                "Vertex": s["current_node"],
                                "Degree": s["degree"],
                                "Slot": f"Slot {s['assigned_color'] + 1}",
                            }
                            for s in r["steps"]
                        ]
                        st.dataframe(pd.DataFrame(order_rows), hide_index=True, width="stretch")

    # =========================================================================
    # TAB 4: CARA KERJA & PANDUAN
    # =========================================================================
    with tab4:
        st.markdown("### 🧠 Pemodelan Masalah Penjadwalan ke dalam Graf")
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.info("**Vertex ($V$)**\n\nSetiap mata kuliah ujian atau sesi kegiatan dimodelkan sebagai satu simpul.")
        with m2:
            st.warning("**Edge ($E$)**\n\nGaris penghubung antar dua vertex menandakan konflik (tidak boleh berjalan di waktu sama).")
        with m3:
            st.success("**Color ($C$)**\n\nSetiap warna merepresentasikan satu slot waktu (Hari & Sesi). Tetangga tidak boleh sewarna.")
        with m4:
            st.info("**Chromatic Number ($\\chi$)**\n\nJumlah warna minimum yang dipakai merepresentasikan total slot waktu paling hemat.")

        st.caption(
            f"Referensi dataset mata kuliah: [Kurikulum 2023–2028 Program Studi S1 Sains Data — Departemen Statistika ITS]({CURRICULUM_URL})."
        )

        with st.expander("🧮 Representasi Matematis Graf Aktif (Adjacency Matrix & Degree Sequence)", expanded=False):
            nodes = list(graph.nodes())
            if nodes:
                deg_seq = sorted((graph.degree(n) for n in nodes), reverse=True)
                st.caption(
                    f"**Degree Sequence (menurun):** `{deg_seq}` · "
                    f"**Derajat Maksimum (Δ):** `{max(deg_seq)}` · "
                    f"**Rata-rata Derajat:** `{(sum(deg_seq) / len(deg_seq)):.2f}`"
                )
                adj_df = pd.DataFrame(
                    [[1 if graph.has_edge(u, v) else 0 for v in nodes] for u in nodes],
                    index=nodes,
                    columns=nodes,
                )
                st.dataframe(adj_df, width="stretch")
            else:
                st.info("Belum ada vertex pada graf.")

        st.divider()
        st.markdown("### ⚡ Ringkasan 3 Algoritma Graph Coloring")
        algo_summary_df = pd.DataFrame(
            [
                {
                    "Algoritma": "Basic Greedy (Wajib)",
                    "Prinsip Kerja": "Mewarnai vertex sesuai urutan input memakai slot terkecil yang tidak bentrok.",
                    "Kompleksitas": "O(V + E)",
                    "Catatan Utama": "Paling cepat & sederhana, namun sensitif terhadap urutan input data.",
                },
                {
                    "Algoritma": "Welsh-Powell",
                    "Prinsip Kerja": "Mengurutkan vertex dari konflik (degree) tertinggi ke terendah sebelum greedy.",
                    "Kompleksitas": "O(V log V + E)",
                    "Catatan Utama": "Memprioritaskan mata kuliah berkonflik tinggi agar tidak terdesak di akhir.",
                },
                {
                    "Algoritma": "DSatur",
                    "Prinsip Kerja": "Memilih vertex dengan jumlah warna tetangga berbeda (saturasi) tertinggi secara dinamis.",
                    "Kompleksitas": "O(V² + E)",
                    "Catatan Utama": "Paling adaptif dan konsisten menghasilkan jumlah slot waktu minimal.",
                },
            ]
        )
        st.dataframe(algo_summary_df, hide_index=True, width="stretch")

        st.divider()
        st.markdown("### 📘 Panduan Singkat Penggunaan Dashboard")
        st.markdown(
            """
            1. **Pilih Data (Sidebar):** Gunakan 4 dataset preset Kurikulum S1 Sains Data ITS, ubah kegiatan di **Edit Manual**, atau unggah data lewat **Upload CSV**.
            2. **Atur Algoritma & Kapasitas:** Pilih *Basic Greedy*, *Welsh-Powell*, atau *DSatur*, lalu aktifkan **Batas Kapasitas Ruangan** bila diperlukan.
            3. **Simulasikan Graf (Tab 1):** Telusuri langkah pewarnaan via **Slider**, **Prev/Next**, atau **Auto-Play** pada mode Plotly maupun PyVis.
            4. **Tinjau & Unduh Jadwal (Tab 2):** Saring tampilan **Grid Kalender** atau **Tabel Terstruktur**, lalu ekspor seluruh jadwal ke **CSV** atau **Excel (`.xlsx`)** berwarna.
            5. **Bandingkan Algoritma (Tab 3):** Evaluasi efisiensi slot ketiga algoritma, terutama pada preset **Padat (16 MK)** untuk melihat kontras terbesar.
            """
        )


if __name__ == "__main__":
    main()
