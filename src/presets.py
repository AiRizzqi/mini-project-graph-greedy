"""Dataset preset realistis (Kurikulum 2023–2028 S1 Sains Data ITS), palet warna konsisten,
label slot waktu, dan utilitas CSV."""

from __future__ import annotations

import csv
import io
from copy import deepcopy
from typing import Any

# Palet 14 warna kontras tinggi untuk Visual Linking (Graph, Tabel, Kalender, Excel)
COLOR_PALETTE: list[dict[str, str]] = [
    {"name": "Royal Indigo", "fill": "#5243F0", "bg": "#EEECFE", "border": "#4338CA", "text": "#3730A3"},
    {"name": "Hijau Emerald", "fill": "#22A85A", "bg": "#DCFCE7", "border": "#15803D", "text": "#166534"},
    {"name": "Oranye Amber", "fill": "#D97706", "bg": "#FEF3C7", "border": "#B45309", "text": "#92400E"},
    {"name": "Merah Rose", "fill": "#E11D48", "bg": "#FFE4E6", "border": "#BE123C", "text": "#9F1239"},
    {"name": "Ungu Violet", "fill": "#7C3AED", "bg": "#EDE9FE", "border": "#6D28D9", "text": "#5B21B6"},
    {"name": "Biru Cyan", "fill": "#0891B2", "bg": "#CFFAFE", "border": "#0E7490", "text": "#155E75"},
    {"name": "Magenta Fuchsia", "fill": "#C026D3", "bg": "#FAE8FF", "border": "#A21CAF", "text": "#86198F"},
    {"name": "Hijau Lime", "fill": "#65A30D", "bg": "#ECFCCB", "border": "#4D7C0F", "text": "#3F6212"},
    {"name": "Oranye Terakota", "fill": "#EA580C", "bg": "#FFEDD5", "border": "#C2410C", "text": "#9A3412"},
    {"name": "Biru Langit", "fill": "#0284C7", "bg": "#E0F2FE", "border": "#0369A1", "text": "#075985"},
    {"name": "Pink Coral", "fill": "#DB2777", "bg": "#FCE7F3", "border": "#BE185D", "text": "#9D174D"},
    {"name": "Teal Gelap", "fill": "#0D9488", "bg": "#CCFBF1", "border": "#0F766E", "text": "#115E59"},
    {"name": "Kuning Emas", "fill": "#CA8A04", "bg": "#FEF9C3", "border": "#A16207", "text": "#854D0E"},
    {"name": "Indigo Gelap", "fill": "#4F46E5", "bg": "#E0E7FF", "border": "#4338CA", "text": "#3730A3"},
]

UNCOLORED_STYLE: dict[str, str] = {
    "name": "Belum Dijadwalkan",
    "fill": "#E2E8F0",
    "bg": "#F1F5F9",
    "border": "#94A3B8",
    "text": "#475569",
}

DEFAULT_DAYS: list[str] = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat"]
DEFAULT_SESSIONS: list[str] = ["08.00–10.00", "10.30–12.30", "13.30–15.30"]


def get_color_style(color_idx: int | None) -> dict[str, str]:
    """Ambil definisi warna konsisten berdasarkan indeks warna/slot."""
    if color_idx is None or color_idx < 0:
        return UNCOLORED_STYLE
    return COLOR_PALETTE[color_idx % len(COLOR_PALETTE)]


def hex_to_rgba(hex_color: str, alpha: float = 0.45) -> str:
    """Konversi warna '#RRGGBB' menjadi string CSS 'rgba(r, g, b, a)' yang aman di semua renderer."""
    clean = hex_color.lstrip("#")
    if len(clean) != 6:
        return f"rgba(241, 245, 249, {alpha})"
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


