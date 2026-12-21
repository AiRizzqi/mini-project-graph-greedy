"""Unit test otomatis untuk algoritma Graph Coloring, kapasitas ruangan, preset, CSV, exporter, & visualizer."""

from __future__ import annotations

import io
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import openpyxl
import pytest

from src.algorithms import (
    basic_greedy_coloring,
    build_conflict_graph,
    compare_algorithms,
    dsatur_coloring,
    run_algorithm,
    verify_schedule,
    welsh_powell_coloring,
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
    get_preset_items,
    get_slot_label,
    parse_uploaded_csv,
)
from src.visualizer import (
    compute_deterministic_layout,
    create_comparison_chart,
    create_plotly_graph,
    create_pyvis_html,
)

ALGO_KEYS = ["basic_greedy", "welsh_powell", "dsatur"]
PRESET_IDS = list(PRESETS.keys())


@pytest.mark.parametrize("preset_id", PRESET_IDS)
@pytest.mark.parametrize("algo_key", ALGO_KEYS)
def test_algorithms_zero_conflicts_and_valid_steps_without_capacity(
    preset_id: str, algo_key: str
) -> None:
    """Pastikan ketiga algoritma menghasilkan 0 konflik dan trace log lengkap pada semua preset."""
    items = get_preset_items(preset_id)
    graph = build_conflict_graph(items)
    slot_fn = lambda c: get_slot_label(c, days=DEFAULT_DAYS, sessions=DEFAULT_SESSIONS)

    res = run_algorithm(graph, algo_key, max_per_slot=None, slot_label_fn=slot_fn)
    coloring = res["coloring"]
    steps = res["steps"]

    # Validasi konflik = 0
    check = verify_schedule(graph, coloring, max_per_slot=None)
    assert check["is_valid"] is True
    assert check["conflict_count"] == 0
    assert check["uncolored_nodes"] == []

    # Verifikasi eksplisit pada setiap edge
    for u, v in graph.edges():
        assert coloring[u] != coloring[v], f"Bentrok ditemukan antara {u} dan {v}"

    # Panjang steps harus sama dengan jumlah node
    assert len(steps) == graph.number_of_nodes()

    # Setiap langkah memiliki field wajib & snapshot akhir cocok dengan coloring
    for idx, step in enumerate(steps, start=1):
        assert step["step"] == idx
        assert step["current_node"] in graph
        assert isinstance(step["neighbors"], list)
        assert isinstance(step["forbidden_colors"], list)
        assert isinstance(step["assigned_color"], int)
        assert step["assigned_color"] >= 0
        assert isinstance(step["reason"], str) and len(step["reason"]) > 10
        assert len(step["coloring_snapshot"]) == idx

    assert steps[-1]["coloring_snapshot"] == coloring


@pytest.mark.parametrize("preset_id", PRESET_IDS)
@pytest.mark.parametrize("algo_key", ALGO_KEYS)
@pytest.mark.parametrize("max_per_slot", [1, 2, 3])
def test_algorithms_respect_room_capacity(
    preset_id: str, algo_key: str, max_per_slot: int
) -> None:
    """Jika batas kapasitas ruangan K aktif, tidak ada slot yang melebihi K kegiatan dan tetap 0 konflik."""
    graph = build_conflict_graph(get_preset_items(preset_id))
    res = run_algorithm(graph, algo_key, max_per_slot=max_per_slot)
    coloring = res["coloring"]

    check = verify_schedule(graph, coloring, max_per_slot=max_per_slot)
    assert check["is_valid"] is True
    assert check["conflict_count"] == 0
    assert check["capacity_violations"] == {}

    counts = Counter(coloring.values())
    for slot_idx, count in counts.items():
        assert count <= max_per_slot, f"Slot {slot_idx} melebihi kapasitas {max_per_slot}: {count}"

    assert len(res["steps"]) == graph.number_of_nodes()


