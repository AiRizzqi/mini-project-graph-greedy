"""Pembuat tabel jadwal terstruktur dan export ke CSV serta Excel (.xlsx) berwarna."""

from __future__ import annotations

import io
from typing import Any

import networkx as nx
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.presets import get_slot_info


def build_schedule_dataframe(
    graph: nx.Graph,
    coloring: dict[str, int],
    days: list[str] | None = None,
    sessions: list[str] | None = None,
) -> pd.DataFrame:
    """Susun DataFrame jadwal terstruktur yang rapi dan diurutkan per slot waktu."""
    rows: list[dict[str, Any]] = []
    for node in graph.nodes():
        if node not in coloring:
            continue
        color_idx = coloring[node]
        slot_info = get_slot_info(color_idx, days=days, sessions=sessions)
        neighbors = sorted(graph.neighbors(node))
        rows.append(
            {
                "_slot_idx": color_idx,
                "Slot Ke-": f"Slot {slot_info['slot_number']}",
                "Hari": slot_info["day"],
                "Sesi / Waktu": slot_info["session"],
                "Label Slot": slot_info["label"],
                "Nama Kegiatan": node,
                "Kategori": graph.nodes[node].get("category", "Umum"),
                "Konflik (Degree)": graph.degree(node),
                "Konflik Dengan": ", ".join(neighbors) if neighbors else "—",
            }
        )

    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(
            columns=[
                "No",
                "Slot Ke-",
                "Hari",
                "Sesi / Waktu",
                "Label Slot",
                "Nama Kegiatan",
                "Kategori",
                "Konflik (Degree)",
                "Konflik Dengan",
                "_slot_idx",
            ]
        )

    df = df.sort_values(by=["_slot_idx", "Nama Kegiatan"], ascending=[True, True]).reset_index(drop=True)
    df.insert(0, "No", range(1, len(df) + 1))
    return df