def get_slot_info(
    color_idx: int,
    days: list[str] | None = None,
    sessions: list[str] | None = None,
) -> dict[str, Any]:
    """Konversi indeks warna (0-based) menjadi informasi Hari, Sesi, dan Label Slot."""
    active_days = list(dict.fromkeys(d.strip() for d in (days or DEFAULT_DAYS) if d.strip())) or DEFAULT_DAYS
    active_sessions = [s.strip() for s in (sessions or DEFAULT_SESSIONS) if s.strip()] or DEFAULT_SESSIONS

    sessions_per_day = len(active_sessions)
    total_defined = len(active_days) * sessions_per_day

    day_idx = color_idx // sessions_per_day
    sess_idx = color_idx % sessions_per_day
    session_time = active_sessions[sess_idx]

    if color_idx < total_defined:
        day_name = active_days[day_idx]
        label = f"{day_name} · Sesi {sess_idx + 1} ({session_time})"
        short_label = f"{day_name} S{sess_idx + 1}"
        is_overflow = False
    else:
        day_num = day_idx + 1
        sess_num = sess_idx + 1
        day_name = f"Hari ke-{day_num}"
        label = f"Hari ke-{day_num} Sesi {sess_num} ({session_time})"
        short_label = f"Hari ke-{day_num} S{sess_num}"
        is_overflow = True

    return {
        "slot_index": color_idx,
        "slot_number": color_idx + 1,
        "day_index": day_idx,
        "session_index": sess_idx,
        "day": day_name,
        "session": f"Sesi {sess_idx + 1} ({session_time})",
        "session_time": session_time,
        "label": label,
        "short_label": short_label,
        "is_overflow": is_overflow,
        "color": get_color_style(color_idx),
    }


def get_slot_label(
    color_idx: int,
    days: list[str] | None = None,
    sessions: list[str] | None = None,
) -> str:
    """Kembalikan label teks siap baca untuk indeks slot waktu."""
    return get_slot_info(color_idx, days=days, sessions=sessions)["label"]


# ---------------------------------------------------------------------------
# 4 Dataset Preset Realistis — Kurikulum 2023–2028 S1 Sains Data ITS (FSAD)
# Sumber: https://www.its.ac.id/statistika/akademik/program-studi/s1-sains-data/kurikulum-2023-2028/
# ---------------------------------------------------------------------------

