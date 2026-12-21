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
from urllib.parse import quote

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
# KONFIGURASI IDENTITAS TIM / PROYEK (Ubah di sini)
# =============================================================================
PROJECT_IDENTITY: dict[str, str] = {
    "mata_kuliah": "Matematika Diskrit (Mini Project EAS)",
    "prodi": "S1 Sains Data — ITS",
}

TEAM_MEMBERS: list[dict[str, str]] = [
    {"nama": "Bahrur Rizqi", "nrp": "5052251029"},
    {"nama": "Ihsan Dhafinsyah", "nrp": "5052251024"},
    {"nama": "Evan Rakadani", "nrp": "5052251016"},
]

CURRICULUM_URL = (
    "https://www.its.ac.id/statistika/akademik/program-studi/s1-sains-data/kurikulum-2023-2028/"
)


def _svg_bg(svg_markup: str) -> str:
    """Bangun CSS background-image data URI dari markup SVG (aman dari sanitasi DOMPurify)."""
    encoded = quote(svg_markup.strip(), safe="")
    return f"url(\"data:image/svg+xml;charset=utf-8,{encoded}\")"


SVG_ICONS: dict[str, str] = {
    "logo": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" fill="none">'
        '<path d="M20 2.5L35 11.2V28.8L20 37.5L5 28.8V11.2L20 2.5Z" fill="#F4B400"/>'
        '<path d="M13.5 14.5h13m-13 0L20 26.5l6.5-12" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="13.5" cy="14.5" r="2.7" fill="#FFFFFF"/>'
        '<circle cx="26.5" cy="14.5" r="2.7" fill="#FFFFFF"/>'
        '<circle cx="20" cy="26.5" r="2.7" fill="#FFFFFF"/></svg>'
    ),
    "page_dashboard": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 10v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V10"/><path d="M9 21v-6h6v6"/></svg>'
    ),
    "page_schedule": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="4" width="18" height="18" rx="3"/><line x1="16" y1="2" x2="16" y2="6"/>'
        '<line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>'
    ),
    "page_compare": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>'
    ),
    "page_guide": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7z"/></svg>'
    ),
    "bell": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#4B5563" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>'
    ),
    "cal_muted": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8B92A5" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="4" width="18" height="18" rx="3"/><line x1="16" y1="2" x2="16" y2="6"/>'
        '<line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>'
    ),
    "kpi_nodes": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.1" stroke-linecap="round">'
        '<circle cx="6" cy="6" r="2.7"/><circle cx="18" cy="6" r="2.7"/><circle cx="12" cy="18" r="2.7"/>'
        '<line x1="8.7" y1="6.7" x2="15.3" y2="6.7"/><line x1="7.4" y1="8.4" x2="10.6" y2="15.5"/><line x1="16.6" y1="8.4" x2="13.4" y2="15.5"/></svg>'
    ),
    "kpi_edges": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 3v18M3 12h18"/><circle cx="12" cy="12" r="8"/></svg>'
    ),
    "kpi_slots": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="4" width="18" height="18" rx="3"/><line x1="16" y1="2" x2="16" y2="6"/>'
        '<line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/><circle cx="12" cy="16" r="1.4" fill="#5243F0"/></svg>'
    ),
    "kpi_days": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>'
    ),
    "kpi_valid": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#22A85A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg>'
    ),
    "kpi_invalid": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#EF4444" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
    ),
    "kpi_line": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="4 17 10 11 14 15 20 7"/></svg>'
    ),
    "kpi_bars_green": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#22A85A" stroke-width="2.2" stroke-linecap="round">'
        '<line x1="6" y1="20" x2="6" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="18" y1="20" x2="18" y2="14"/></svg>'
    ),
    "kpi_bars_indigo": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.2" stroke-linecap="round">'
        '<line x1="6" y1="20" x2="6" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="18" y1="20" x2="18" y2="14"/></svg>'
    ),
    "kpi_star_green": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#22A85A" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 15 9 22 9.5 16.5 14 18.2 21 12 17.3 5.8 21 7.5 14 2 9.5 9 9"/></svg>'
    ),
    "kpi_star_indigo": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 15 9 22 9.5 16.5 14 18.2 21 12 17.3 5.8 21 7.5 14 2 9.5 9 9"/></svg>'
    ),
    "concept_vertex": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.3">'
        '<circle cx="12" cy="12" r="7"/></svg>'
    ),
    "concept_edge": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#D97706" stroke-width="2.2" stroke-linecap="round">'
        '<circle cx="6" cy="18" r="2.6"/><circle cx="18" cy="6" r="2.6"/><line x1="8" y1="16" x2="16" y2="8"/></svg>'
    ),
    "concept_color": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#22A85A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5 5.5-5.5"/></svg>'
    ),
    "concept_chi": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#5243F0" stroke-width="2.2" stroke-linecap="round">'
        '<line x1="5" y1="20" x2="19" y2="4"/><line x1="5" y1="4" x2="19" y2="20"/></svg>'
    ),
    "promo_art": _svg_bg(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 68 62" fill="none">'
        '<circle cx="50" cy="15" r="12" fill="rgba(255,255,255,0.16)"/>'
        '<path d="M14 58C14 42 29 41 29 25" stroke="rgba(255,255,255,0.34)" stroke-width="4" stroke-linecap="round"/>'
        '<path d="M36 60C36 44 48 41 48 21" stroke="#FFFFFF" stroke-width="4.6" stroke-linecap="round"/>'
        '<path d="M40 25L48 13L56 25" stroke="#FFFFFF" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M22 27L29 17L36 27" stroke="rgba(255,255,255,0.75)" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="12" cy="20" r="3.4" fill="#4ADE80"/></svg>'
    ),
}

PAGE_META: dict[str, dict[str, str]] = {
    "dashboard": {"title": "Dashboard", "icon_cls": "ico-page-dashboard"},
    "schedule": {"title": "Jadwal & Export", "icon_cls": "ico-page-schedule"},
    "compare": {"title": "Perbandingan", "icon_cls": "ico-page-compare"},
    "guide": {"title": "Panduan & Teori", "icon_cls": "ico-page-guide"},
}