def export_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Export jadwal ke bytes CSV ber-encoding UTF-8 BOM agar terbuka rapi di Excel."""
    export_df = df.drop(columns=["_slot_idx"], errors="ignore")
    return export_df.to_csv(index=False).encode("utf-8-sig")


def _hex_to_openpyxl(hex_color: str) -> str:
    """Konversi '#RRGGBB' menjadi 'RRGGBB' untuk openpyxl."""
    return hex_color.lstrip("#").upper()


def _auto_fit_columns(ws, min_width: int = 10, max_width: int = 44) -> None:
    """Sesuaikan lebar tiap kolom worksheet secara otomatis berdasarkan panjang teks."""
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        longest = 0
        for cell in col_cells:
            if cell.row <= 2:
                continue  # abaikan baris judul merge
            val = "" if cell.value is None else str(cell.value)
            for line in val.splitlines():
                longest = max(longest, len(line))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, longest + 4))


def export_to_excel_bytes(
    df: pd.DataFrame,
    days: list[str] | None = None,
    sessions: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> bytes:
    """
    Export hasil penjadwalan ke file Excel (.xlsx) rapi dengan:
    - Sheet 1: Jadwal Terstruktur (header rapi, warna latar sel konsisten dengan Graph, auto-fit kolom).
    - Sheet 2: Grid Kalender (Hari × Sesi dengan warna latar per slot).
    """
    wb = Workbook()
    meta = metadata or {}

    thin_side = Side(style="thin", color="CBD5E1")
    header_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=Side(style="medium", color="4338CA"))
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # ------------------------------------------------------------------
    # Sheet 1: Jadwal Terstruktur
    # ------------------------------------------------------------------
    ws = wb.active
    ws.title = "Jadwal Terstruktur"
    ws.views.sheetView[0].showGridLines = True

    export_cols = [
        "No",
        "Slot Ke-",
        "Hari",
        "Sesi / Waktu",
        "Nama Kegiatan",
        "Kategori",
        "Konflik (Degree)",
        "Konflik Dengan",
    ]
    n_cols = len(export_cols)

    # Judul & Ringkasan
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_cols)
    title_cell = ws.cell(row=1, column=1, value="HASIL PENJADWALAN CERDAS — GRAPH COLORING (GREEDY)")
    title_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(fill_type="solid", start_color="4338CA", end_color="4338CA")
    title_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    algo_name = meta.get("algorithm", "Graph Greedy")
    dataset_name = meta.get("dataset", "Dataset Jadwal")
    total_slots = meta.get("num_colors", int(df["_slot_idx"].nunique()) if "_slot_idx" in df.columns and not df.empty else 0)
    conflict_count = meta.get("conflict_count", 0)
    cap_info = f"Maks {meta['max_per_slot']} kegiatan/slot" if meta.get("max_per_slot") else "Tanpa batas ruangan"

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n_cols)
    sub_cell = ws.cell(
        row=2,
        column=1,
        value=f"Dataset: {dataset_name}  |  Algoritma: {algo_name}  |  Total Slot: {total_slots}  |  Bentrok: {conflict_count}  |  Kapasitas: {cap_info}",
    )
    sub_cell.font = Font(name="Calibri", size=10, italic=True, color="1E293B")
    sub_cell.fill = PatternFill(fill_type="solid", start_color="EEECFE", end_color="EEECFE")
    sub_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 22

    # Baris Header Tabel (Row 4)
    header_row = 4
    header_fill = PatternFill(fill_type="solid", start_color="5243F0", end_color="5243F0")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

    for col_idx, col_name in enumerate(export_cols, start=1):
        c = ws.cell(row=header_row, column=col_idx, value=col_name)
        c.fill = header_fill
        c.font = header_font
        c.border = header_border
        c.alignment = Alignment(horizontal="center" if col_idx in (1, 2, 7) else "left", vertical="center")
    ws.row_dimensions[header_row].height = 24

    # Baris Data dengan Warna Konsisten per Slot
    for row_offset, (_, row) in enumerate(df.iterrows(), start=1):
        excel_row = header_row + row_offset
        slot_idx = int(row.get("_slot_idx", 0))
        slot_info = get_slot_info(slot_idx, days=days, sessions=sessions)
        color_style = slot_info["color"]

        badge_fill = PatternFill(
            fill_type="solid",
            start_color=_hex_to_openpyxl(color_style["fill"]),
            end_color=_hex_to_openpyxl(color_style["fill"]),
        )
        soft_fill = PatternFill(
            fill_type="solid",
            start_color=_hex_to_openpyxl(color_style["bg"]),
            end_color=_hex_to_openpyxl(color_style["bg"]),
        )
        accent_font = Font(name="Calibri", size=10, bold=True, color=_hex_to_openpyxl(color_style["text"]))
        badge_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        body_font = Font(name="Calibri", size=10, color="0F172A")

        values = [row[col] for col in export_cols]
        for col_idx, val in enumerate(values, start=1):
            c = ws.cell(row=excel_row, column=col_idx, value=val)
            c.border = cell_border
            if col_idx == 2:  # Kolom "Slot Ke-" menggunakan warna solid persis seperti node graph
                c.fill = badge_fill
                c.font = badge_font
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_idx in (3, 4):  # Hari & Sesi menggunakan warna soft matching
                c.fill = soft_fill
                c.font = accent_font
                c.alignment = Alignment(horizontal="left", vertical="center")
            else:
                c.fill = soft_fill
                c.font = body_font
                horiz = "center" if col_idx in (1, 7) else "left"
                c.alignment = Alignment(horizontal=horiz, vertical="center", wrap_text=(col_idx == 8))
        ws.row_dimensions[excel_row].height = 22

    ws.freeze_panes = "A5"
    _auto_fit_columns(ws)

    # ------------------------------------------------------------------
    # Sheet 2: Grid Kalender (Hari × Sesi)
    # ------------------------------------------------------------------
    ws_cal = wb.create_sheet(title="Grid Kalender")
    ws_cal.views.sheetView[0].showGridLines = True

    if not df.empty and "_slot_idx" in df.columns:
        max_slot = int(df["_slot_idx"].max())
        slot_infos = [get_slot_info(i, days=days, sessions=sessions) for i in range(max_slot + 1)]
        day_order = list(dict.fromkeys(info["day"] for info in slot_infos))
        session_order = list(dict.fromkeys(info["session"] for info in slot_infos))

        cal_cols = 1 + len(day_order)
        ws_cal.merge_cells(start_row=1, start_column=1, end_row=1, end_column=cal_cols)
        cal_title = ws_cal.cell(row=1, column=1, value="GRID KALENDER JADWAL (HARI × SESI)")
        cal_title.font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
        cal_title.fill = PatternFill(fill_type="solid", start_color="4338CA", end_color="4338CA")
        cal_title.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_cal.row_dimensions[1].height = 28

        # Header kolom hari
        hdr_row = 3
        first_hdr = ws_cal.cell(row=hdr_row, column=1, value="Sesi / Waktu")
        first_hdr.fill = header_fill
        first_hdr.font = header_font
        first_hdr.border = header_border
        first_hdr.alignment = Alignment(horizontal="center", vertical="center")

        for d_idx, day_name in enumerate(day_order, start=2):
            hc = ws_cal.cell(row=hdr_row, column=d_idx, value=day_name)
            hc.fill = header_fill
            hc.font = header_font
            hc.border = header_border
            hc.alignment = Alignment(horizontal="center", vertical="center")
        ws_cal.row_dimensions[hdr_row].height = 24

        # Petakan (day, session) -> (slot_idx, [items])
        grid_map: dict[tuple[str, str], tuple[int, list[str]]] = {}
        for _, row in df.iterrows():
            key = (str(row["Hari"]), str(row["Sesi / Waktu"]))
            s_idx = int(row["_slot_idx"])
            item_line = f"• {row['Nama Kegiatan']} ({row['Kategori']})"
            if key not in grid_map:
                grid_map[key] = (s_idx, [item_line])
            else:
                grid_map[key][1].append(item_line)

        for s_offset, sess_label in enumerate(session_order, start=1):
            r_num = hdr_row + s_offset
            sc = ws_cal.cell(row=r_num, column=1, value=sess_label)
            sc.font = Font(name="Calibri", size=10, bold=True, color="1E293B")
            sc.fill = PatternFill(fill_type="solid", start_color="F1F5F9", end_color="F1F5F9")
            sc.border = cell_border
            sc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

            max_lines = 1
            for d_idx, day_name in enumerate(day_order, start=2):
                cell = ws_cal.cell(row=r_num, column=d_idx)
                cell.border = cell_border
                if (day_name, sess_label) in grid_map:
                    slot_idx, lines = grid_map[(day_name, sess_label)]
                    c_style = get_slot_info(slot_idx, days=days, sessions=sessions)["color"]
                    header_tag = f"[Slot {slot_idx + 1}]"
                    cell.value = header_tag + "\n" + "\n".join(lines)
                    cell.fill = PatternFill(
                        fill_type="solid",
                        start_color=_hex_to_openpyxl(c_style["bg"]),
                        end_color=_hex_to_openpyxl(c_style["bg"]),
                    )
                    cell.font = Font(name="Calibri", size=10, color=_hex_to_openpyxl(c_style["text"]))
                    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                    max_lines = max(max_lines, len(lines) + 1)
                else:
                    cell.value = "—"
                    cell.font = Font(name="Calibri", size=10, color="94A3B8")
                    cell.alignment = Alignment(horizontal="center", vertical="center")
            ws_cal.row_dimensions[r_num].height = max(32, max_lines * 18)

        ws_cal.freeze_panes = "B4"
        ws_cal.column_dimensions["A"].width = 22
        for d_idx in range(2, cal_cols + 1):
            ws_cal.column_dimensions[get_column_letter(d_idx)].width = 30

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