def test_eas_padat_shows_advantage_of_welsh_powell_and_dsatur() -> None:
    """Pada preset Ujian EAS — Padat (16 MK), Welsh-Powell & DSatur harus lebih efisien dari Basic Greedy."""
    graph = build_conflict_graph(get_preset_items("eas_padat"))
    assert graph.number_of_nodes() == 16

    bg = basic_greedy_coloring(graph)
    wp = welsh_powell_coloring(graph)
    ds = dsatur_coloring(graph)

    bg_slots = bg["metrics"]["num_colors"]
    wp_slots = wp["metrics"]["num_colors"]
    ds_slots = ds["metrics"]["num_colors"]

    assert wp_slots < bg_slots, f"Harusnya Welsh-Powell ({wp_slots}) < Basic Greedy ({bg_slots})"
    assert ds_slots < bg_slots, f"Harusnya DSatur ({ds_slots}) < Basic Greedy ({bg_slots})"
    assert bg["metrics"]["conflict_count"] == 0
    assert wp["metrics"]["conflict_count"] == 0
    assert ds["metrics"]["conflict_count"] == 0


def test_compare_algorithms_metrics() -> None:
    """compare_algorithms mengembalikan 3 hasil dengan metrik efisiensi yang konsisten."""
    graph = build_conflict_graph(get_preset_items("eas_padat"))
    results = compare_algorithms(graph)
    assert len(results) == 3
    assert [r["algorithm_key"] for r in results] == ALGO_KEYS
    assert results[0]["metrics"]["slots_saved_vs_greedy"] == 0
    assert results[1]["metrics"]["slots_saved_vs_greedy"] > 0
    assert results[2]["metrics"]["slots_saved_vs_greedy"] > 0


def test_slot_overflow_label_format() -> None:
    """Jika indeks slot melebihi daftar Hari × Sesi, otomatis hasilkan label 'Hari ke-N Sesi M'."""
    # Default 5 hari × 3 sesi = 15 slot (indeks 0..14). Indeks 15 adalah Hari ke-6 Sesi 1.
    label_15 = get_slot_label(15, days=DEFAULT_DAYS, sessions=DEFAULT_SESSIONS)
    assert "Hari ke-6 Sesi 1" in label_15

    label_17 = get_slot_label(17, days=DEFAULT_DAYS, sessions=DEFAULT_SESSIONS)
    assert "Hari ke-6 Sesi 3" in label_17


def test_semester_3_sains_data_its_courses() -> None:
    """Pastikan preset eas_kecil memuat tepat 6 mata kuliah resmi Semester 3 S1 Sains Data ITS."""
    items = get_preset_items("eas_kecil")
    names = {it["name"] for it in items}
    expected = {
        "Matematika Diskrit",
        "Teori Statistika II",
        "Data Warehouse",
        "Teknik Sampling dan Data Wrangling",
        "Pengantar Struktur Data dan Algoritma",
        "Pemodelan Statistika",
    }
    assert names == expected


def test_csv_template_and_parser() -> None:
    """Template CSV dapat di-parse kembali dengan bersih dan error CSV salah ditangani ramah."""
    csv_text = generate_csv_template()
    items, err, _ = parse_uploaded_csv(csv_text)
    assert err is None
    assert items is not None and len(items) == 6

    # CSV format Excel lokal Indonesia (delimiter ';' dengan konflik dipisah ';' tanpa tanda kutip)
    excel_id_csv = (
        "Item;Kategori_Opsional;Konflik\n"
        "Matematika Diskrit;Sem 3;Data Warehouse;Teori Statistika II\n"
        "Data Warehouse;Sem 3;Matematika Diskrit\n"
        "Teori Statistika II;Sem 3;Matematika Diskrit\n"
    )
    items_id, err_id, warns_id = parse_uploaded_csv(excel_id_csv)
    assert err_id is None
    assert items_id is not None and len(items_id) == 3
    md_item = next(it for it in items_id if it["name"] == "Matematika Diskrit")
    assert set(md_item["conflicts"]) == {"Data Warehouse", "Teori Statistika II"}
    assert len(warns_id) >= 1

    # CSV kosong
    items_empty, err_empty, _ = parse_uploaded_csv("")
    assert items_empty is None
    assert err_empty is not None

    # CSV tanpa kolom Item/Konflik
    items_bad, err_bad, _ = parse_uploaded_csv("ColA,ColB\n1,2\n")
    assert items_bad is None
    assert err_bad is not None and "Item" in err_bad