# =============================================================================
# KONFIGURASI HALAMAN & DESIGN SYSTEM (FLEX SAAS LIGHT)
# =============================================================================
st.set_page_config(
    page_title="graphflex — Penjadwalan Cerdas Graph Greedy",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {{
        --fx-indigo: #5243F0;
        --fx-indigo-dark: #4338CA;
        --fx-indigo-soft: #EEECFE;
        --fx-emerald: #28B463;
        --fx-emerald-soft: #DCFCE7;
        --fx-coral: #EF4444;
        --fx-coral-soft: #FEE2E2;
        --fx-amber: #F4B400;
        --fx-canvas: #F3F4F8;
        --fx-surface: #FFFFFF;
        --fx-border: #ECEEF5;
        --fx-ink: #141726;
        --fx-ink-sec: #4B5563;
        --fx-ink-muted: #8B92A5;
    }}

    html, body, .stApp, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', 'Inter', 'Segoe UI', system-ui, sans-serif;
        color: var(--fx-ink);
    }}

    header[data-testid="stHeader"] {{
        background: transparent !important;
        box-shadow: none !important;
        height: 1.5rem !important;
        min-height: 1.5rem !important;
    }}
    #MainMenu, footer, [data-testid="stAppDeployButton"], [data-testid="stToolbarActions"],
    [data-testid="stSidebarCollapseButton"], [data-testid="stExpandSidebarButton"] {{
        visibility: hidden !important;
        display: none !important;
    }}

    .stApp {{
        background: #FFFFFF;
    }}

    .block-container {{
        padding-top: 1.05rem !important;
        padding-bottom: 1.8rem !important;
        padding-left: 1.8rem !important;
        padding-right: 1.8rem !important;
        max-width: 1520px;
    }}

    /* ==================== IKON SVG VIA CSS DATA URI ==================== */
    .fx-ico {{
        display: inline-block;
        background-repeat: no-repeat;
        background-position: center;
        background-size: contain;
        flex-shrink: 0;
    }}
    .ico-logo {{ width: 36px; height: 36px; background-image: {SVG_ICONS['logo']}; }}
    .ico-page-dashboard {{ width: 19px; height: 19px; background-image: {SVG_ICONS['page_dashboard']}; }}
    .ico-page-schedule {{ width: 19px; height: 19px; background-image: {SVG_ICONS['page_schedule']}; }}
    .ico-page-compare {{ width: 19px; height: 19px; background-image: {SVG_ICONS['page_compare']}; }}
    .ico-page-guide {{ width: 19px; height: 19px; background-image: {SVG_ICONS['page_guide']}; }}
    .ico-bell {{ width: 17px; height: 17px; background-image: {SVG_ICONS['bell']}; }}
    .ico-cal-muted {{ width: 15px; height: 15px; background-image: {SVG_ICONS['cal_muted']}; }}
    .ico-kpi-nodes {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_nodes']}; }}
    .ico-kpi-edges {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_edges']}; }}
    .ico-kpi-slots {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_slots']}; }}
    .ico-kpi-days {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_days']}; }}
    .ico-kpi-valid {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_valid']}; }}
    .ico-kpi-invalid {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_invalid']}; }}
    .ico-kpi-line {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_line']}; }}
    .ico-kpi-bars-green {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_bars_green']}; }}
    .ico-kpi-bars-indigo {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_bars_indigo']}; }}
    .ico-kpi-star-green {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_star_green']}; }}
    .ico-kpi-star-indigo {{ width: 21px; height: 21px; background-image: {SVG_ICONS['kpi_star_indigo']}; }}
    .ico-concept-vertex {{ width: 21px; height: 21px; background-image: {SVG_ICONS['concept_vertex']}; }}
    .ico-concept-edge {{ width: 21px; height: 21px; background-image: {SVG_ICONS['concept_edge']}; }}
    .ico-concept-color {{ width: 21px; height: 21px; background-image: {SVG_ICONS['concept_color']}; }}
    .ico-concept-chi {{ width: 21px; height: 21px; background-image: {SVG_ICONS['concept_chi']}; }}
    .ico-promo-art {{ width: 64px; height: 58px; background-image: {SVG_ICONS['promo_art']}; }}

    /* ==================== SIDEBAR (PURE WHITE + MINI-RAIL FALLBACK) ==================== */
    section[data-testid="stSidebar"] {{
        background: #FFFFFF !important;
        border-right: 1px solid #EEF0F6 !important;
        transition: width 0.2s ease, min-width 0.2s ease, max-width 0.2s ease !important;
    }}
    section[data-testid="stSidebar"][data-collapsed="true"] {{
        width: 78px !important;
        min-width: 78px !important;
        max-width: 78px !important;
        transform: none !important;
        margin-left: 0 !important;
        visibility: visible !important;
        overflow-x: hidden !important;
    }}
    [data-testid="stSidebarHeader"] {{
        display: none !important;
        height: 0 !important;
        min-height: 0 !important;
        padding: 0 !important;
    }}

    .fx-brand {{
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding: 0.1rem 0.15rem;
    }}
    .fx-brand.center {{
        justify-content: center;
        padding: 0.1rem 0 0.25rem 0;
    }}
    .fx-brand-name {{
        font-size: 1.28rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        color: #141726;
        line-height: 1;
    }}
    .fx-nav-heading {{
        font-size: 0.69rem;
        font-weight: 700;
        color: #9AA1B2;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        padding: 0.35rem 0.45rem 0.2rem 0.45rem;
        margin: 0;
    }}

    /* Toggle button bulat < / > bergaya Flex */
    .st-key-btn_sidebar_toggle button {{
        width: 34px !important;
        height: 34px !important;
        min-height: 34px !important;
        padding: 0 !important;
        border-radius: 999px !important;
        border: 1px solid #E6E8F0 !important;
        background: #FFFFFF !important;
        color: #4B5563 !important;
        box-shadow: 0 2px 6px rgba(17, 24, 39, 0.05) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        margin: 0 auto !important;
    }}
    .st-key-btn_sidebar_toggle button:hover {{
        border-color: #5243F0 !important;
        color: #5243F0 !important;
        background: #F7F6FF !important;
    }}

    /* Sidebar Navigation Pills */
    [class*="st-key-nav_"] button,
    .st-key-btn_sidebar_open_cfg button {{
        border-radius: 999px !important;
        padding: 0.54rem 1rem !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        justify-content: flex-start !important;
        text-align: left !important;
        transition: all 0.16s ease !important;
        min-height: 2.5rem !important;
    }}
    [class*="st-key-nav_"] button > div {{
        justify-content: flex-start !important;
        width: 100%;
    }}
    [class*="st-key-nav_"] button p {{
        font-size: 0.88rem !important;
        font-weight: 600 !important;
    }}
    [class*="st-key-nav_"] button[kind="primary"],
    [class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] {{
        background: linear-gradient(135deg, #5B4BFF 0%, #4C3EE8 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        box-shadow: 0 10px 22px rgba(82, 67, 240, 0.30) !important;
    }}
    [class*="st-key-nav_"] button[kind="primary"] *,
    [class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] * {{
        color: #FFFFFF !important;
    }}
    [class*="st-key-nav_"] button[kind="secondary"],
    [class*="st-key-nav_"] button[data-testid="stBaseButton-secondary"],
    .st-key-btn_sidebar_open_cfg button {{
        background: transparent !important;
        color: #1F2937 !important;
        border: 1px solid transparent !important;
        box-shadow: none !important;
    }}
    [class*="st-key-nav_"] button[kind="secondary"]:hover,
    [class*="st-key-nav_"] button[data-testid="stBaseButton-secondary"]:hover,
    .st-key-btn_sidebar_open_cfg button:hover {{
        background: #F4F5FA !important;
        color: #5243F0 !important;
    }}

    section[data-testid="stSidebar"] details {{
        border: 1px solid #EEF0F6 !important;
        border-radius: 14px !important;
        background: #FAFBFD !important;
        margin-bottom: 0.42rem;
    }}
    section[data-testid="stSidebar"] hr {{
        margin: 0.7rem 0 !important;
        border-color: #EEF0F6 !important;
    }}

    .fx-team-card {{
        background: #FAFBFD;
        border: 1px solid #EEF0F6;
        border-radius: 14px;
        padding: 0.58rem 0.68rem;
        display: flex;
        flex-direction: column;
        gap: 0.45rem;
    }}
    .fx-team-title {{
        font-size: 0.65rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #8B92A5;
        margin-bottom: 0.05rem;
    }}
    .fx-team-row {{
        display: flex;
        align-items: center;
        gap: 0.52rem;
    }}
    .fx-team-avatar {{
        width: 26px;
        height: 26px;
        border-radius: 999px;
        color: #FFFFFF;
        font-weight: 700;
        font-size: 0.66rem;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }}
    .fx-team-meta {{
        font-size: 0.7rem;
        color: #8B92A5;
        line-height: 1.22;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }}
    .fx-team-meta strong {{
        color: #141726;
        font-size: 0.77rem;
        display: block;
        overflow: hidden;
        text-overflow: ellipsis;
    }}
    .fx-team-mini-stack {{
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 0.28rem;
        padding: 0.25rem 0;
    }}

    /* ==================== TOP UTILITY BAR ==================== */
    .st-key-schedule_search input {{
        border-radius: 999px !important;
        background: #FFFFFF !important;
        border: 1px solid #E6E8F0 !important;
        padding: 0.54rem 1.05rem !important;
        font-size: 0.86rem !important;
        color: #141726 !important;
        box-shadow: 0 2px 8px rgba(17, 24, 39, 0.025) !important;
    }}
    .st-key-schedule_search input:focus {{
        border-color: #5243F0 !important;
        box-shadow: 0 0 0 3px rgba(82, 67, 240, 0.12) !important;
    }}
    .st-key-schedule_search div[data-baseweb="input"],
    .st-key-schedule_search div[data-baseweb="base-input"] {{
        border-radius: 999px !important;
        border: none !important;
        background: transparent !important;
    }}

    .fx-topbar-right {{
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 1rem;
        min-height: 42px;
    }}
    .fx-bell-wrap {{
        position: relative;
        width: 36px;
        height: 36px;
        border-radius: 999px;
        background: #F4F5FA;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }}
    .fx-bell-badge {{
        position: absolute;
        top: -2px;
        right: -3px;
        background: #5243F0;
        color: #FFFFFF;
        font-size: 0.62rem;
        font-weight: 700;
        min-width: 17px;
        height: 17px;
        padding: 0 4px;
        border-radius: 999px;
        display: flex;
        align-items: center;
        justify-content: center;
        border: 2px solid #FFFFFF;
    }}
    .fx-balance-block {{ text-align: right; line-height: 1.15; }}
    .fx-balance-label {{ font-size: 0.68rem; font-weight: 600; color: #8B92A5; }}
    .fx-balance-value {{ font-size: 0.89rem; font-weight: 800; color: #5243F0; font-variant-numeric: tabular-nums; }}
    .fx-balance-value.error {{ color: #EF4444; }}
    .fx-prodi-pill {{
        font-size: 0.78rem;
        font-weight: 700;
        color: #4B5563;
        background: #F4F5FA;
        border: 1px solid #E6E8F0;
        border-radius: 999px;
        padding: 0.34rem 0.78rem;
        white-space: nowrap;
    }}

    /* ==================== PAGE HEADER ROW ==================== */
    .fx-page-header {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
        min-height: 44px;
    }}
    .fx-page-icon {{
        width: 38px;
        height: 38px;
        border-radius: 12px;
        background: linear-gradient(135deg, #5B4BFF 0%, #4C3EE8 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 8px 18px rgba(82, 67, 240, 0.28);
        flex-shrink: 0;
    }}
    .fx-page-title {{
        font-size: 1.38rem;
        font-weight: 800;
        color: #141726;
        letter-spacing: -0.025em;
        line-height: 1.1;
    }}
    .fx-ctx-pill-wrap {{ display: flex; align-items: center; justify-content: flex-end; min-height: 42px; }}
    .fx-ctx-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.48rem;
        background: #FFFFFF;
        border: 1px solid #E6E8F0;
        border-radius: 999px;
        padding: 0.48rem 0.92rem;
        font-size: 0.8rem;
        font-weight: 600;
        color: #374151;
        box-shadow: 0 2px 8px rgba(17, 24, 39, 0.025);
        white-space: nowrap;
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
    }}
    .fx-ctx-pill .fx-ctx-algo {{ color: #5243F0; font-weight: 700; }}

    /* Emerald Pill CTA Buttons */
    .st-key-btn_top_download_excel button,
    .st-key-btn_promo_cta button,
    .st-key-btn_jump_padat button,
    .st-key-btn_compare_to_schedule button {{
        background: linear-gradient(135deg, #2CC16B 0%, #22A85A 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.84rem !important;
        padding: 0.56rem 1.1rem !important;
        box-shadow: 0 8px 20px rgba(34, 197, 94, 0.28) !important;
        min-height: 2.55rem !important;
        transition: transform 0.12s ease, box-shadow 0.12s ease !important;
    }}
    .st-key-btn_top_download_excel button:hover,
    .st-key-btn_promo_cta button:hover,
    .st-key-btn_jump_padat button:hover,
    .st-key-btn_compare_to_schedule button:hover {{
        background: linear-gradient(135deg, #24B361 0%, #1C944E 100%) !important;
        transform: translateY(-1px);
    }}
    .st-key-btn_top_download_excel button *,
    .st-key-btn_promo_cta button *,
    .st-key-btn_jump_padat button *,
    .st-key-btn_compare_to_schedule button * {{
        color: #FFFFFF !important;
    }}
    .st-key-btn_top_download_excel button:disabled {{
        background: #CBD5E1 !important;
        box-shadow: none !important;
    }}

    /* Pill buttons inside schedule toolbar */
    .st-key-btn_page_download_csv button {{
        border-radius: 999px !important;
        background: #FFFFFF !important;
        border: 1px solid #E2E5EF !important;
        color: #1F2937 !important;
        font-weight: 700 !important;
        min-height: 2.4rem !important;
    }}
    .st-key-btn_page_download_csv button:hover {{
        border-color: #5243F0 !important;
        color: #5243F0 !important;
    }}
    .st-key-btn_page_download_excel button {{
        border-radius: 999px !important;
        background: linear-gradient(135deg, #5B4BFF 0%, #4C3EE8 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        min-height: 2.4rem !important;
        box-shadow: 0 6px 16px rgba(82, 67, 240, 0.25) !important;
    }}
    .st-key-btn_page_download_excel button * {{ color: #FFFFFF !important; }}

    /* ==================== WORKSPACE TRAY (#F3F4F8) ==================== */
    .st-key-dashboard_canvas {{
        background: #F3F4F8 !important;
        border-radius: 24px !important;
        padding: 18px 20px 20px 20px !important;
        margin-top: 0.45rem !important;
        border: 1px solid #ECEEF5 !important;
    }}

    /* White Elevated Cards */
    [class*="st-key-card_"] {{
        background: #FFFFFF !important;
        border: 1px solid #ECEEF5 !important;
        border-radius: 18px !important;
        padding: 16px 18px !important;
        box-shadow: 0 4px 18px rgba(17, 24, 39, 0.032) !important;
    }}

    /* ==================== KPI CARDS ==================== */
    .fx-kpi-grid {{
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 2px;
    }}
    .fx-kpi-grid-3 {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 2px;
    }}
    @media (max-width: 1080px) {{
        .fx-kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
        .fx-kpi-grid-3 {{ grid-template-columns: repeat(1, minmax(0, 1fr)); }}
    }}
    .fx-kpi-card {{
        background: #FFFFFF;
        border: 1px solid #ECEEF5;
        border-radius: 18px;
        padding: 14px 16px;
        display: flex;
        align-items: center;
        gap: 12px;
        box-shadow: 0 4px 18px rgba(17, 24, 39, 0.03);
    }}
    .fx-kpi-icon {{
        width: 44px;
        height: 44px;
        border-radius: 999px;
        background: #EEECFE;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }}
    .fx-kpi-icon.green {{ background: #DCFCE7; }}
    .fx-kpi-icon.red {{ background: #FEE2E2; }}
    .fx-kpi-icon.amber {{ background: #FEF3C7; }}
    .fx-kpi-body {{ min-width: 0; flex: 1; }}
    .fx-kpi-label {{
        font-size: 0.75rem;
        font-weight: 600;
        color: #8B92A5;
        margin-bottom: 0.18rem;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }}
    .fx-kpi-value-row {{ display: flex; align-items: baseline; gap: 0.42rem; white-space: nowrap; }}
    .fx-kpi-value {{
        font-size: 1.42rem;
        font-weight: 800;
        color: #141726;
        letter-spacing: -0.03em;
        line-height: 1.1;
        font-variant-numeric: tabular-nums;
    }}
    .fx-delta {{ font-size: 0.72rem; font-weight: 700; white-space: nowrap; }}
    .fx-delta.up {{ color: #22A85A; }}
    .fx-delta.down {{ color: #EF4444; }}
    .fx-delta.indigo {{ color: #5243F0; }}
    .fx-delta.muted {{ color: #8B92A5; }}

    /* ==================== PROMO & VERDICT GRADIENT CARDS ==================== */
    [class*="st-key-card_promo"],
    [class*="st-key-card_compare_verdict"] {{
        background: linear-gradient(135deg, #4C3EE8 0%, #6758F9 60%, #7C6FFF 100%) !important;
        border: none !important;
        border-radius: 18px !important;
        padding: 18px 20px !important;
        box-shadow: 0 12px 26px rgba(76, 62, 232, 0.26) !important;
        overflow: hidden !important;
    }}
    .fx-promo-title {{ font-size: 1.04rem; font-weight: 800; color: #FFFFFF; margin: 0 0 0.2rem 0; letter-spacing: -0.015em; }}
    .fx-promo-desc {{ font-size: 0.78rem; color: rgba(255, 255, 255, 0.88); line-height: 1.4; margin: 0 0 0.45rem 0; }}
    .fx-promo-flex {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; }}

    /* ==================== PURE CSS SEMI-CIRCLE GAUGE & LB CARDS ==================== */
    .fx-gauge-card {{
        background: #FFFFFF;
        border: 1px solid #ECEEF5;
        border-radius: 18px;
        padding: 16px 18px 14px 18px;
        box-shadow: 0 4px 18px rgba(17, 24, 39, 0.032);
    }}
    .fx-card-title {{ font-size: 0.96rem; font-weight: 800; color: #141726; letter-spacing: -0.015em; margin: 0; }}
    .fx-card-sub {{ font-size: 0.74rem; color: #8B92A5; font-weight: 500; margin: 0; }}
    .fx-gauge-stage {{
        position: relative;
        width: 224px;
        height: 118px;
        margin: 10px auto 2px auto;
        overflow: hidden;
    }}
    .fx-gauge-ring {{ position: absolute; left: 0; top: 6px; width: 224px; height: 224px; border-radius: 50%; }}
    .fx-gauge-hole {{ position: absolute; left: 34px; top: 40px; width: 156px; height: 156px; border-radius: 50%; background: #FFFFFF; z-index: 2; }}
    .fx-gauge-needle {{ position: absolute; left: 112px; top: 118px; width: 112px; height: 2.5px; background: transparent; transform-origin: 0% 50%; z-index: 3; }}
    .fx-gauge-needle::after {{ content: ""; position: absolute; right: -3px; top: 0; width: 44px; height: 2.5px; background: #4338CA; border-radius: 999px; }}
    .fx-gauge-center {{ position: absolute; left: 0; right: 0; bottom: 4px; text-align: center; z-index: 4; }}
    .fx-gauge-pct {{ font-size: 1.54rem; font-weight: 800; color: #141726; letter-spacing: -0.03em; line-height: 1.05; font-variant-numeric: tabular-nums; }}
    .fx-gauge-sub {{ font-size: 0.71rem; font-weight: 700; margin-top: 3px; }}
    .fx-gauge-footer {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-top: 10px;
        padding-top: 10px;
        border-top: 1px solid #F0F2F7;
        font-size: 0.76rem;
        font-weight: 600;
        color: #4B5563;
    }}
    .fx-gauge-footer strong {{ color: #141726; font-weight: 800; font-variant-numeric: tabular-nums; }}

    .fx-lb-value {{
        font-size: 1.75rem;
        font-weight: 800;
        color: #141726;
        letter-spacing: -0.03em;
        margin: 0.45rem 0 0.25rem 0;
        font-variant-numeric: tabular-nums;
    }}
    .fx-lb-note {{ font-size: 0.78rem; color: #6B7280; line-height: 1.45; margin: 0; }}

    /* ==================== STEP NARRATIVE CARD ==================== */
    .fx-step-card {{
        background: #FFFFFF;
        border: 1px solid #ECEEF5;
        border-left: 5px solid #5243F0;
        border-radius: 18px;
        padding: 15px 17px;
        box-shadow: 0 4px 18px rgba(17, 24, 39, 0.032);
    }}
    .fx-step-head {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.4rem;
        flex-wrap: wrap;
        margin-bottom: 0.42rem;
    }}
    .fx-step-badge {{
        display: inline-block;
        font-size: 0.7rem;
        font-weight: 700;
        padding: 0.16rem 0.58rem;
        border-radius: 999px;
        color: #FFFFFF;
    }}
    .fx-step-node-title {{ font-size: 0.96rem; font-weight: 800; color: #141726; margin: 0 0 0.34rem 0; }}
    .fx-step-reason {{
        font-size: 0.8rem;
        line-height: 1.46;
        color: #374151;
        background: #F6F7FB;
        border: 1px solid #ECEEF5;
        border-radius: 12px;
        padding: 0.52rem 0.68rem;
        margin: 0 0 0.48rem 0;
    }}
    .fx-step-meta {{ font-size: 0.74rem; color: #4B5563; line-height: 1.56; }}
    .fx-slot-chip {{
        display: inline-block;
        font-size: 0.69rem;
        font-weight: 700;
        padding: 0.11rem 0.46rem;
        border-radius: 999px;
        margin: 0.06rem 0.16rem 0.06rem 0;
        white-space: nowrap;
    }}

    /* ==================== LOAD STRIP & BADGES ==================== */
    .fx-load-strip {{ display: flex; flex-wrap: wrap; gap: 0.4rem; margin: 0.5rem 0 0.05rem 0; }}
    .fx-load-chip {{
        display: inline-flex;
        align-items: center;
        gap: 0.34rem;
        font-size: 0.74rem;
        font-weight: 600;
        padding: 0.22rem 0.62rem;
        border-radius: 999px;
        border: 1px solid transparent;
    }}
    .fx-load-dot {{ width: 7px; height: 7px; border-radius: 999px; display: inline-block; }}
    .fx-badge-pill {{
        display: inline-block;
        background: #EEECFE;
        color: #5243F0;
        font-size: 0.7rem;
        font-weight: 700;
        padding: 0.15rem 0.54rem;
        border-radius: 999px;
        white-space: nowrap;
    }}
    .fx-badge-pill.green {{ background: #DCFCE7; color: #166534; }}
    .fx-badge-pill.muted {{ background: #F1F5F9; color: #475569; }}
    .fx-badge-pill.red {{ background: #FEE2E2; color: #991B1B; }}
    .fx-card-head-row {{ display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; margin-bottom: 0.25rem; }}

    /* ==================== SEARCH BANNER ==================== */
    .fx-search-banner {{
        background: #EEECFE;
        border: 1px solid #D9D5FC;
        border-radius: 14px;
        padding: 0.48rem 0.85rem;
        font-size: 0.8rem;
        color: #3730A3;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.36rem;
    }}
    .fx-search-chip {{
        background: #FFFFFF;
        color: #141726;
        border: 1px solid #D4D0FA;
        border-radius: 999px;
        padding: 0.12rem 0.52rem;
        font-size: 0.73rem;
        font-weight: 600;
    }}

    /* ==================== CALENDAR GRID & CLEAN HTML TABLES ==================== */
    .fx-cal-wrap {{ overflow-x: auto; border: 1px solid #ECEEF5; border-radius: 14px; background: #FFFFFF; }}
    .fx-cal-table {{ width: 100%; border-collapse: collapse; min-width: 680px; font-size: 0.83rem; }}
    .fx-cal-table th {{
        background: linear-gradient(135deg, #5243F0 0%, #4338CA 100%);
        color: #FFFFFF;
        font-weight: 700;
        padding: 0.68rem 0.8rem;
        text-align: left;
        border-right: 1px solid rgba(255, 255, 255, 0.16);
    }}
    .fx-cal-table th:last-child {{ border-right: none; }}
    .fx-cal-table td {{ vertical-align: top; padding: 0.62rem; border: 1px solid #EEF0F6; background: #FFFFFF; }}
    .fx-cal-session {{ background: #FAFBFD !important; font-weight: 700; color: #374151; width: 150px; white-space: nowrap; }}
    .fx-cal-slot-box {{ border-radius: 12px; padding: 0.54rem 0.62rem; border: 1px solid transparent; }}
    .fx-cal-slot-tag {{
        display: inline-block;
        font-size: 0.68rem;
        font-weight: 700;
        color: #FFFFFF;
        padding: 0.13rem 0.48rem;
        border-radius: 999px;
        margin-bottom: 0.4rem;
    }}
    .fx-cal-item-card {{
        background: rgba(255, 255, 255, 0.94);
        border-radius: 8px;
        padding: 0.36rem 0.48rem;
        margin-bottom: 0.32rem;
        border-left: 3px solid transparent;
    }}
    .fx-cal-item-card:last-child {{ margin-bottom: 0; }}
    .fx-cal-item-name {{ font-weight: 700; color: #141726; font-size: 0.82rem; }}
    .fx-cal-item-meta {{ font-size: 0.71rem; color: #6B7280; }}
    .fx-cal-empty {{ color: #CBD5E1; font-size: 0.85rem; text-align: center; padding: 0.9rem 0; }}

    .fx-clean-wrap {{ overflow-x: auto; border: 1px solid #ECEEF5; border-radius: 14px; background: #FFFFFF; }}
    .fx-clean-table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
    .fx-clean-table th {{
        background: #F6F7FB;
        color: #4B5563;
        font-weight: 700;
        text-align: left;
        padding: 0.66rem 0.82rem;
        border-bottom: 1px solid #ECEEF5;
        font-size: 0.76rem;
        white-space: nowrap;
    }}
    .fx-clean-table td {{
        padding: 0.66rem 0.82rem;
        border-bottom: 1px solid #F1F3F8;
        color: #1F2937;
        line-height: 1.44;
        vertical-align: middle;
    }}
    .fx-clean-table tbody tr:hover td {{ background: #FAFBFD; }}
    .fx-clean-table tr:last-child td {{ border-bottom: none; }}
    .fx-code-pill {{
        display: inline-block;
        background: #EEECFE;
        color: #4338CA;
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.74rem;
        font-weight: 700;
        padding: 0.14rem 0.48rem;
        border-radius: 999px;
        white-space: nowrap;
    }}

    /* ==================== GUIDE QUICK STEPS & REF CARD ==================== */
    .fx-step-list {{ display: flex; flex-direction: column; gap: 0.65rem; margin-top: 0.6rem; }}
    .fx-step-item {{ display: flex; align-items: flex-start; gap: 0.65rem; }}
    .fx-step-num {{
        width: 24px;
        height: 24px;
        border-radius: 999px;
        background: #EEECFE;
        color: #5243F0;
        font-size: 0.74rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 1px;
    }}
    .fx-step-text {{ font-size: 0.81rem; color: #374151; line-height: 1.42; }}
    .fx-step-text strong {{ color: #141726; }}

    .fx-ref-card {{
        background: #F4F2FF;
        border: 1px solid #DDD8FE;
        border-radius: 18px;
        padding: 15px 18px;
    }}
    .fx-ref-card a {{
        display: inline-block;
        margin-top: 0.4rem;
        font-size: 0.79rem;
        font-weight: 700;
        color: #4338CA;
        text-decoration: none;
    }}
    .fx-ref-card a:hover {{ text-decoration: underline; }}

    /* ==================== STEPPER & CONCEPT CARDS ==================== */
    .st-key-btn_sim_prev button,
    .st-key-btn_sim_next button,
    .st-key-btn_sim_reset button,
    .st-key-btn_sim_autoplay button {{
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.8rem !important;
        min-height: 2.3rem !important;
    }}
    .st-key-btn_sim_autoplay button[kind="primary"],
    .st-key-btn_sim_autoplay button[data-testid="stBaseButton-primary"] {{
        background: linear-gradient(135deg, #5B4BFF 0%, #4C3EE8 100%) !important;
        border: none !important;
        box-shadow: 0 8px 18px rgba(82, 67, 240, 0.26) !important;
    }}
    .st-key-btn_sim_autoplay button[kind="primary"] *,
    .st-key-btn_sim_autoplay button[data-testid="stBaseButton-primary"] * {{
        color: #FFFFFF !important;
    }}

    .fx-concept-card {{
        background: #FFFFFF;
        border: 1px solid #ECEEF5;
        border-radius: 18px;
        padding: 16px;
        box-shadow: 0 4px 18px rgba(17, 24, 39, 0.03);
        height: 100%;
    }}
    .fx-concept-title {{ font-size: 0.94rem; font-weight: 800; color: #141726; margin: 0.58rem 0 0.22rem 0; }}
    .fx-concept-desc {{ font-size: 0.79rem; color: #4B5563; line-height: 1.45; margin: 0; }}

    /* Progress bar */
    div[data-testid="stProgress"] > div > div > div {{
        background: linear-gradient(90deg, #7C6FFF 0%, #5243F0 100%) !important;
        border-radius: 999px !important;
    }}
    div[data-testid="stProgress"] > div > div {{
        background: #EEECFE !important;
        border-radius: 999px !important;
    }}
</style>
"""

SIDEBAR_EXPANDED_CSS = """
<style>
    section[data-testid="stSidebar"] {
        width: 272px !important;
        min-width: 272px !important;
        max-width: 272px !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding-top: 0.95rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
</style>
"""

SIDEBAR_MINIMIZED_CSS = """
<style>
    section[data-testid="stSidebar"] {
        width: 78px !important;
        min-width: 78px !important;
        max-width: 78px !important;
        overflow-x: hidden !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding-top: 0.95rem !important;
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
    }
    .st-key-sidebar_config_section {
        display: none !important;
    }
    [class*="st-key-nav_"] button,
    .st-key-btn_sidebar_open_cfg button {
        width: 44px !important;
        min-width: 44px !important;
        height: 44px !important;
        min-height: 44px !important;
        padding: 0 !important;
        margin: 0 auto !important;
        border-radius: 14px !important;
        justify-content: center !important;
        align-items: center !important;
    }
    [class*="st-key-nav_"] button > div,
    .st-key-btn_sidebar_open_cfg button > div {
        justify-content: center !important;
        gap: 0 !important;
        width: auto !important;
    }
    [class*="st-key-nav_"] button p,
    .st-key-btn_sidebar_open_cfg button p {
        display: none !important;
    }
</style>
"""


def render_html_block(raw_html: str) -> None:
    """Render HTML aman melalui st.html (ikon memakai CSS data URI agar tidak dihapus DOMPurify)."""
    compact = "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())
    st.html(compact)


# =============================================================================
# FUNGSI CACHING
# =============================================================================
@st.cache_data(show_spinner=False)
def cached_layout(items_json: str) -> dict[str, tuple[float, float]]:
    items = json.loads(items_json)
    return compute_deterministic_layout(build_conflict_graph(items), seed=42)


@st.cache_data(show_spinner=False)
def cached_comparison(
    items_json: str,
    max_per_slot: int | None,
    days_tuple: tuple[str, ...],
    sessions_tuple: tuple[str, ...],
) -> list[dict[str, Any]]:
    items = json.loads(items_json)
    graph = build_conflict_graph(items)
    days_list, sessions_list = list(days_tuple), list(sessions_tuple)
    slot_fn = lambda c: get_slot_label(c, days=days_list, sessions=sessions_list)
    return compare_algorithms(graph=graph, max_per_slot=max_per_slot, slot_label_fn=slot_fn)


@st.cache_data(show_spinner=False)
def cached_clique_number(items_json: str) -> int | None:
    items = json.loads(items_json)
    graph = build_conflict_graph(items)
    n = graph.number_of_nodes()
    if n == 0:
        return 0
    if n > 40:
        return None
    return max((len(clique) for clique in nx.find_cliques(graph)), default=0)


def items_to_csv_bytes(items: list[dict[str, Any]]) -> bytes:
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
    items = json.loads(items_json)
    graph = build_conflict_graph(items)
    days_list, sessions_list = list(days_tuple), list(sessions_tuple)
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
        df=df, days=days_list, sessions=sessions_list, metadata=meta
    )


# =============================================================================
# SESSION STATE & CALLBACKS
# =============================================================================
def init_session_state() -> None:
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "dashboard"
    if "sidebar_minimized" not in st.session_state:
        st.session_state["sidebar_minimized"] = False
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
        st.session_state["autoplay_speed"] = "Cepat (0.8s)"
    if "schedule_days_sig" not in st.session_state:
        st.session_state["schedule_days_sig"] = ()


def parse_days_and_sessions() -> tuple[list[str], list[str]]:
    raw_days = st.session_state.get("days_text", ", ".join(DEFAULT_DAYS))
    days = list(dict.fromkeys(d.strip() for d in raw_days.split(",") if d.strip())) or list(DEFAULT_DAYS)
    raw_sessions = st.session_state.get("sessions_text", "\n".join(DEFAULT_SESSIONS))
    sessions = [s.strip() for s in raw_sessions.splitlines() if s.strip()] or list(DEFAULT_SESSIONS)
    return days, sessions


def make_run_signature(items_json: str, algo_key: str, max_per_slot: int | None) -> str:
    return f"{algo_key}|{max_per_slot}|{items_json}"


def _set_page(page_key: str) -> None:
    st.session_state["active_page"] = page_key
    if page_key != "dashboard":
        st.session_state["auto_play"] = False


def _toggle_sidebar() -> None:
    st.session_state["sidebar_minimized"] = not bool(st.session_state.get("sidebar_minimized", False))


def _expand_sidebar() -> None:
    st.session_state["sidebar_minimized"] = False


def _handle_add_manual_item() -> None:
    clean_name = st.session_state.get("manual_new_name", "").strip()
    clean_cat = st.session_state.get("manual_new_cat", "").strip() or "Umum"
    selected_confs = list(st.session_state.get("manual_new_conflicts", []))
    existing_names = [it["name"] for it in st.session_state["manual_items"]]

    if not clean_name:
        st.session_state["manual_feedback"] = ("warning", "Nama kegiatan wajib diisi.")
        return
    if clean_name.lower() in {n.lower() for n in existing_names}:
        st.session_state["manual_feedback"] = ("warning", f"'{clean_name}' sudah ada.")
        return

    st.session_state["manual_items"].append(
        {"name": clean_name, "category": clean_cat, "conflicts": selected_confs}
    )
    for it in st.session_state["manual_items"]:
        if it["name"] in selected_confs and clean_name not in it["conflicts"]:
            it["conflicts"].append(clean_name)

    st.session_state["manual_new_name"] = ""
    st.session_state["manual_new_cat"] = "Semester 3"
    st.session_state["manual_new_conflicts"] = []
    st.session_state["manual_edit_rev"] = st.session_state.get("manual_edit_rev", 0) + 1
    st.session_state["manual_feedback"] = ("success", f"'{clean_name}' ditambahkan.")


def _handle_reset_schedule_cfg() -> None:
    st.session_state["days_text"] = ", ".join(DEFAULT_DAYS)
    st.session_state["sessions_text"] = "\n".join(DEFAULT_SESSIONS)


def _handle_shuffle_manual_items() -> None:
    items_copy = list(st.session_state["manual_items"])
    if len(items_copy) > 1:
        random.shuffle(items_copy)
        st.session_state["manual_items"] = items_copy
        st.session_state["manual_feedback"] = ("info", "Urutan vertex diacak.")


def _handle_load_padat_preset() -> None:
    st.session_state["data_source_mode"] = "Dataset Preset"
    st.session_state["active_preset_id"] = "eas_padat"
    st.session_state["preset_selector"] = "eas_padat"
    st.session_state["auto_play"] = False


def _handle_promo_action() -> None:
    if (
        st.session_state.get("data_source_mode") != "Dataset Preset"
        or st.session_state.get("active_preset_id") != "eas_padat"
    ):
        _handle_load_padat_preset()
    st.session_state["active_page"] = "compare"
    st.session_state["auto_play"] = False
    st.session_state["_force_app_rerun"] = True


def _get_initials(full_name: str) -> str:
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "U"
    return parts[0][:2].upper() if len(parts) == 1 else (parts[0][0] + parts[-1][0]).upper()


# =============================================================================
# SIDEBAR (EXPANDED 272px ↔ MINIMIZED ICON RAIL 78px)
# =============================================================================
def render_sidebar() -> tuple[list[dict[str, Any]], str, str, int | None, list[str], list[str]]:
    is_mini = bool(st.session_state.get("sidebar_minimized", False))
    st.markdown(SIDEBAR_MINIMIZED_CSS if is_mini else SIDEBAR_EXPANDED_CSS, unsafe_allow_html=True)

    with st.sidebar:
        if is_mini:
            render_html_block('<div class="fx-brand center"><span class="fx-ico ico-logo" aria-hidden="true"></span></div>')
            st.button(
                "",
                icon=":material/chevron_right:",
                key="btn_sidebar_toggle",
                help="Perluas sidebar",
                on_click=_toggle_sidebar,
            )
            st.divider()
        else:
            bh_l, bh_r = st.columns([3.2, 0.9], vertical_alignment="center")
            with bh_l:
                render_html_block(
                    '<div class="fx-brand">'
                    '<span class="fx-ico ico-logo" aria-hidden="true"></span>'
                    '<span class="fx-brand-name">graphflex</span>'
                    '</div>'
                )
            with bh_r:
                st.button(
                    "",
                    icon=":material/chevron_left:",
                    key="btn_sidebar_toggle",
                    help="Minimize sidebar",
                    on_click=_toggle_sidebar,
                )
            render_html_block('<div class="fx-nav-heading">Menu</div>')

        active_page = st.session_state.get("active_page", "dashboard")
        nav_items = [
            ("dashboard", "nav_dashboard", "Dashboard", ":material/home:"),
            ("schedule", "nav_schedule", "Jadwal & Export", ":material/calendar_month:"),
            ("compare", "nav_compare", "Perbandingan", ":material/bar_chart:"),
            ("guide", "nav_guide", "Panduan & Teori", ":material/menu_book:"),
        ]
        for page_key, btn_key, label, icon in nav_items:
            st.button(
                "" if is_mini else label,
                icon=icon,
                help=label if is_mini else None,
                type="primary" if active_page == page_key else "secondary",
                width="stretch" if not is_mini else "content",
                key=btn_key,
                on_click=_set_page,
                args=(page_key,),
            )

        if is_mini:
            st.divider()
            st.button(
                "",
                icon=":material/tune:",
                key="btn_sidebar_open_cfg",
                help="Buka pengaturan",
                on_click=_expand_sidebar,
            )
        else:
            st.divider()
            render_html_block('<div class="fx-nav-heading">Pengaturan</div>')

        # PENTING: Selalu tetap di-mount agar state widget tidak hilang saat minimize;
        # saat minimized disembunyikan via CSS (.st-key-sidebar_config_section { display: none; }).
        with st.container(key="sidebar_config_section"):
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
                    "Dataset",
                    options=preset_keys,
                    index=default_idx,
                    format_func=lambda k: PRESETS[k]["short_title"],
                    key="preset_selector",
                    help=PRESETS[st.session_state["active_preset_id"]]["description"],
                )
                st.session_state["active_preset_id"] = selected_preset
                active_items = get_preset_items(selected_preset)
                dataset_label = PRESETS[selected_preset]["short_title"]

            elif data_source == "Edit Manual":
                fb = st.session_state.get("manual_feedback")
                if fb:
                    level, msg = fb
                    getattr(st, level if level in ("success", "warning", "info") else "info")(msg)
                    st.session_state["manual_feedback"] = None

                with st.expander("➕ Tambah Kegiatan", expanded=False):
                    existing_names = [it["name"] for it in st.session_state["manual_items"]]
                    if "manual_new_cat" not in st.session_state:
                        st.session_state["manual_new_cat"] = "Semester 3"
                    st.text_input("Nama Kegiatan", key="manual_new_name", placeholder="Contoh: Komputasi Statistik")
                    st.text_input("Kategori", key="manual_new_cat")
                    st.multiselect("Konflik Dengan", options=existing_names, key="manual_new_conflicts")
                    st.button("Tambah", type="primary", width="stretch", key="btn_add_manual", on_click=_handle_add_manual_item)

                with st.expander("✏️ Kelola / Hapus", expanded=False):
                    current_items = st.session_state["manual_items"]
                    if not current_items:
                        st.info("Belum ada kegiatan.")
                    else:
                        all_names = [it["name"] for it in current_items]
                        target_name = st.selectbox("Pilih Kegiatan", options=all_names, key="manual_edit_target")
                        target_obj = next((it for it in current_items if it["name"] == target_name), current_items[0])
                        target_name = target_obj["name"]
                        other_names = [n for n in all_names if n != target_name]
                        current_confs = [c for c in target_obj.get("conflicts", []) if c in other_names]
                        edit_rev = st.session_state.get("manual_edit_rev", 0)
                        updated_confs = st.multiselect(
                            "Daftar Konflik",
                            options=other_names,
                            default=current_confs,
                            key=f"edit_confs_{target_name}_{edit_rev}",
                        )
                        c_s, c_d = st.columns(2)
                        with c_s:
                            if st.button("Simpan", width="stretch", key="btn_save_confs"):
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
                                st.session_state["manual_feedback"] = ("success", "Konflik disimpan.")
                                st.rerun()
                        with c_d:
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

                        st.button("🔀 Acak Urutan", width="stretch", key="btn_shuffle_manual", on_click=_handle_shuffle_manual_items)
                        st.download_button(
                            label="⬇️ Export CSV",
                            data=items_to_csv_bytes(current_items),
                            file_name="data_manual_jadwal.csv",
                            mime="text/csv",
                            width="stretch",
                            key="btn_export_manual_csv",
                        )

                    st.divider()
                    reload_preset = st.selectbox(
                        "Salin dari preset",
                        options=list(PRESETS.keys()),
                        format_func=lambda k: PRESETS[k]["short_title"],
                        key="manual_reload_preset",
                    )
                    if st.button("Muat Preset", width="stretch", key="btn_reload_manual"):
                        st.session_state["manual_items"] = get_preset_items(reload_preset)
                        st.session_state["manual_edit_rev"] = st.session_state.get("manual_edit_rev", 0) + 1
                        st.rerun()

                active_items = st.session_state["manual_items"]
                dataset_label = f"Manual ({len(active_items)} item)"

            else:
                with st.expander("📤 Upload CSV", expanded=True):
                    st.download_button(
                        label="⬇️ Template CSV",
                        data=generate_csv_template().encode("utf-8-sig"),
                        file_name="template_jadwal_sains_data_its.csv",
                        mime="text/csv",
                        width="stretch",
                    )
                    uploaded = st.file_uploader("File CSV", type=["csv"], key="csv_uploader")
                    if uploaded is not None:
                        parsed_items, err_msg, warn_list = parse_uploaded_csv(uploaded.getvalue())
                        if err_msg:
                            st.session_state["uploaded_items"] = None
                            st.session_state["uploaded_filename"] = ""
                            st.error(err_msg)
                        elif parsed_items is not None:
                            st.session_state["uploaded_items"] = parsed_items
                            st.session_state["uploaded_filename"] = uploaded.name
                            st.success(f"{len(parsed_items)} kegiatan dimuat.")
                            for w in warn_list:
                                st.warning(w)
                    else:
                        st.session_state["uploaded_items"] = None
                        st.session_state["uploaded_filename"] = ""

                if st.session_state["uploaded_items"]:
                    active_items = st.session_state["uploaded_items"]
                    dataset_label = st.session_state["uploaded_filename"]
                else:
                    active_items = get_preset_items(st.session_state["active_preset_id"])
                    dataset_label = PRESETS[st.session_state["active_preset_id"]]["short_title"]

            algo_keys = list(ALGORITHM_META.keys())
            selected_algo = st.selectbox(
                "Algoritma",
                options=algo_keys,
                index=0,
                format_func=lambda k: ALGORITHM_META[k]["short_name"],
                key="selected_algo",
                help=ALGORITHM_META[st.session_state.get("selected_algo", "basic_greedy")]["description"],
            )
            render_html_block(
                f'<div style="margin:-0.25rem 0 0.45rem 0;">'
                f'<span class="fx-code-pill">{html.escape(ALGORITHM_META[selected_algo]["complexity"])}</span>'
                f'</div>'
            )

            enable_cap = st.toggle(
                "Batas Ruangan",
                value=False,
                key="enable_capacity",
                help="Batasi jumlah kegiatan paralel per slot.",
            )
            max_per_slot: int | None = None
            if enable_cap:
                max_per_slot = int(
                    st.number_input("Maks / slot", min_value=1, max_value=25, value=3, step=1, key="capacity_value")
                )

            with st.expander("🗓️ Hari & Sesi", expanded=False):
                st.text_input("Hari (koma)", key="days_text")
                st.text_area("Sesi (1/baris)", key="sessions_text", height=96)
                st.button(
                    "Reset Default",
                    width="stretch",
                    key="btn_reset_schedule_cfg",
                    on_click=_handle_reset_schedule_cfg,
                )

        days, sessions = parse_days_and_sessions()
        avatar_bgs = [
            "linear-gradient(135deg, #5B4BFF 0%, #7C6FFF 100%)",
            "linear-gradient(135deg, #10B981 0%, #059669 100%)",
            "linear-gradient(135deg, #F59E0B 0%, #EA580C 100%)",
        ]

        st.divider()
        if is_mini:
            mini_items = []
            for idx, member in enumerate(TEAM_MEMBERS):
                m_init = _get_initials(member["nama"])
                bg = avatar_bgs[idx % len(avatar_bgs)]
                mini_items.append(
                    f'<div class="fx-team-avatar" style="background:{bg};" '
                    f'title="{html.escape(member["nama"])} · {html.escape(member["nrp"])}">'
                    f'{html.escape(m_init)}</div>'
                )
            render_html_block(f'<div class="fx-team-mini-stack">{"".join(mini_items)}</div>')
        else:
            team_rows = []
            for idx, member in enumerate(TEAM_MEMBERS):
                m_init = _get_initials(member["nama"])
                bg = avatar_bgs[idx % len(avatar_bgs)]
                team_rows.append(
                    '<div class="fx-team-row">'
                    f'<div class="fx-team-avatar" style="background:{bg};">{html.escape(m_init)}</div>'
                    '<div class="fx-team-meta">'
                    f'<strong>{html.escape(member["nama"])}</strong>'
                    f'{html.escape(member["nrp"])}'
                    '</div>'
                    '</div>'
                )
            render_html_block(
                f'<div class="fx-team-card">'
                f'<div class="fx-team-title">Tim Penyusun ({len(TEAM_MEMBERS)} Anggota)</div>'
                f'{"".join(team_rows)}'
                f'</div>'
            )

    return active_items, dataset_label, selected_algo, max_per_slot, days, sessions


# =============================================================================
# KOMPONEN HTML / CSS BANTU (FLEX STYLE)
# =============================================================================
def _kpi_card_html(
    label: str,
    value: str,
    delta_text: str,
    delta_kind: str,
    icon_cls: str,
    icon_tone: str = "",
) -> str:
    tone_cls = f" {icon_tone}" if icon_tone else ""
    return (
        '<div class="fx-kpi-card">'
        f'<div class="fx-kpi-icon{tone_cls}"><span class="fx-ico {icon_cls}" aria-hidden="true"></span></div>'
        '<div class="fx-kpi-body">'
        f'<div class="fx-kpi-label">{html.escape(label)}</div>'
        '<div class="fx-kpi-value-row">'
        f'<span class="fx-kpi-value">{html.escape(value)}</span>'
        f'<span class="fx-delta {delta_kind}">{html.escape(delta_text)}</span>'
        "</div>"
        "</div>"
        "</div>"
    )


def render_semicircle_gauge_card(
    utilization_pct: float,
    avg_per_slot: float,
    clique_num: int | None,
    saved_vs_greedy: int,
    efficiency_pct: float,
    is_optimal: bool,
) -> None:
    pct = max(0.0, min(100.0, float(utilization_pct)))
    fill_deg = 1.8 * pct
    needle_deg = fill_deg - 180.0
    mid_deg = fill_deg * 0.55
    ring_style = (
        f"background: conic-gradient(from 270deg, "
        f"#8B80F9 0deg, #5B4BFF {mid_deg:.1f}deg, #4338CA {fill_deg:.1f}deg, "
        f"#EEECFE {fill_deg:.1f}deg, #EEECFE 180deg, transparent 180deg);"
    )

    if saved_vs_greedy > 0:
        sub_delta = f"↑ Hemat {efficiency_pct:.1f}%"
        sub_color = "#22A85A"
    elif is_optimal:
        sub_delta = "✓ Optimal"
        sub_color = "#22A85A"
    else:
        sub_delta = "Beban rata-rata slot"
        sub_color = "#5243F0"

    pct_display = f"{pct:.1f}%".replace(".", ",")
    lb_display = f"ω = {clique_num}" if clique_num is not None else "—"

    render_html_block(
        f"""
        <div class="fx-gauge-card">
            <div class="fx-card-head-row">
                <div class="fx-card-title">Utilisasi Slot</div>
                <span class="fx-badge-pill{' green' if is_optimal else ''}">
                    {'Optimal' if is_optimal else 'Heuristik'}
                </span>
            </div>
            <div class="fx-gauge-stage" aria-label="Gauge utilisasi slot {pct_display}">
                <div class="fx-gauge-ring" style="{ring_style}"></div>
                <div class="fx-gauge-hole"></div>
                <div class="fx-gauge-needle" style="transform: rotate({needle_deg:.1f}deg);"></div>
                <div class="fx-gauge-center">
                    <div class="fx-gauge-pct">{pct_display}</div>
                    <div class="fx-gauge-sub" style="color:{sub_color};">{html.escape(sub_delta)}</div>
                </div>
            </div>
            <div class="fx-gauge-footer">
                <span><span style="color:#22A85A;">✓</span> Rata-rata <strong>{avg_per_slot:.2f}</strong></span>
                <span><span style="color:#5243F0;">↗</span> Batas <strong>{html.escape(lb_display)}</strong></span>
            </div>
        </div>
        """
    )


def render_step_narrative_card(
    step_num: int,
    total_steps: int,
    steps: list[dict[str, Any]],
    algo_name: str,
    days: list[str],
    sessions: list[str],
) -> None:
    if total_steps == 0:
        render_html_block(
            """
            <div class="fx-step-card" style="border-left-color:#94A3B8;">
                <span class="fx-step-badge" style="background:#94A3B8;">Kosong</span>
                <div class="fx-step-node-title">Belum Ada Kegiatan</div>
                <div class="fx-step-reason">Pilih preset atau tambah kegiatan di sidebar.</div>
            </div>
            """
        )
        return

    if step_num <= 0:
        render_html_block(
            f"""
            <div class="fx-step-card" style="border-left-color:#8B92A5;">
                <div class="fx-step-head">
                    <span class="fx-step-badge" style="background:#8B92A5;">Langkah 0 / {total_steps}</span>
                </div>
                <div class="fx-step-node-title">Belum Dijadwalkan</div>
                <div class="fx-step-reason">Tekan <strong>Next</strong> atau <strong>Auto-Play</strong> ({html.escape(algo_name)}).</div>
            </div>
            """
        )
        return

    step_data = steps[step_num - 1]
    assigned_color = step_data["assigned_color"]
    slot_info = get_slot_info(assigned_color, days=days, sessions=sessions)
    c_style = slot_info["color"]

    if step_data["forbidden_colors"]:
        forbidden_html = "".join(
            f'<span class="fx-slot-chip" style="background:{get_slot_info(fc, days=days, sessions=sessions)["color"]["bg"]}; '
            f'color:{get_slot_info(fc, days=days, sessions=sessions)["color"]["text"]};">'
            f'{html.escape(get_slot_info(fc, days=days, sessions=sessions)["short_label"])}</span>'
            for fc in step_data["forbidden_colors"]
        )
    else:
        forbidden_html = '<span style="color:#8B92A5;">—</span>'

    full_html = ""
    if step_data.get("full_colors"):
        fchips = "".join(
            f'<span class="fx-slot-chip" style="background:#FEE2E2; color:#991B1B;">'
            f'{html.escape(get_slot_info(fc, days=days, sessions=sessions)["short_label"])}</span>'
            for fc in step_data["full_colors"]
        )
        full_html = f" &nbsp;·&nbsp; <strong>Penuh:</strong> {fchips}"

    render_html_block(
        f"""
        <div class="fx-step-card" style="border-left-color:{c_style['fill']};">
            <div class="fx-step-head">
                <span class="fx-step-badge" style="background:{c_style['fill']};">Langkah {step_num}/{total_steps} · Slot {assigned_color + 1}</span>
                <span class="fx-slot-chip" style="background:{c_style['bg']}; color:{c_style['text']};">{html.escape(slot_info['short_label'])}</span>
            </div>
            <div class="fx-step-node-title">{html.escape(step_data['current_node'])}</div>
            <div class="fx-step-reason">{html.escape(step_data['reason'])}</div>
            <div class="fx-step-meta">
                <strong>Deg:</strong> {step_data['degree']} · <strong>Sat:</strong> {step_data['saturation_degree']}
                <br><strong>Terlarang:</strong> {forbidden_html}{full_html}
            </div>
        </div>
        """
    )


def render_calendar_grid_html(
    filtered_df: pd.DataFrame,
    days: list[str],
    sessions: list[str],
    max_slot_idx: int,
) -> None:
    if filtered_df.empty:
        st.info("Tidak ada kegiatan sesuai filter.")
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
        cells = [f'<td class="fx-cal-session">{html.escape(sess)}</td>']
        for d in day_order:
            if (d, sess) in grid_data:
                s_idx, items_in_slot = grid_data[(d, sess)]
                c_style = get_color_style(s_idx)
                border_soft = hex_to_rgba(c_style["border"], 0.25)
                cards_html = [
                    f'<div class="fx-cal-item-card" style="border-left-color:{c_style["fill"]};">'
                    f'<div class="fx-cal-item-name">{html.escape(it["name"])}</div>'
                    f'<div class="fx-cal-item-meta">{html.escape(it["category"])} · {it["degree"]} deg</div>'
                    f"</div>"
                    for it in items_in_slot
                ]
                cells.append(
                    f'<td><div class="fx-cal-slot-box" style="background:{c_style["bg"]}; border-color:{border_soft};">'
                    f'<span class="fx-cal-slot-tag" style="background:{c_style["fill"]};">Slot {s_idx + 1} · {len(items_in_slot)}</span>'
                    f'{"".join(cards_html)}</div></td>'
                )
            else:
                cells.append('<td><div class="fx-cal-empty">—</div></td>')
        body_rows.append("<tr>" + "".join(cells) + "</tr>")

    render_html_block(
        f'<div class="fx-cal-wrap"><table class="fx-cal-table"><thead><tr>{headers_html}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody></table></div>'
    )


def render_schedule_table_html(filtered_df: pd.DataFrame) -> None:
    """Render Tabel Jadwal bergaya Flex dengan badge warna slot."""
    if filtered_df.empty:
        st.info("Tidak ada kegiatan sesuai filter.")
        return

    rows_html = []
    for _, row in filtered_df.iterrows():
        s_idx = int(row["_slot_idx"])
        c_style = get_color_style(s_idx)
        rows_html.append(
            "<tr>"
            f'<td style="color:#8B92A5;font-weight:600;">{int(row["No"])}</td>'
            f'<td><span class="fx-slot-chip" style="background:{c_style["fill"]};color:#FFFFFF;padding:0.18rem 0.58rem;">'
            f'{html.escape(str(row["Slot Ke-"]))}</span></td>'
            f'<td style="font-weight:600;color:#374151;white-space:nowrap;">{html.escape(str(row["Hari"]))}</td>'
            f'<td style="white-space:nowrap;color:#4B5563;">{html.escape(str(row["Sesi / Waktu"]))}</td>'
            f'<td style="font-weight:700;color:#141726;">{html.escape(str(row["Nama Kegiatan"]))}</td>'
            f'<td style="color:#6B7280;">{html.escape(str(row["Kategori"]))}</td>'
            f'<td style="text-align:center;"><span class="fx-badge-pill muted">{int(row["Konflik (Degree)"])}</span></td>'
            f'<td style="font-size:0.77rem;color:#6B7280;">{html.escape(str(row["Konflik Dengan"]))}</td>'
            "</tr>"
        )

    render_html_block(
        '<div class="fx-clean-wrap"><table class="fx-clean-table">'
        "<thead><tr>"
        "<th>No</th><th>Slot</th><th>Hari</th><th>Sesi</th>"
        "<th>Kegiatan</th><th>Kategori</th><th style='text-align:center;'>Deg</th><th>Konflik Dengan</th>"
        f"</tr></thead><tbody>{''.join(rows_html)}</tbody></table></div>"
    )


# =============================================================================
# FRAGMENT SIMULASI (DASHBOARD BENTO GRID)
# =============================================================================
def _render_simulation_body(
    graph: Any,
    steps: list[dict[str, Any]],
    algo_name: str,
    metrics: dict[str, Any],
    clique_num: int | None,
    saved_vs_greedy: int,
    efficiency_pct: float,
    is_optimal: bool,
    pos: dict[str, tuple[float, float]],
    days: list[str],
    sessions: list[str],
    advance_tick: bool = False,
) -> None:
    total_steps = len(steps)

    if st.session_state.pop("_stop_autoplay_rerun", False):
        st.rerun(scope="app")
    if st.session_state.pop("_force_app_rerun", False):
        st.rerun(scope="app")

    if advance_tick and st.session_state.get("auto_play", False):
        if not st.session_state.pop("_skip_next_tick", False):
            if int(st.session_state["sim_step"]) < total_steps:
                next_val = int(st.session_state["sim_step"]) + 1
                st.session_state["sim_step"] = next_val
                st.session_state["sim_step_slider"] = next_val
                if next_val >= total_steps:
                    st.session_state["auto_play"] = False
                    st.rerun(scope="app")
            else:
                st.session_state["auto_play"] = False
                st.rerun(scope="app")

    current_step = max(0, min(int(st.session_state["sim_step"]), total_steps))
    if current_step == 0 or total_steps == 0:
        active_snapshot: dict[str, int] = {}
        active_node: str | None = None
    else:
        step_obj = steps[current_step - 1]
        active_snapshot = step_obj["coloring_snapshot"]
        active_node = step_obj["current_node"]

    col_left, col_right = st.columns([1.62, 1.0], gap="medium")

    with col_left:
        with st.container(key="card_graph_main"):
            h_left, h_right = st.columns([1.6, 1.0], vertical_alignment="center")
            with h_left:
                render_html_block(
                    f'<div class="fx-card-head-row" style="justify-content:flex-start;">'
                    f'<span class="fx-card-title">Conflict Graph</span>'
                    f'<span class="fx-badge-pill">Langkah {current_step}/{total_steps}</span>'
                    f'</div>'
                )
            with h_right:
                viz_mode = st.radio(
                    "Mode Visualisasi Graf",
                    options=["Plotly", "PyVis"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="viz_mode_radio",
                )

            if viz_mode == "Plotly":
                fig = create_plotly_graph(
                    graph=graph,
                    coloring_snapshot=active_snapshot,
                    current_node=active_node,
                    pos=pos,
                    days=days,
                    sessions=sessions,
                    height=445,
                )
                st.plotly_chart(
                    fig,
                    width="stretch",
                    config={"displayModeBar": True, "scrollZoom": True, "displaylogo": False},
                )
            else:
                if graph.number_of_nodes() == 0:
                    st.info("Belum ada kegiatan.")
                else:
                    pyvis_html = create_pyvis_html(
                        graph=graph,
                        coloring_snapshot=active_snapshot,
                        current_node=active_node,
                        pos=pos,
                        days=days,
                        sessions=sessions,
                        height="445px",
                    )
                    if hasattr(st, "iframe"):
                        st.iframe(pyvis_html, height=462)
                    else:
                        components.html(pyvis_html, height=462, scrolling=False)

            def _on_slider_change() -> None:
                if st.session_state.get("auto_play", False):
                    st.session_state["auto_play"] = False
                    st.session_state["_stop_autoplay_rerun"] = True
                st.session_state["sim_step"] = int(st.session_state["sim_step_slider"])

            def _go_prev() -> None:
                if st.session_state.get("auto_play", False):
                    st.session_state["auto_play"] = False
                    st.session_state["_stop_autoplay_rerun"] = True
                new_v = max(0, int(st.session_state["sim_step"]) - 1)
                st.session_state["sim_step"] = new_v
                st.session_state["sim_step_slider"] = new_v

            def _go_next() -> None:
                if st.session_state.get("auto_play", False):
                    st.session_state["auto_play"] = False
                    st.session_state["_stop_autoplay_rerun"] = True
                new_v = min(total_steps, int(st.session_state["sim_step"]) + 1)
                st.session_state["sim_step"] = new_v
                st.session_state["sim_step_slider"] = new_v

            def _go_reset() -> None:
                if st.session_state.get("auto_play", False):
                    st.session_state["auto_play"] = False
                    st.session_state["_stop_autoplay_rerun"] = True
                st.session_state["sim_step"] = 0
                st.session_state["sim_step_slider"] = 0

            def _toggle_autoplay() -> None:
                if bool(st.session_state.get("auto_play", False)):
                    st.session_state["auto_play"] = False
                    st.session_state["_stop_autoplay_rerun"] = True
                else:
                    if st.session_state.get("viz_mode_radio") != "Plotly":
                        st.session_state["viz_mode_radio"] = "Plotly"
                    if int(st.session_state["sim_step"]) >= total_steps:
                        st.session_state["sim_step"] = 0
                        st.session_state["sim_step_slider"] = 0
                    st.session_state["auto_play"] = True
                    st.session_state["_skip_next_tick"] = True
                    st.session_state["_force_app_rerun"] = True

            def _on_speed_change() -> None:
                if st.session_state.get("auto_play", False):
                    st.session_state["_skip_next_tick"] = True
                    st.session_state["_force_app_rerun"] = True

            if total_steps > 0:
                if "sim_step_slider" not in st.session_state or st.session_state["sim_step_slider"] != current_step:
                    st.session_state["sim_step_slider"] = current_step

                st.slider(
                    "Langkah",
                    min_value=0,
                    max_value=total_steps,
                    step=1,
                    key="sim_step_slider",
                    on_change=_on_slider_change,
                    label_visibility="collapsed",
                )
                st.progress(current_step / total_steps if total_steps > 0 else 0.0)

            b1, b2, b3, b4 = st.columns([0.85, 0.85, 0.85, 1.35])
            with b1:
                st.button("◀ Prev", on_click=_go_prev, disabled=(current_step <= 0), width="stretch", key="btn_sim_prev")
            with b2:
                st.button("Next ▶", on_click=_go_next, disabled=(current_step >= total_steps), width="stretch", key="btn_sim_next")
            with b3:
                st.button("↺ Reset", on_click=_go_reset, disabled=(total_steps == 0), width="stretch", key="btn_sim_reset")
            with b4:
                is_playing = bool(st.session_state.get("auto_play", False))
                st.button(
                    "⏹️ Stop" if is_playing else "▶️ Auto-Play",
                    type="primary" if not is_playing else "secondary",
                    disabled=(total_steps == 0),
                    width="stretch",
                    key="btn_sim_autoplay",
                    on_click=_toggle_autoplay,
                )

            st.radio(
                "Kecepatan",
                options=["Cepat (0.8s)", "Lambat (1.8s)"],
                horizontal=True,
                label_visibility="collapsed",
                key="autoplay_speed",
                on_change=_on_speed_change,
            )

            with st.expander("Riwayat Langkah", expanded=False):
                if steps:
                    trace_rows = [
                        {
                            "#": s["step"],
                            "Vertex": s["current_node"],
                            "Deg": s["degree"],
                            "Sat": s["saturation_degree"],
                            "Slot": s["assigned_label"],
                        }
                        for s in steps
                    ]
                    st.dataframe(pd.DataFrame(trace_rows), hide_index=True, width="stretch")
                else:
                    st.info("Belum ada langkah.")

    with col_right:
        on_padat = (
            st.session_state.get("data_source_mode") == "Dataset Preset"
            and st.session_state.get("active_preset_id") == "eas_padat"
        )
        promo_title = "Efisiensi Terbukti!" if on_padat else "Uji Kontras 16 MK?"
        promo_desc = (
            "Lihat perbandingan lengkap 3 algoritma."
            if on_padat
            else "Basic Greedy (7 slot) vs DSatur (4 slot)."
        )
        promo_btn_label = "Lihat Benchmark" if on_padat else "Uji 16 MK"

        with st.container(key="card_promo"):
            render_html_block(
                f"""
                <div class="fx-promo-flex">
                    <div>
                        <div class="fx-promo-title">{html.escape(promo_title)}</div>
                        <div class="fx-promo-desc">{html.escape(promo_desc)}</div>
                    </div>
                    <span class="fx-ico ico-promo-art" aria-hidden="true"></span>
                </div>
                """
            )
            st.button(
                promo_btn_label,
                icon=":material/arrow_upward:",
                key="btn_promo_cta",
                on_click=_handle_promo_action,
                width="stretch",
            )

        render_semicircle_gauge_card(
            utilization_pct=metrics["slot_utilization_pct"],
            avg_per_slot=metrics["avg_per_slot"],
            clique_num=clique_num,
            saved_vs_greedy=saved_vs_greedy,
            efficiency_pct=efficiency_pct,
            is_optimal=is_optimal,
        )

        render_step_narrative_card(
            step_num=current_step,
            total_steps=total_steps,
            steps=steps,
            algo_name=algo_name,
            days=days,
            sessions=sessions,
        )


@st.fragment
def simulation_fragment_idle(*args: Any, **kwargs: Any) -> None:
    _render_simulation_body(*args, advance_tick=False, **kwargs)


@st.fragment(run_every=0.8)
def simulation_fragment_autoplay_fast(*args: Any, **kwargs: Any) -> None:
    _render_simulation_body(*args, advance_tick=True, **kwargs)


@st.fragment(run_every=1.8)
def simulation_fragment_autoplay_present(*args: Any, **kwargs: Any) -> None:
    _render_simulation_body(*args, advance_tick=True, **kwargs)


# =============================================================================
# HALAMAN SEKUNDER (UNIFIED FLEX BENTO STYLE)
# =============================================================================
def render_schedule_page(
    schedule_df: pd.DataFrame,
    metrics: dict[str, Any],
    days: list[str],
    sessions: list[str],
    selected_algo: str,
    max_per_slot: int | None,
    csv_bytes: bytes,
    excel_bytes: bytes,
) -> None:
    available_days = list(dict.fromkeys(schedule_df["Hari"].tolist())) if not schedule_df.empty else []
    days_sig = tuple(available_days)

    if st.session_state["schedule_days_sig"] != days_sig:
        st.session_state["schedule_days_sig"] = days_sig
        st.session_state["schedule_day_filter"] = list(available_days)
    elif "schedule_day_filter" in st.session_state:
        st.session_state["schedule_day_filter"] = [
            d for d in st.session_state["schedule_day_filter"] if d in available_days
        ]

    # 4 KPI Cards (parity dengan Dashboard)
    render_html_block(
        '<div class="fx-kpi-grid">'
        + _kpi_card_html("Terjadwal", f"{len(schedule_df)}", "Kegiatan", "indigo", "ico-kpi-nodes")
        + _kpi_card_html("Slot Aktif", f"{metrics['num_colors']} Slot", f"Ø {metrics['avg_per_slot']:.1f}/slot", "muted", "ico-kpi-slots")
        + _kpi_card_html("Hari Dipakai", f"{len(available_days)}", "Hari", "indigo", "ico-kpi-days")
        + _kpi_card_html(
            "Validasi",
            "0 Bentrok" if metrics["is_valid"] else f"{metrics['conflict_count']} Bentrok",
            "✓ Valid" if metrics["is_valid"] else "Cek",
            "up" if metrics["is_valid"] else "down",
            "ico-kpi-valid" if metrics["is_valid"] else "ico-kpi-invalid",
            icon_tone="green" if metrics["is_valid"] else "red",
        )
        + "</div>"
    )

    calendar_capacity = len(days) * len(sessions)
    if metrics["num_colors"] > calendar_capacity:
        st.warning(
            f"Slot aktif (**{metrics['num_colors']}**) melebihi kapasitas kalender (**{calendar_capacity}**). "
            "Tambah hari/sesi di menu **Hari & Sesi**."
        )

    search_query = str(st.session_state.get("schedule_search", "")).strip()

    with st.container(key="card_schedule_toolbar"):
        tc1, tc2, tc3, tc4 = st.columns([1.25, 1.55, 0.65, 0.85], vertical_alignment="bottom")
        with tc1:
            view_type = st.radio(
                "Tampilan",
                options=["Grid Kalender", "Tabel"],
                horizontal=True,
                key="schedule_view_type",
            )
        with tc2:
            selected_days = st.multiselect(
                "Filter Hari",
                options=available_days,
                key="schedule_day_filter",
                placeholder="Pilih hari...",
            )
        with tc3:
            st.download_button(
                label="CSV",
                icon=":material/description:",
                data=csv_bytes,
                file_name=f"jadwal_{selected_algo}.csv",
                mime="text/csv",
                width="stretch",
                disabled=schedule_df.empty,
                key="btn_page_download_csv",
            )
        with tc4:
            st.download_button(
                label="Excel (.xlsx)",
                icon=":material/table_view:",
                data=excel_bytes,
                file_name=f"jadwal_{selected_algo}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
                disabled=schedule_df.empty,
                key="btn_page_download_excel",
            )

        if metrics["slot_counts"]:
            load_chips = []
            for s_idx, cnt in metrics["slot_counts"].items():
                s_info = get_slot_info(s_idx, days=days, sessions=sessions)
                c_style = s_info["color"]
                status_tag = f"{cnt}/{max_per_slot}" if max_per_slot else f"{cnt}"
                load_chips.append(
                    f'<span class="fx-load-chip" style="background:{c_style["bg"]}; color:{c_style["text"]}; '
                    f'border-color:{hex_to_rgba(c_style["border"], 0.35)};">'
                    f'<span class="fx-load-dot" style="background:{c_style["fill"]};"></span>'
                    f'Slot {s_idx + 1} · {html.escape(s_info["short_label"])}: {status_tag}</span>'
                )
            render_html_block(f'<div class="fx-load-strip">{"".join(load_chips)}</div>')

    filtered_df = schedule_df.copy()
    if available_days:
        filtered_df = filtered_df[filtered_df["Hari"].isin(selected_days)]
    if search_query:
        q = search_query.lower()
        filtered_df = filtered_df[
            filtered_df["Nama Kegiatan"].str.lower().str.contains(q, na=False, regex=False)
            | filtered_df["Kategori"].str.lower().str.contains(q, na=False, regex=False)
            | filtered_df["Hari"].str.lower().str.contains(q, na=False, regex=False)
        ]

    with st.container(key="card_schedule_content"):
        title_txt = "Grid Kalender" if view_type == "Grid Kalender" else "Tabel Jadwal"
        render_html_block(
            f'<div class="fx-card-head-row" style="margin-bottom:0.65rem;">'
            f'<div class="fx-card-title">{title_txt}</div>'
            f'<span class="fx-badge-pill">{len(filtered_df)} kegiatan</span>'
            f'</div>'
        )
        if schedule_df.empty:
            st.info("Belum ada kegiatan.")
        elif available_days and not selected_days:
            st.info("Pilih minimal 1 hari pada Filter Hari.")
        elif view_type == "Grid Kalender":
            max_slot_idx = int(schedule_df["_slot_idx"].max()) if not schedule_df.empty else 0
            render_calendar_grid_html(filtered_df, days, sessions, max_slot_idx)
        else:
            render_schedule_table_html(filtered_df)


def render_compare_page(
    graph: nx.Graph,
    items_json: str,
    max_per_slot: int | None,
    days_tuple: tuple[str, ...],
    sessions_tuple: tuple[str, ...],
    clique_num: int | None,
) -> None:
    if graph.number_of_nodes() == 0:
        with st.container(key="card_compare_empty"):
            st.info("Tambahkan minimal 1 kegiatan untuk perbandingan.")
        return

    comparison = cached_comparison(items_json, max_per_slot, days_tuple, sessions_tuple)
    greedy_slots = comparison[0]["metrics"]["num_colors"]
    all_slot_counts = [r["metrics"]["num_colors"] for r in comparison]
    min_slots = min(all_slot_counts)
    best_algos = [ALGORITHM_META[r["algorithm_key"]]["short_name"] for r in comparison if r["metrics"]["num_colors"] == min_slots]

    cards_html = []
    for r in comparison:
        m = r["metrics"]
        is_best = m["num_colors"] == min_slots
        if r["algorithm_key"] == "basic_greedy":
            delta_txt, delta_cls, icon_cls = f"{m['execution_time_ms']:.2f} ms · Baseline", "muted", "ico-kpi-line"
        else:
            saved = m["slots_saved_vs_greedy"]
            delta_txt = (
                f"↓ Hemat {m['efficiency_vs_greedy_pct']:.1f}%" if saved > 0
                else (f"{m['execution_time_ms']:.2f} ms · Sama" if saved == 0 else f"+{abs(saved)} slot")
            )
            delta_cls = "up" if saved > 0 else ("indigo" if saved == 0 else "down")
            base = "bars" if r["algorithm_key"] == "welsh_powell" else "star"
            icon_cls = f"ico-kpi-{base}-{'green' if is_best else 'indigo'}"

        cards_html.append(
            _kpi_card_html(
                label=ALGORITHM_META[r["algorithm_key"]]["short_name"],
                value=f"{m['num_colors']} Slot",
                delta_text=delta_txt,
                delta_kind=delta_cls,
                icon_cls=icon_cls,
                icon_tone="green" if is_best else "",
            )
        )
    render_html_block(f'<div class="fx-kpi-grid-3">{"".join(cards_html)}</div>')

    on_padat = (
        st.session_state.get("data_source_mode") == "Dataset Preset"
        and st.session_state.get("active_preset_id") == "eas_padat"
    )
    is_optimal = clique_num is not None and max_per_slot is None and min_slots == clique_num

    # Asymmetric 2-column Bento layout matching Dashboard
    col_l, col_r = st.columns([1.62, 1.0], gap="medium")

    with col_l:
        with st.container(key="card_compare_chart"):
            st.plotly_chart(create_comparison_chart(comparison, height=345), width="stretch", config={"displaylogo": False})

        bench_rows_html = []
        for r in comparison:
            m = r["metrics"]
            status_badge = (
                '<span class="fx-badge-pill green">✓ Valid</span>'
                if m["is_valid"]
                else '<span class="fx-badge-pill red">Bentrok</span>'
            )
            if r["algorithm_key"] == "basic_greedy":
                eff_html = '<span class="fx-badge-pill muted">Baseline</span>'
            elif m["slots_saved_vs_greedy"] > 0:
                eff_html = f'<span class="fx-badge-pill green">+{m["efficiency_vs_greedy_pct"]:.1f}%</span>'
            elif m["slots_saved_vs_greedy"] == 0:
                eff_html = '<span class="fx-badge-pill muted">0%</span>'
            else:
                eff_html = f'<span class="fx-badge-pill red">{m["efficiency_vs_greedy_pct"]:.1f}%</span>'

            bench_rows_html.append(
                "<tr>"
                f'<td style="font-weight:700;color:#141726;">{html.escape(ALGORITHM_META[r["algorithm_key"]]["short_name"])}</td>'
                f'<td style="font-weight:800;color:#141726;">{m["num_colors"]}</td>'
                f'<td>{status_badge}</td>'
                f'<td style="font-variant-numeric:tabular-nums;">{m["execution_time_ms"]:.3f} ms</td>'
                f'<td style="font-variant-numeric:tabular-nums;">{m["slot_utilization_pct"]:.1f}%</td>'
                f'<td>{eff_html}</td>'
                "</tr>"
            )

        with st.container(key="card_compare_table"):
            render_html_block(
                '<div class="fx-card-title" style="margin-bottom:0.55rem;">Ringkasan Benchmark</div>'
                '<div class="fx-clean-wrap"><table class="fx-clean-table">'
                '<thead><tr><th>Algoritma</th><th>Slot</th><th>Status</th><th>Waktu</th><th>Utilisasi</th><th>Efisiensi</th></tr></thead>'
                f'<tbody>{"".join(bench_rows_html)}</tbody></table></div>'
            )

    with col_r:
        if greedy_slots > min_slots:
            saved = greedy_slots - min_slots
            pct = (saved / greedy_slots) * 100.0
            verdict_title = f"Hemat {saved} Slot ({pct:.1f}%)"
            verdict_desc = f"{', '.join(best_algos)} paling ringkas ({min_slots} vs {greedy_slots} slot)."
        elif max(all_slot_counts) > min_slots:
            verdict_title = f"{', '.join(best_algos)} Unggul"
            verdict_desc = f"Mencapai {min_slots} slot dengan 0 bentrok."
        else:
            verdict_title = f"Seri di {min_slots} Slot"
            verdict_desc = "Coba preset 16 MK untuk lihat kontras."

        with st.container(key="card_compare_verdict"):
            render_html_block(
                f"""
                <div class="fx-promo-flex">
                    <div>
                        <div class="fx-promo-title">{html.escape(verdict_title)}</div>
                        <div class="fx-promo-desc">{html.escape(verdict_desc)}</div>
                    </div>
                    <span class="fx-ico ico-promo-art" aria-hidden="true"></span>
                </div>
                """
            )
            if not on_padat:
                st.button(
                    "Muat Preset 16 MK",
                    icon=":material/rocket_launch:",
                    on_click=_handle_load_padat_preset,
                    key="btn_jump_padat",
                    width="stretch",
                )
            else:
                st.button(
                    "Lihat Jadwal",
                    icon=":material/calendar_month:",
                    on_click=_set_page,
                    args=("schedule",),
                    key="btn_compare_to_schedule",
                    width="stretch",
                )

        cap_lb = (graph.number_of_nodes() + max_per_slot - 1) // max_per_slot if max_per_slot else 0
        lb_val = f"ω = {clique_num}" if clique_num is not None else "—"
        if max_per_slot and clique_num is not None:
            lb_note = f"Batas kapasitas: ⌈{graph.number_of_nodes()}/{max_per_slot}⌉ = {cap_lb} slot · min {max(clique_num, cap_lb)}."
        elif is_optimal:
            lb_note = f"Terbukti optimal secara teoritis (χ(G) = ω(G) = {clique_num})."
        elif clique_num is not None:
            lb_note = f"Teorema χ(G) ≥ ω(G): minimal {clique_num} slot tanpa bentrok."
        else:
            lb_note = "Graf > 40 vertex, ω(G) dilewati."

        render_html_block(
            f"""
            <div class="fx-gauge-card">
                <div class="fx-card-head-row">
                    <div class="fx-card-title">Batas Bawah</div>
                    <span class="fx-badge-pill{' green' if is_optimal else ''}">{'Optimal' if is_optimal else 'Clique'}</span>
                </div>
                <div class="fx-lb-value">{html.escape(lb_val)}</div>
                <p class="fx-lb-note">{html.escape(lb_note)}</p>
            </div>
            """
        )

        with st.container(key="card_compare_order"):
            with st.expander("Urutan Pemrosesan Vertex", expanded=False):
                for r in comparison:
                    st.markdown(f"**{ALGORITHM_META[r['algorithm_key']]['short_name']}** ({r['metrics']['num_colors']} slot)")
                    order_rows = [
                        {"#": s["step"], "Vertex": s["current_node"], "Deg": s["degree"], "Slot": f"S{s['assigned_color'] + 1}"}
                        for s in r["steps"]
                    ]
                    st.dataframe(pd.DataFrame(order_rows), hide_index=True, width="stretch")


def render_guide_page(graph: nx.Graph) -> None:
    concepts = [
        ("Vertex (V)", "Satu kegiatan / mata kuliah sebagai simpul.", "", "ico-concept-vertex"),
        ("Edge (E)", "Garis konflik antar dua simpul.", "amber", "ico-concept-edge"),
        ("Color (C)", "Satu slot waktu (Hari & Sesi).", "green", "ico-concept-color"),
        ("Chromatic (χ)", "Jumlah slot minimum tanpa bentrok.", "", "ico-concept-chi"),
    ]
    concept_cards = [
        f'<div class="fx-concept-card">'
        f'<div class="fx-kpi-icon{" " + tone if tone else ""}"><span class="fx-ico {ico_cls}" aria-hidden="true"></span></div>'
        f'<div class="fx-concept-title">{html.escape(title)}</div>'
        f'<p class="fx-concept-desc">{html.escape(desc)}</p>'
        f"</div>"
        for title, desc, tone, ico_cls in concepts
    ]
    render_html_block(f'<div class="fx-kpi-grid">{"".join(concept_cards)}</div>')

    col_l, col_r = st.columns([1.55, 1.0], gap="medium")

    with col_l:
        with st.container(key="card_guide_algos"):
            render_html_block(
                """
                <div class="fx-card-title" style="margin-bottom:0.6rem;">3 Algoritma Graph Coloring</div>
                <div class="fx-clean-wrap">
                <table class="fx-clean-table">
                    <thead>
                        <tr><th>Algoritma</th><th>Prinsip</th><th>Kompleksitas</th></tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong>Basic Greedy</strong></td>
                            <td>Mewarnai sesuai urutan input dengan slot terkecil.</td>
                            <td><span class="fx-code-pill">O(V + E)</span></td>
                        </tr>
                        <tr>
                            <td><strong>Welsh-Powell</strong></td>
                            <td>Urutkan berdasarkan degree tertinggi lalu greedy.</td>
                            <td><span class="fx-code-pill">O(V log V + E)</span></td>
                        </tr>
                        <tr>
                            <td><strong>DSatur</strong></td>
                            <td>Pilih saturasi (warna tetangga) tertinggi dinamis.</td>
                            <td><span class="fx-code-pill">O(V² + E)</span></td>
                        </tr>
                    </tbody>
                </table>
                </div>
                """
            )

    with col_r:
        render_html_block(
            f"""
            <div class="fx-gauge-card" style="margin-bottom:12px;">
                <div class="fx-card-title">Alur Cepat</div>
                <div class="fx-step-list">
                    <div class="fx-step-item"><span class="fx-step-num">1</span><span class="fx-step-text"><strong>Data</strong> — Pilih preset, manual, atau CSV.</span></div>
                    <div class="fx-step-item"><span class="fx-step-num">2</span><span class="fx-step-text"><strong>Simulasi</strong> — Jalankan Auto-Play di Dashboard.</span></div>
                    <div class="fx-step-item"><span class="fx-step-num">3</span><span class="fx-step-text"><strong>Export</strong> — Unduh jadwal CSV / Excel berwarna.</span></div>
                    <div class="fx-step-item"><span class="fx-step-num">4</span><span class="fx-step-text"><strong>Bandingkan</strong> — Uji efisiensi di preset 16 MK.</span></div>
                </div>
            </div>
            <div class="fx-ref-card">
                <div class="fx-card-title" style="color:#3730A3;">Referensi Dataset</div>
                <div class="fx-card-sub" style="color:#5B52C7;margin-top:0.2rem;">Kurikulum 2023–2028 S1 Sains Data ITS</div>
                <a href="{CURRICULUM_URL}" target="_blank" rel="noopener">Buka halaman ITS ↗</a>
            </div>
            """
        )

    with st.container(key="card_guide_matrix"):
        with st.expander("Matriks Adjacency & Degree Sequence", expanded=False):
            nodes = list(graph.nodes())
            if nodes:
                deg_seq = sorted((graph.degree(n) for n in nodes), reverse=True)
                render_html_block(
                    f'<div class="fx-load-strip" style="margin-bottom:0.65rem;">'
                    f'<span class="fx-badge-pill">Δ Maks = {max(deg_seq)}</span>'
                    f'<span class="fx-badge-pill green">Rata-rata = {(sum(deg_seq) / len(deg_seq)):.2f}</span>'
                    f'<span class="fx-badge-pill muted">Sequence: {deg_seq}</span>'
                    f'</div>'
                )
                adj_df = pd.DataFrame(
                    [[1 if graph.has_edge(u, v) else 0 for v in nodes] for u in nodes],
                    index=nodes,
                    columns=nodes,
                )
                st.dataframe(adj_df, width="stretch")
            else:
                st.info("Belum ada vertex.")


# =============================================================================
# MAIN
# =============================================================================
def main() -> None:
    init_session_state()
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    items, dataset_label, selected_algo, max_per_slot, days, sessions = render_sidebar()
    items_json = json.dumps(items, sort_keys=True, ensure_ascii=False)
    days_tuple, sessions_tuple = tuple(days), tuple(sessions)

    graph = build_conflict_graph(items)
    slot_label_fn = lambda c: get_slot_label(c, days=days, sessions=sessions)
    result = run_algorithm(graph=graph, algorithm_key=selected_algo, max_per_slot=max_per_slot, slot_label_fn=slot_label_fn)
    metrics, steps = result["metrics"], result["steps"]
    total_steps = len(steps)

    sig = make_run_signature(items_json, selected_algo, max_per_slot)
    if st.session_state["sim_signature"] != sig or st.session_state["sim_step"] is None:
        st.session_state["sim_signature"] = sig
        st.session_state["sim_step"] = total_steps
        st.session_state["sim_step_slider"] = total_steps
        st.session_state["auto_play"] = False
    st.session_state["sim_step"] = max(0, min(int(st.session_state["sim_step"]), total_steps))

    pos = cached_layout(items_json)
    clique_num = cached_clique_number(items_json)
    schedule_df = build_schedule_dataframe(graph, result["coloring"], days=days, sessions=sessions)
    csv_bytes, excel_bytes = cached_export_bytes(items_json, selected_algo, max_per_slot, days_tuple, sessions_tuple, dataset_label)

    saved_vs_greedy, efficiency_pct = 0, 0.0
    if graph.number_of_nodes() > 0:
        comp_all = cached_comparison(items_json, max_per_slot, days_tuple, sessions_tuple)
        matched = next((r for r in comp_all if r["algorithm_key"] == selected_algo), None)
        if matched:
            saved_vs_greedy = int(matched["metrics"].get("slots_saved_vs_greedy", 0))
            efficiency_pct = float(matched["metrics"].get("efficiency_vs_greedy_pct", 0.0))

    is_optimal = clique_num is not None and max_per_slot is None and metrics["num_colors"] == clique_num and metrics["num_colors"] > 0

    # Top Utility Bar
    status_value = "0 Bentrok" if metrics["is_valid"] else f"{metrics['conflict_count']} Bentrok"
    status_cls = "" if metrics["is_valid"] else " error"

    u_left, u_right = st.columns([1.85, 1.45], vertical_alignment="center")
    with u_left:
        search_query = st.text_input(
            "Cari",
            placeholder="Cari mata kuliah, kode, atau hari...",
            key="schedule_search",
            label_visibility="collapsed",
        )
    with u_right:
        render_html_block(
            f"""
            <div class="fx-topbar-right">
                <div class="fx-bell-wrap" title="Slot aktif">
                    <span class="fx-ico ico-bell" aria-hidden="true"></span>
                    <span class="fx-bell-badge">{metrics['num_colors']}</span>
                </div>
                <div class="fx-balance-block">
                    <div class="fx-balance-label">Status</div>
                    <div class="fx-balance-value{status_cls}">{html.escape(status_value)}</div>
                </div>
                <div class="fx-prodi-pill">{html.escape(PROJECT_IDENTITY['prodi'])}</div>
            </div>
            """
        )

    # Page Header Row
    active_page = st.session_state.get("active_page", "dashboard")
    if active_page not in PAGE_META:
        active_page = "dashboard"
    p_meta = PAGE_META[active_page]
    short_ds = dataset_label if len(dataset_label) <= 28 else dataset_label[:27] + "…"
    algo_short = ALGORITHM_META[selected_algo]["short_name"]
    cap_tag = f" · Maks {max_per_slot}" if max_per_slot else ""

    ph_l, ph_m, ph_r = st.columns([1.65, 1.35, 0.85], vertical_alignment="center")
    with ph_l:
        render_html_block(
            f'<div class="fx-page-header">'
            f'<div class="fx-page-icon"><span class="fx-ico {p_meta["icon_cls"]}" aria-hidden="true"></span></div>'
            f'<div class="fx-page-title">{html.escape(p_meta["title"])}</div>'
            f'</div>'
        )
    with ph_m:
        render_html_block(
            f'<div class="fx-ctx-pill-wrap">'
            f'<div class="fx-ctx-pill" title="{html.escape(dataset_label)}">'
            f'<span class="fx-ico ico-cal-muted" aria-hidden="true"></span>'
            f'<span>{html.escape(short_ds)}</span>'
            f'<span class="fx-ctx-algo">{html.escape(algo_short)}{html.escape(cap_tag)}</span>'
            f'</div></div>'
        )
    with ph_r:
        st.download_button(
            label="Download Excel",
            icon=":material/cloud_download:",
            data=excel_bytes,
            file_name=f"jadwal_{selected_algo}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
            disabled=schedule_df.empty,
            key="btn_top_download_excel",
        )

    # Global search banner on non-schedule pages
    if search_query.strip() and active_page != "schedule" and not schedule_df.empty:
        q = search_query.strip().lower()
        matches_df = schedule_df[
            schedule_df["Nama Kegiatan"].str.lower().str.contains(q, na=False, regex=False)
            | schedule_df["Kategori"].str.lower().str.contains(q, na=False, regex=False)
            | schedule_df["Hari"].str.lower().str.contains(q, na=False, regex=False)
        ]
        sb_l, sb_r = st.columns([3.2, 0.85], vertical_alignment="center")
        with sb_l:
            preview = matches_df["Nama Kegiatan"].head(4).tolist()
            chips_html = "".join(f'<span class="fx-search-chip">{html.escape(n)}</span>' for n in preview)
            more = f" +{len(matches_df) - 4}" if len(matches_df) > 4 else ""
            render_html_block(
                f'<div class="fx-search-banner"><span><strong>{len(matches_df)}</strong> cocok</span>{chips_html}{more}</div>'
            )
        with sb_r:
            st.button("Buka Jadwal", width="stretch", key="btn_open_search_schedule", on_click=_set_page, args=("schedule",))

    # Workspace Tray
    with st.container(key="dashboard_canvas"):
        if active_page == "dashboard":
            avg_deg = (2.0 * metrics["num_edges"] / metrics["num_vertices"]) if metrics["num_vertices"] > 0 else 0.0
            slot_delta = (
                f"↓ Hemat {efficiency_pct:.1f}%"
                if saved_vs_greedy > 0
                else ("✓ Optimal" if is_optimal else f"{metrics['execution_time_ms']:.2f} ms")
            )
            render_html_block(
                '<div class="fx-kpi-grid">'
                + _kpi_card_html("Kegiatan", f"{metrics['num_vertices']}", "Vertices", "indigo", "ico-kpi-nodes")
                + _kpi_card_html("Konflik", f"{metrics['num_edges']}", f"Ø {avg_deg:.1f} deg", "muted", "ico-kpi-edges")
                + _kpi_card_html("Slot Waktu", f"{metrics['num_colors']} Slot", slot_delta, "up" if (saved_vs_greedy > 0 or is_optimal) else "indigo", "ico-kpi-slots")
                + _kpi_card_html(
                    "Validasi",
                    "0 Bentrok" if metrics["is_valid"] else f"{metrics['conflict_count']} Bentrok",
                    "✓ Valid" if metrics["is_valid"] else "Cek",
                    "up" if metrics["is_valid"] else "down",
                    "ico-kpi-valid" if metrics["is_valid"] else "ico-kpi-invalid",
                    icon_tone="green" if metrics["is_valid"] else "red",
                )
                + "</div>"
            )

            frag_kwargs = dict(
                graph=graph,
                steps=steps,
                algo_name=result["algorithm"],
                metrics=metrics,
                clique_num=clique_num,
                saved_vs_greedy=saved_vs_greedy,
                efficiency_pct=efficiency_pct,
                is_optimal=is_optimal,
                pos=pos,
                days=days,
                sessions=sessions,
            )
            if st.session_state.get("auto_play", False):
                if st.session_state.get("autoplay_speed") == "Lambat (1.8s)":
                    simulation_fragment_autoplay_present(**frag_kwargs)
                else:
                    simulation_fragment_autoplay_fast(**frag_kwargs)
            else:
                simulation_fragment_idle(**frag_kwargs)

        elif active_page == "schedule":
            render_schedule_page(schedule_df, metrics, days, sessions, selected_algo, max_per_slot, csv_bytes, excel_bytes)
        elif active_page == "compare":
            render_compare_page(graph, items_json, max_per_slot, days_tuple, sessions_tuple, clique_num)
        else:
            render_guide_page(graph)


if __name__ == "__main__":
    main()