PRESETS: dict[str, dict[str, Any]] = {
    "eas_kecil": {
        "id": "eas_kecil",
        "title": "Ujian EAS Sem. 3 Sains Data ITS — Kecil (6 MK)",
        "short_title": "EAS Sem. 3 Sains Data (6 MK)",
        "description": (
            "6 mata kuliah resmi Semester 3 Kurikulum 2023–2028 S1 Sains Data ITS "
            "(SD234301–SD234306). Ideal untuk demo cepat pewarnaan graf langkah demi langkah."
        ),
        "category_label": "Mata Kuliah",
        "items": [
            {
                "name": "Matematika Diskrit",
                "category": "Sem 3 · SD234301 (3 SKS)",
                "conflicts": [
                    "Pengantar Struktur Data dan Algoritma",
                    "Data Warehouse",
                    "Teori Statistika II",
                ],
            },
            {
                "name": "Pengantar Struktur Data dan Algoritma",
                "category": "Sem 3 · SD234305 (3 SKS)",
                "conflicts": [
                    "Matematika Diskrit",
                    "Data Warehouse",
                    "Teknik Sampling dan Data Wrangling",
                ],
            },
            {
                "name": "Data Warehouse",
                "category": "Sem 3 · SD234303 (4 SKS)",
                "conflicts": [
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                    "Pemodelan Statistika",
                ],
            },
            {
                "name": "Teori Statistika II",
                "category": "Sem 3 · SD234302 (3 SKS)",
                "conflicts": [
                    "Matematika Diskrit",
                    "Pemodelan Statistika",
                    "Teknik Sampling dan Data Wrangling",
                ],
            },
            {
                "name": "Pemodelan Statistika",
                "category": "Sem 3 · SD234306 (4 SKS)",
                "conflicts": [
                    "Data Warehouse",
                    "Teori Statistika II",
                ],
            },
            {
                "name": "Teknik Sampling dan Data Wrangling",
                "category": "Sem 3 · SD234304 (4 SKS)",
                "conflicts": [
                    "Pengantar Struktur Data dan Algoritma",
                    "Teori Statistika II",
                ],
            },
        ],
    },
    "eas_sedang": {
        "id": "eas_sedang",
        "title": "Ujian EAS Sem. 3 & 5 Sains Data ITS — Sedang (12 MK)",
        "short_title": "EAS Sem. 3 & 5 Sains Data (12 MK)",
        "description": (
            "12 mata kuliah resmi Semester 3 (6 MK) & Semester 5 (6 MK) Kurikulum 2023–2028 "
            "S1 Sains Data ITS dengan konflik irisan mahasiswa lintas angkatan & dosen pengampu."
        ),
        "category_label": "Mata Kuliah",
        "items": [
            # 6 Mata Kuliah Semester 3 S1 Sains Data ITS
            {
                "name": "Matematika Diskrit",
                "category": "Sem 3 · SD234301 (3 SKS)",
                "conflicts": [
                    "Teori Statistika II",
                    "Pengantar Struktur Data dan Algoritma",
                    "Metode Optimasi Metaheuristik",
                ],
            },
            {
                "name": "Teori Statistika II",
                "category": "Sem 3 · SD234302 (3 SKS)",
                "conflicts": [
                    "Matematika Diskrit",
                    "Pemodelan Statistika",
                    "Teknik Sampling dan Data Wrangling",
                    "Supervised Machine Learning",
                ],
            },
            {
                "name": "Data Warehouse",
                "category": "Sem 3 · SD234303 (4 SKS)",
                "conflicts": [
                    "Pengantar Struktur Data dan Algoritma",
                    "Teknik Sampling dan Data Wrangling",
                    "Analisis Big Data",
                ],
            },
            {
                "name": "Teknik Sampling dan Data Wrangling",
                "category": "Sem 3 · SD234304 (4 SKS)",
                "conflicts": [
                    "Teori Statistika II",
                    "Data Warehouse",
                    "Pemodelan Statistika",
                    "Text Mining",
                ],
            },
            {
                "name": "Pengantar Struktur Data dan Algoritma",
                "category": "Sem 3 · SD234305 (3 SKS)",
                "conflicts": [
                    "Matematika Diskrit",
                    "Data Warehouse",
                    "Metode Optimasi Metaheuristik",
                    "Analisis Big Data",
                    "Pengolahan Citra dan Suara",
                ],
            },
            {
                "name": "Pemodelan Statistika",
                "category": "Sem 3 · SD234306 (4 SKS)",
                "conflicts": [
                    "Teori Statistika II",
                    "Teknik Sampling dan Data Wrangling",
                    "Supervised Machine Learning",
                    "Unsupervised Machine Learning",
                ],
            },
            # 6 Mata Kuliah Semester 5 S1 Sains Data ITS
            {
                "name": "Pengolahan Citra dan Suara",
                "category": "Sem 5 · SD234501 (4 SKS)",
                "conflicts": [
                    "Pengantar Struktur Data dan Algoritma",
                    "Supervised Machine Learning",
                    "Unsupervised Machine Learning",
                ],
            },
            {
                "name": "Unsupervised Machine Learning",
                "category": "Sem 5 · SD234502 (3 SKS)",
                "conflicts": [
                    "Pemodelan Statistika",
                    "Pengolahan Citra dan Suara",
                    "Supervised Machine Learning",
                    "Text Mining",
                ],
            },
            {
                "name": "Metode Optimasi Metaheuristik",
                "category": "Sem 5 · SD234503 (3 SKS)",
                "conflicts": [
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                    "Analisis Big Data",
                ],
            },
            {
                "name": "Supervised Machine Learning",
                "category": "Sem 5 · SD234504 (3 SKS)",
                "conflicts": [
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                    "Pengolahan Citra dan Suara",
                    "Unsupervised Machine Learning",
                    "Text Mining",
                ],
            },
            {
                "name": "Analisis Big Data",
                "category": "Sem 5 · SD234505 (4 SKS)",
                "conflicts": [
                    "Data Warehouse",
                    "Pengantar Struktur Data dan Algoritma",
                    "Metode Optimasi Metaheuristik",
                    "Text Mining",
                ],
            },
            {
                "name": "Text Mining",
                "category": "Sem 5 · SD234506 (3 SKS)",
                "conflicts": [
                    "Teknik Sampling dan Data Wrangling",
                    "Unsupervised Machine Learning",
                    "Supervised Machine Learning",
                    "Analisis Big Data",
                ],
            },
        ],
    },
    "eas_padat": {
        "id": "eas_padat",
        "title": "Ujian EAS Gasal Sains Data ITS — Padat (16 MK)",
        "short_title": "EAS Padat Sains Data (16 MK)",
        "description": (
            "16 mata kuliah Semester Gasal (Sem. 1, 3, & 5) Kurikulum 2023–2028 S1 Sains Data ITS "
            "dengan tingkat konflik tinggi. Dirancang agar Basic Greedy membutuhkan 7 slot, "
            "sedangkan Welsh-Powell & DSatur hanya membutuhkan 4 slot."
        ),
        "category_label": "Mata Kuliah",
        # Struktur 4-colorable (4 kelas warna sejati: C0, C1, C2, C3 masing-masing 4 MK):
        # C0: [Pengantar Sains Data, Metode Optimasi Metaheuristik, Data Warehouse, Matematika Diskrit]
        # C1: [Kalkulus 1, Pengolahan Citra dan Suara, Teknik Sampling dan Data Wrangling, Pengantar Struktur Data dan Algoritma]
        # C2: [Aljabar Linier, Unsupervised Machine Learning, Text Mining, Teori Statistika II]
        # C3: [Statistika Dasar, Supervised Machine Learning, Analisis Big Data, Pemodelan Statistika]
        #
        # 4 MK inti Semester 3 berderajat tertinggi ditempatkan di akhir urutan input sehingga:
        # - Basic Greedy terjebak memilih warna sub-optimal (7 slot)
        # - Welsh-Powell & DSatur memprioritaskan MK inti berderajat tinggi terlebih dahulu (4 slot)
        "items": [
            # Pasangan crown 1 (C0, C1)
            {
                "name": "Pengantar Sains Data",
                "category": "Sem 1 · SD234104 (2 SKS)",
                "conflicts": [
                    "Pengolahan Citra dan Suara",
                    "Teknik Sampling dan Data Wrangling",
                    "Pengantar Struktur Data dan Algoritma",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            {
                "name": "Kalkulus 1",
                "category": "Sem 1 · SM234101 (3 SKS)",
                "conflicts": [
                    "Metode Optimasi Metaheuristik",
                    "Data Warehouse",
                    "Matematika Diskrit",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            # Pasangan crown 2 (C0, C1)
            {
                "name": "Metode Optimasi Metaheuristik",
                "category": "Sem 5 · SD234503 (3 SKS)",
                "conflicts": [
                    "Kalkulus 1",
                    "Teknik Sampling dan Data Wrangling",
                    "Pengantar Struktur Data dan Algoritma",
                    "Text Mining",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            {
                "name": "Pengolahan Citra dan Suara",
                "category": "Sem 5 · SD234501 (4 SKS)",
                "conflicts": [
                    "Pengantar Sains Data",
                    "Data Warehouse",
                    "Matematika Diskrit",
                    "Analisis Big Data",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            # Pasangan crown 3 (C0, C1)
            {
                "name": "Data Warehouse",
                "category": "Sem 3 · SD234303 (4 SKS)",
                "conflicts": [
                    "Kalkulus 1",
                    "Pengolahan Citra dan Suara",
                    "Pengantar Struktur Data dan Algoritma",
                    "Unsupervised Machine Learning",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            {
                "name": "Teknik Sampling dan Data Wrangling",
                "category": "Sem 3 · SD234304 (4 SKS)",
                "conflicts": [
                    "Pengantar Sains Data",
                    "Metode Optimasi Metaheuristik",
                    "Matematika Diskrit",
                    "Supervised Machine Learning",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            # Pasangan crown 4 (C2, C3)
            {
                "name": "Aljabar Linier",
                "category": "Sem 1 · SD234101 (3 SKS)",
                "conflicts": [
                    "Supervised Machine Learning",
                    "Analisis Big Data",
                    "Pemodelan Statistika",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                ],
            },
            {
                "name": "Statistika Dasar",
                "category": "Sem 1 · SD234102 (3 SKS)",
                "conflicts": [
                    "Unsupervised Machine Learning",
                    "Text Mining",
                    "Teori Statistika II",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                ],
            },
            # Pasangan crown 5 (C2, C3)
            {
                "name": "Unsupervised Machine Learning",
                "category": "Sem 5 · SD234502 (3 SKS)",
                "conflicts": [
                    "Statistika Dasar",
                    "Analisis Big Data",
                    "Pemodelan Statistika",
                    "Data Warehouse",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                ],
            },
            {
                "name": "Supervised Machine Learning",
                "category": "Sem 5 · SD234504 (3 SKS)",
                "conflicts": [
                    "Aljabar Linier",
                    "Text Mining",
                    "Teori Statistika II",
                    "Teknik Sampling dan Data Wrangling",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                ],
            },
            # Pasangan crown 6 (C2, C3)
            {
                "name": "Text Mining",
                "category": "Sem 5 · SD234506 (3 SKS)",
                "conflicts": [
                    "Statistika Dasar",
                    "Supervised Machine Learning",
                    "Pemodelan Statistika",
                    "Metode Optimasi Metaheuristik",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                ],
            },
            {
                "name": "Analisis Big Data",
                "category": "Sem 5 · SD234505 (4 SKS)",
                "conflicts": [
                    "Aljabar Linier",
                    "Unsupervised Machine Learning",
                    "Teori Statistika II",
                    "Pengolahan Citra dan Suara",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                ],
            },
            # 4 MK Inti Semester 3 Berderajat Tinggi (ditempatkan di akhir urutan input!)
            {
                "name": "Matematika Diskrit",
                "category": "Sem 3 · SD234301 (3 SKS)",
                "conflicts": [
                    "Kalkulus 1",
                    "Pengolahan Citra dan Suara",
                    "Teknik Sampling dan Data Wrangling",
                    "Pengantar Struktur Data dan Algoritma",
                    "Aljabar Linier",
                    "Statistika Dasar",
                    "Unsupervised Machine Learning",
                    "Supervised Machine Learning",
                    "Text Mining",
                    "Analisis Big Data",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            {
                "name": "Pengantar Struktur Data dan Algoritma",
                "category": "Sem 3 · SD234305 (3 SKS)",
                "conflicts": [
                    "Pengantar Sains Data",
                    "Metode Optimasi Metaheuristik",
                    "Data Warehouse",
                    "Matematika Diskrit",
                    "Aljabar Linier",
                    "Statistika Dasar",
                    "Unsupervised Machine Learning",
                    "Supervised Machine Learning",
                    "Text Mining",
                    "Analisis Big Data",
                    "Teori Statistika II",
                    "Pemodelan Statistika",
                ],
            },
            {
                "name": "Teori Statistika II",
                "category": "Sem 3 · SD234302 (3 SKS)",
                "conflicts": [
                    "Pengantar Sains Data",
                    "Kalkulus 1",
                    "Metode Optimasi Metaheuristik",
                    "Pengolahan Citra dan Suara",
                    "Data Warehouse",
                    "Teknik Sampling dan Data Wrangling",
                    "Statistika Dasar",
                    "Supervised Machine Learning",
                    "Analisis Big Data",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                    "Pemodelan Statistika",
                ],
            },
            {
                "name": "Pemodelan Statistika",
                "category": "Sem 3 · SD234306 (4 SKS)",
                "conflicts": [
                    "Pengantar Sains Data",
                    "Kalkulus 1",
                    "Metode Optimasi Metaheuristik",
                    "Pengolahan Citra dan Suara",
                    "Data Warehouse",
                    "Teknik Sampling dan Data Wrangling",
                    "Aljabar Linier",
                    "Unsupervised Machine Learning",
                    "Text Mining",
                    "Matematika Diskrit",
                    "Pengantar Struktur Data dan Algoritma",
                    "Teori Statistika II",
                ],
            },
        ],
    },
    "rapat_lab": {
        "id": "rapat_lab",
        "title": "Jadwal Ruang Rapat / Shift Lab Sains Data (10 Sesi)",
        "short_title": "Rapat & Shift Lab (10 Sesi)",
        "description": (
            "Studi kasus non-ujian untuk menjadwalkan 10 sesi rapat departemen dan shift laboratorium "
            "Sains Data ITS dengan konflik ruangan, perangkat komputasi, dan penanggung jawab (PIC)."
        ),
        "category_label": "Sesi / Rapat",
        "items": [
            {
                "name": "Rapat Prodi Sains Data",
                "category": "Manajemen",
                "conflicts": ["Rapat Kurikulum OBE", "Audit Mutu Internal", "Review Capstone Data"],
            },
            {
                "name": "Rapat Kurikulum OBE",
                "category": "Manajemen",
                "conflicts": ["Rapat Prodi Sains Data", "Koordinasi Asisten Lab", "Review Capstone Data"],
            },
            {
                "name": "Shift Lab Komputasi Statistika",
                "category": "Laboratorium",
                "conflicts": ["Workshop Cloud & Big Data", "Asistensi Data Wrangling", "Koordinasi Asisten Lab"],
            },
            {
                "name": "Shift Lab Data Warehouse",
                "category": "Laboratorium",
                "conflicts": ["Praktikum Machine Learning", "Koordinasi Asisten Lab", "Review Capstone Data"],
            },
            {
                "name": "Praktikum Machine Learning",
                "category": "Laboratorium",
                "conflicts": ["Shift Lab Data Warehouse", "Workshop Cloud & Big Data", "Review Capstone Data"],
            },
            {
                "name": "Asistensi Data Wrangling",
                "category": "Laboratorium",
                "conflicts": ["Shift Lab Komputasi Statistika", "Audit Mutu Internal", "Workshop Cloud & Big Data"],
            },
            {
                "name": "Workshop Cloud & Big Data",
                "category": "Workshop",
                "conflicts": [
                    "Shift Lab Komputasi Statistika",
                    "Praktikum Machine Learning",
                    "Asistensi Data Wrangling",
                ],
            },
            {
                "name": "Review Capstone Data",
                "category": "Akademik",
                "conflicts": [
                    "Rapat Prodi Sains Data",
                    "Rapat Kurikulum OBE",
                    "Shift Lab Data Warehouse",
                    "Praktikum Machine Learning",
                ],
            },
            {
                "name": "Audit Mutu Internal",
                "category": "Manajemen",
                "conflicts": ["Rapat Prodi Sains Data", "Asistensi Data Wrangling"],
            },
            {
                "name": "Koordinasi Asisten Lab",
                "category": "Operasional",
                "conflicts": [
                    "Rapat Kurikulum OBE",
                    "Shift Lab Komputasi Statistika",
                    "Shift Lab Data Warehouse",
                ],
            },
        ],
    },
}


def get_preset_items(preset_id: str) -> list[dict[str, Any]]:
    """Kembalikan salinan mendalam daftar item dari preset yang dipilih."""
    if preset_id not in PRESETS:
        raise KeyError(f"Preset '{preset_id}' tidak ditemukan.")
    return deepcopy(PRESETS[preset_id]["items"])


def generate_csv_template() -> str:
    """Hasilkan template CSV sederhana berisi 6 MK Semester 3 S1 Sains Data ITS."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Item", "Kategori_Opsional", "Konflik"])
    sample_rows = [
        (
            "Matematika Diskrit",
            "Sem 3 · SD234301 (3 SKS)",
            "Pengantar Struktur Data dan Algoritma;Data Warehouse;Teori Statistika II",
        ),
        (
            "Pengantar Struktur Data dan Algoritma",
            "Sem 3 · SD234305 (3 SKS)",
            "Matematika Diskrit;Data Warehouse;Teknik Sampling dan Data Wrangling",
        ),
        (
            "Data Warehouse",
            "Sem 3 · SD234303 (4 SKS)",
            "Matematika Diskrit;Pengantar Struktur Data dan Algoritma;Pemodelan Statistika",
        ),
        (
            "Teori Statistika II",
            "Sem 3 · SD234302 (3 SKS)",
            "Matematika Diskrit;Pemodelan Statistika;Teknik Sampling dan Data Wrangling",
        ),
        (
            "Pemodelan Statistika",
            "Sem 3 · SD234306 (4 SKS)",
            "Data Warehouse;Teori Statistika II",
        ),
        (
            "Teknik Sampling dan Data Wrangling",
            "Sem 3 · SD234304 (4 SKS)",
            "Pengantar Struktur Data dan Algoritma;Teori Statistika II",
        ),
    ]
    writer.writerows(sample_rows)
    return output.getvalue()


def parse_uploaded_csv(file_content: bytes | str) -> tuple[list[dict[str, Any]] | None, str | None, list[str]]:
    """
    Parse CSV yang diunggah pengguna menjadi format daftar item.

    Mengembalikan tuple (items, error_message, warnings).
    Format kolom yang diharapkan: Item, Kategori_Opsional (opsional), Konflik (dipisahkan ';').
    Mendukung juga CSV yang disimpan oleh Excel lokal Indonesia (delimiter ';') tanpa kehilangan daftar konflik.
    """
    warnings: list[str] = []
    try:
        if isinstance(file_content, bytes):
            text = file_content.decode("utf-8-sig")
        else:
            text = file_content
    except UnicodeDecodeError:
        try:
            text = file_content.decode("latin-1")  # type: ignore[union-attr]
        except Exception:
            return None, "File CSV tidak dapat dibaca. Pastikan encoding file adalah UTF-8.", warnings

    text = text.strip()
    if not text:
        return None, "File CSV kosong. Silakan unggah file CSV yang berisi minimal 1 kegiatan.", warnings

    # Deteksi delimiter koma vs titik-koma pada header
    first_line = text.splitlines()[0]
    delimiter = "," if first_line.count(",") >= first_line.count(";") else ";"
    if delimiter == ";" and "," not in first_line:
        warnings.append(
            "Delimiter CSV terdeteksi sebagai titik koma (;) — format Excel lokal Indonesia. "
            "Kolom konflik ekstra otomatis digabungkan kembali dengan aman."
        )

    try:
        reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    except csv.Error as exc:
        return None, f"Format CSV tidak valid: {exc}", warnings

    if not reader.fieldnames:
        return None, "Header kolom CSV tidak ditemukan. Gunakan kolom: Item, Kategori_Opsional, Konflik.", warnings

    normalized_fields = {f.strip().lower(): f for f in reader.fieldnames if f is not None}

    item_col = (
        normalized_fields.get("item")
        or normalized_fields.get("nama")
        or normalized_fields.get("kegiatan")
        or normalized_fields.get("mata kuliah")
    )
    cat_col = (
        normalized_fields.get("kategori_opsional")
        or normalized_fields.get("kategori")
        or normalized_fields.get("category")
    )
    conflict_col = (
        normalized_fields.get("konflik")
        or normalized_fields.get("conflicts")
        or normalized_fields.get("bentrok")
    )

    if not item_col:
        return (
            None,
            "Kolom wajib 'Item' tidak ditemukan. Pastikan header CSV menggunakan format: "
            "`Item,Kategori_Opsional,Konflik` (unduh template CSV sebagai acuan).",
            warnings,
        )

    if not conflict_col:
        return (
            None,
            "Kolom wajib 'Konflik' tidak ditemukan. Pastikan header CSV menggunakan format: "
            "`Item,Kategori_Opsional,Konflik` (kolom Konflik boleh dikosongkan jika tidak ada konflik).",
            warnings,
        )

    items_map: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    for row_idx, row in enumerate(reader, start=2):
        raw_name = (row.get(item_col) or "").strip()
        if not raw_name:
            warnings.append(f"Baris {row_idx} dilewati karena kolom 'Item' kosong.")
            continue

        raw_cat = (row.get(cat_col) or "").strip() if cat_col else ""
        category = raw_cat or "Umum"

        raw_conflicts = (row.get(conflict_col) or "").strip()
        # Jika delimiter CSV adalah ';' (Excel ID) dan daftar konflik tidak diberi tanda kutip,
        # csv.DictReader menaruh potongan konflik berikutnya di kunci None -> gabungkan kembali!
        extra_overflow = row.get(None)
        if extra_overflow:
            overflow_joined = ";".join(str(x).strip() for x in extra_overflow if str(x).strip())
            if overflow_joined:
                raw_conflicts = f"{raw_conflicts};{overflow_joined}" if raw_conflicts else overflow_joined

        conflict_tokens = [
            tok.strip()
            for tok in raw_conflicts.replace("|", ";").split(";")
            if tok.strip() and tok.strip() != raw_name
        ]

        if raw_name in items_map:
            warnings.append(f"Kegiatan duplikat '{raw_name}' pada baris {row_idx} digabungkan konfliknya.")
            existing = set(items_map[raw_name]["conflicts"])
            for c in conflict_tokens:
                if c not in existing:
                    items_map[raw_name]["conflicts"].append(c)
                    existing.add(c)
        else:
            items_map[raw_name] = {
                "name": raw_name,
                "category": category,
                "conflicts": list(dict.fromkeys(conflict_tokens)),
            }
            order.append(raw_name)

    if not order:
        return None, "Tidak ada data kegiatan valid yang ditemukan di dalam file CSV.", warnings

    # Sinkronkan konflik dua arah dan tambahkan node yang direferensikan jika belum tercantum
    extra_nodes: list[str] = []
    for name in list(order):
        for target in items_map[name]["conflicts"]:
            if target not in items_map:
                items_map[target] = {
                    "name": target,
                    "category": "Tambahan",
                    "conflicts": [name],
                }
                order.append(target)
                extra_nodes.append(target)
            elif name not in items_map[target]["conflicts"]:
                items_map[target]["conflicts"].append(name)

    if extra_nodes:
        warnings.append(
            f"Kegiatan yang disebut di kolom Konflik ditambahkan otomatis sebagai vertex: "
            f"{', '.join(extra_nodes)}."
        )

    items = [items_map[name] for name in order]
    return items, None, warnings