def test_exporter_csv_and_excel_outputs() -> None:
    """Exporter CSV & Excel (.xlsx) menghasilkan bytes valid dan 2 worksheet terformat."""
    graph = build_conflict_graph(get_preset_items("eas_sedang"))
    res = dsatur_coloring(graph)
    df = build_schedule_dataframe(graph, res["coloring"], days=DEFAULT_DAYS, sessions=DEFAULT_SESSIONS)

    assert len(df) == graph.number_of_nodes()

    csv_bytes = export_to_csv_bytes(df)
    assert len(csv_bytes) > 50
    assert "Nama Kegiatan" in csv_bytes.decode("utf-8-sig")

    excel_bytes = export_to_excel_bytes(
        df=df,
        days=DEFAULT_DAYS,
        sessions=DEFAULT_SESSIONS,
        metadata={"algorithm": res["algorithm"], "dataset": "EAS Sedang", "num_colors": res["metrics"]["num_colors"]},
    )
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
    assert wb.sheetnames == ["Jadwal Terstruktur", "Grid Kalender"]
    ws = wb["Jadwal Terstruktur"]
    assert ws.cell(row=4, column=2).value == "Slot Ke-"
    # Pastikan baris data memiliki warna latar sel (fill_type == 'solid')
    assert ws.cell(row=5, column=2).fill.fill_type == "solid"


def test_visualizers_smoke() -> None:
    """Plotly Graph, PyVis HTML (dengan pos deterministik), dan Comparison Chart berjalan tanpa error."""
    graph = build_conflict_graph(get_preset_items("eas_kecil"))
    pos = compute_deterministic_layout(graph, seed=42)
    res = welsh_powell_coloring(graph)

    step_mid = res["steps"][2]
    fig = create_plotly_graph(
        graph=graph,
        coloring_snapshot=step_mid["coloring_snapshot"],
        current_node=step_mid["current_node"],
        pos=pos,
        days=DEFAULT_DAYS,
        sessions=DEFAULT_SESSIONS,
    )
    assert len(fig.data) >= 3

    pyvis_html = create_pyvis_html(
        graph=graph,
        coloring_snapshot=step_mid["coloring_snapshot"],
        current_node=step_mid["current_node"],
        pos=pos,
        days=DEFAULT_DAYS,
        sessions=DEFAULT_SESSIONS,
    )
    assert "<html" in pyvis_html.lower() and "vis" in pyvis_html.lower()

    comp_fig = create_comparison_chart(compare_algorithms(graph))
    assert len(comp_fig.data) == 1
    assert "Warna Digunakan" in comp_fig.layout.yaxis.title.text


def test_duplicate_days_deduplicated_and_plotly_escapes_html() -> None:
    """Hari duplikat tidak menimpa slot dan label/tooltip Plotly aman dari karakter HTML."""
    slot_0 = get_slot_label(0, days=["Senin", "Senin"], sessions=["08.00"])
    slot_1 = get_slot_label(1, days=["Senin", "Senin"], sessions=["08.00"])
    assert slot_0.startswith("Senin")
    assert slot_1.startswith("Hari ke-2")

    graph = build_conflict_graph(
        [{"name": "<Script> & A", "category": "Cat <1>", "conflicts": []}]
    )
    fig = create_plotly_graph(graph=graph, coloring_snapshot={"<Script> & A": 0})
    node_trace = next(t for t in fig.data if getattr(t, "hovertext", None))
    assert "&lt;Script&gt; &amp; A" in node_trace.hovertext[0]
    assert "&lt;1&gt;" in node_trace.hovertext[0]


def test_streamlit_app_regressions() -> None:
    """Verifikasi alur UI Streamlit tidak crash (Auto-Play, reset jadwal, regex search, sync edit manual)."""
    from streamlit.testing.v1 import AppTest

    app_path = str(Path(__file__).resolve().parents[1] / "app.py")

    # 1. Auto-Play dari kondisi awal (sim_step == total_steps) & hentikan kembali
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()
    assert not at.exception
    btn_ap = [b for b in at.button if b.key == "btn_sim_autoplay"][0]
    btn_ap.click().run()
    assert not at.exception
    assert at.session_state["auto_play"] is True
    btn_ap = [b for b in at.button if b.key == "btn_sim_autoplay"][0]
    btn_ap.click().run()
    assert not at.exception
    assert at.session_state["auto_play"] is False

    # 2. Tombol Kembalikan Jadwal Default di sidebar
    btn_reset = [b for b in at.sidebar.button if b.key == "btn_reset_schedule_cfg"][0]
    btn_reset.click().run()
    assert not at.exception

    # 3. Pencarian dengan karakter khusus regex seperti '('
    search_in = [t for t in at.text_input if t.key == "schedule_search"][0]
    search_in.input("(3 SKS").run()
    assert not at.exception

    # 4. Sinkronisasi multiselect konflik di Edit Manual setelah menambah kegiatan baru
    at.sidebar.radio[0].set_value("Edit Manual").run()
    assert not at.exception
    [t for t in at.sidebar.text_input if t.key == "manual_new_name"][0].input("Komputasi Statistik").run()
    [m for m in at.sidebar.multiselect if m.key == "manual_new_conflicts"][0].select("Matematika Diskrit").run()
    [b for b in at.sidebar.button if b.key == "btn_add_manual"][0].click().run()
    assert not at.exception
    ms_edit = [m for m in at.sidebar.multiselect if (m.key or "").startswith("edit_confs_Matematika Diskrit_")][0]
    assert "Komputasi Statistik" in ms_edit.value


def test_streamlit_ui_navigation_and_bugfixes() -> None:
    """Verifikasi navigasi 4 halaman, penghentian Auto-Play via Prev/Reset, dan dataset kosong."""
    from streamlit.testing.v1 import AppTest

    app_path = str(Path(__file__).resolve().parents[1] / "app.py")
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()
    assert not at.exception

    # 1. Navigasi antar 4 halaman sidebar
    for nav_key, expected_page in [
        ("nav_schedule", "schedule"),
        ("nav_compare", "compare"),
        ("nav_guide", "guide"),
        ("nav_dashboard", "dashboard"),
    ]:
        btn = [b for b in at.sidebar.button if b.key == nav_key][0]
        btn.click().run()
        assert not at.exception
        assert at.session_state["active_page"] == expected_page

    # 2. Menghentikan Auto-Play lewat tombol Reset dan Prev
    [b for b in at.button if b.key == "btn_sim_autoplay"][0].click().run()
    assert not at.exception
    assert at.session_state["auto_play"] is True
    [b for b in at.button if b.key == "btn_sim_reset"][0].click().run()
    assert not at.exception
    assert at.session_state["auto_play"] is False
    assert at.session_state["sim_step"] == 0

    [b for b in at.button if b.key == "btn_sim_next"][0].click().run()
    assert not at.exception
    assert at.session_state["sim_step"] == 1
    [b for b in at.button if b.key == "btn_sim_autoplay"][0].click().run()
    assert not at.exception
    assert at.session_state["auto_play"] is True
    [b for b in at.button if b.key == "btn_sim_prev"][0].click().run()
    assert not at.exception
    assert at.session_state["auto_play"] is False
    assert at.session_state["sim_step"] == 0

    # 3. Dataset manual kosong (0 kegiatan) tidak crash di keempat halaman
    at.sidebar.radio[0].set_value("Edit Manual").run()
    at.session_state["manual_items"] = []
    at.run()
    assert not at.exception
    for nav_key in ["nav_schedule", "nav_compare", "nav_guide", "nav_dashboard"]:
        [b for b in at.sidebar.button if b.key == nav_key][0].click().run()
        assert not at.exception

    # 4. Minimize & expand sidebar mempertahankan state aktif dan aman di semua halaman
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()
    assert at.session_state["sidebar_minimized"] is False
    [b for b in at.sidebar.button if b.key == "btn_sidebar_toggle"][0].click().run()
    assert not at.exception
    assert at.session_state["sidebar_minimized"] is True
    assert at.session_state["active_preset_id"] == "eas_kecil"
    for nav_key in ["nav_schedule", "nav_compare", "nav_guide", "nav_dashboard"]:
        [b for b in at.sidebar.button if b.key == nav_key][0].click().run()
        assert not at.exception
        assert at.session_state["sidebar_minimized"] is True

    # Tombol pengaturan di mini-rail memperluas sidebar kembali
    [b for b in at.sidebar.button if b.key == "btn_sidebar_open_cfg"][0].click().run()
    assert not at.exception
    assert at.session_state["sidebar_minimized"] is False

    # 5. Toggle Grid Kalender <-> Tabel pada halaman Jadwal & Export
    [b for b in at.sidebar.button if b.key == "nav_schedule"][0].click().run()
    assert not at.exception
    sched_radio = [r for r in at.radio if r.key == "schedule_view_type"][0]
    sched_radio.set_value("Tabel").run()
    assert not at.exception
    sched_radio = [r for r in at.radio if r.key == "schedule_view_type"][0]
    sched_radio.set_value("Grid Kalender").run()
    assert not at.exception
