"""Visualisasi Conflict Graph interaktif (Plotly & PyVis) serta grafik perbandingan algoritma."""

from __future__ import annotations

import html
import json
import math
import textwrap
from typing import Any

import networkx as nx
import plotly.graph_objects as go
from pyvis.network import Network

from src.presets import UNCOLORED_STYLE, get_slot_info


def compute_deterministic_layout(
    graph: nx.Graph,
    seed: int = 42,
) -> dict[str, tuple[float, float]]:
    """
    Hitung koordinat node secara deterministik menggunakan nx.spring_layout(G, seed=42)
    dengan sedikit pelebaran jarak minimum agar label node pada graf padat tetap terbaca rapi.
    """
    n_nodes = graph.number_of_nodes()
    if n_nodes == 0:
        return {}
    if n_nodes == 1:
        only_node = next(iter(graph.nodes()))
        return {only_node: (0.0, 0.0)}

    spacing = 1.65 / (n_nodes ** 0.32)
    raw_pos = nx.spring_layout(graph, seed=seed, k=spacing, iterations=180)
    coords = {node: [float(xy[0]), float(xy[1])] for node, xy in raw_pos.items()}

    # Repulsi ringan pasca-layout agar dua node & label teksnya tidak bertumpuk pada graf padat
    nodes = list(coords.keys())
    min_dist = 0.34 if n_nodes >= 12 else 0.28
    for _ in range(35):
        moved = False
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                u, v = nodes[i], nodes[j]
                dx = coords[u][0] - coords[v][0]
                dy = coords[u][1] - coords[v][1]
                dist = math.hypot(dx, dy)
                if dist < min_dist:
                    if dist < 1e-6:
                        dx, dy, dist = 0.01, 0.01, math.hypot(0.01, 0.01)
                    push = (min_dist - dist) * 0.35
                    ux, uy = dx / dist, dy / dist
                    coords[u][0] += ux * push
                    coords[u][1] += uy * push
                    coords[v][0] -= ux * push
                    coords[v][1] -= uy * push
                    moved = True
        if not moved:
            break

    return {node: (xy[0], xy[1]) for node, xy in coords.items()}


def _wrap_node_label(name: str, width: int = 15) -> str:
    """Bungkus label panjang menjadi maksimal 2 baris agar rapi di kanvas graf."""
    wrapped = textwrap.wrap(name, width=width)
    if len(wrapped) <= 2:
        return "<br>".join(html.escape(line) for line in wrapped)
    return f"{html.escape(wrapped[0])}<br>{html.escape(wrapped[1][: max(1, width - 1)])}…"


def create_plotly_graph(
    graph: nx.Graph,
    coloring_snapshot: dict[str, int],
    current_node: str | None = None,
    pos: dict[str, tuple[float, float]] | None = None,
    days: list[str] | None = None,
    sessions: list[str] | None = None,
    height: int = 560,
) -> go.Figure:
    """Bangun visualisasi Conflict Graph interaktif berbasis Plotly dengan angka slot di dalam node."""
    if graph.number_of_nodes() == 0:
        fig = go.Figure()
        fig.add_annotation(
            text="Belum ada kegiatan pada graf. Tambahkan kegiatan dari sidebar.",
            showarrow=False,
            font=dict(size=14, color="#64748B"),
        )
        fig.update_layout(
            height=height,
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FAFBFD",
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
        )
        return fig

    layout_pos = pos if pos is not None else compute_deterministic_layout(graph, seed=42)

    colored_neighbors_of_current: set[str] = set()
    if current_node and current_node in graph:
        for nb in graph.neighbors(current_node):
            if nb in coloring_snapshot and nb != current_node:
                colored_neighbors_of_current.add(nb)

    normal_edge_x: list[float | None] = []
    normal_edge_y: list[float | None] = []
    pending_edge_x: list[float | None] = []
    pending_edge_y: list[float | None] = []
    conflict_edge_x: list[float | None] = []
    conflict_edge_y: list[float | None] = []

    for u, v in graph.edges():
        x0, y0 = layout_pos[u]
        x1, y1 = layout_pos[v]
        is_active_conflict = (
            current_node is not None
            and (
                (u == current_node and v in colored_neighbors_of_current)
                or (v == current_node and u in colored_neighbors_of_current)
            )
        )
        is_active_pending = (
            current_node is not None
            and (u == current_node or v == current_node)
            and not is_active_conflict
        )

        if is_active_conflict:
            conflict_edge_x.extend([x0, x1, None])
            conflict_edge_y.extend([y0, y1, None])
        elif is_active_pending:
            pending_edge_x.extend([x0, x1, None])
            pending_edge_y.extend([y0, y1, None])
        else:
            normal_edge_x.extend([x0, x1, None])
            normal_edge_y.extend([y0, y1, None])

    traces: list[go.BaseTraceType] = []

    # Layer 1: Edge biasa (lebih halus pada graf padat agar tidak menutupi node)
    normal_width = 1.25 if graph.number_of_edges() > 35 else 1.65
    normal_color = "rgba(148, 163, 184, 0.36)" if graph.number_of_edges() > 35 else "#D8DCE8"
    if normal_edge_x:
        traces.append(
            go.Scatter(
                x=normal_edge_x,
                y=normal_edge_y,
                mode="lines",
                line=dict(width=normal_width, color=normal_color),
                hoverinfo="none",
                showlegend=False,
            )
        )

    # Layer 2: Edge dari node aktif ke tetangga yang belum diwarnai
    if pending_edge_x:
        traces.append(
            go.Scatter(
                x=pending_edge_x,
                y=pending_edge_y,
                mode="lines",
                line=dict(width=2.0, color="#64748B", dash="dot"),
                hoverinfo="none",
                showlegend=False,
            )
        )

    # Layer 3: Edge konflik dari node aktif ke tetangga yang sudah diwarnai
    if conflict_edge_x:
        traces.append(
            go.Scatter(
                x=conflict_edge_x,
                y=conflict_edge_y,
                mode="lines",
                line=dict(width=3.5, color="#EF4444"),
                hoverinfo="none",
                name="Edge Konflik Aktif",
                showlegend=True,
            )
        )

    # Layer 4: Halo sorotan untuk node yang sedang diproses
    if current_node and current_node in layout_pos:
        cx, cy = layout_pos[current_node]
        traces.append(
            go.Scatter(
                x=[cx],
                y=[cy],
                mode="markers",
                marker=dict(
                    size=56,
                    color="rgba(82, 67, 240, 0.16)",
                    line=dict(width=2.5, color="#5243F0"),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    # Layer 5: Semua node (lingkaran + angka nomor slot di tengahnya)
    node_x: list[float] = []
    node_y: list[float] = []
    node_colors: list[str] = []
    node_sizes: list[int] = []
    node_border_colors: list[str] = []
    node_border_widths: list[float] = []
    node_badge_nums: list[str] = []
    node_badge_font_colors: list[str] = []
    node_labels: list[str] = []
    node_hovers: list[str] = []

    used_colors: set[int] = set()
    has_uncolored = False

    for node in graph.nodes():
        x, y = layout_pos[node]
        node_x.append(x)
        node_y.append(y)

        color_idx = coloring_snapshot.get(node)
        degree = graph.degree(node)
        category = graph.nodes[node].get("category", "Umum")
        neighbors = sorted(graph.neighbors(node))
        neighbors_str = ", ".join(neighbors) if neighbors else "Tidak ada konflik"

        is_current = node == current_node
        is_conflict_neighbor = node in colored_neighbors_of_current

        if color_idx is not None:
            used_colors.add(color_idx)
            slot_info = get_slot_info(color_idx, days=days, sessions=sessions)
            fill_hex = slot_info["color"]["fill"]
            slot_text = slot_info["label"]
            badge_text = str(color_idx + 1)
            badge_font_color = "#FFFFFF"
        else:
            has_uncolored = True
            fill_hex = UNCOLORED_STYLE["fill"]
            slot_text = "Belum dijadwalkan"
            badge_text = "–"
            badge_font_color = "#475569"

        if is_current:
            size = 42
            border_color = "#141726"
            border_width = 4.5
            status_text = "Sedang diproses pada langkah aktif"
        elif is_conflict_neighbor:
            size = 35
            border_color = "#EF4444"
            border_width = 3.2
            status_text = "Tetangga konflik (slot dilarang bagi node aktif)"
        elif color_idx is not None:
            size = 32
            border_color = "#FFFFFF"
            border_width = 2.8
            status_text = "Sudah terjadwal"
        else:
            size = 29
            border_color = UNCOLORED_STYLE["border"]
            border_width = 2.0
            status_text = "Menunggu giliran"

        node_colors.append(fill_hex)
        node_sizes.append(size)
        node_border_colors.append(border_color)
        node_border_widths.append(border_width)
        node_badge_nums.append(badge_text)
        node_badge_font_colors.append(badge_font_color)
        node_labels.append(_wrap_node_label(node))

        hover_html = (
            f"<b>{html.escape(str(node))}</b><br>"
            f"Kategori: {html.escape(str(category))}<br>"
            f"Jumlah Konflik (Degree): <b>{degree}</b><br>"
            f"Tetangga: {html.escape(neighbors_str)}<br>"
            f"Slot Waktu: <b>{html.escape(slot_text)}</b><br>"
            f"Status: {html.escape(status_text)}"
        )
        node_hovers.append(hover_html)

    # Trace marker + nomor slot di tengah lingkaran (ramah proyektor & aksesibilitas warna)
    traces.append(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=node_badge_nums,
            textposition="middle center",
            textfont=dict(size=12, color=node_badge_font_colors, family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
            hovertext=node_hovers,
            hoverinfo="text",
            hoverlabel=dict(
                bgcolor="#141726",
                bordercolor="#5243F0",
                font=dict(size=12, color="#FFFFFF", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
                align="left",
            ),
            marker=dict(
                size=node_sizes,
                color=node_colors,
                line=dict(color=node_border_colors, width=node_border_widths),
                opacity=0.98,
            ),
            showlegend=False,
        )
    )

    # Layer 5b: Label nama kegiatan di bawah masing-masing node
    xs = [p[0] for p in layout_pos.values()]
    ys = [p[1] for p in layout_pos.values()]
    x_span = max(xs) - min(xs) if len(xs) > 1 else 2.0
    y_span = max(ys) - min(ys) if len(ys) > 1 else 2.0
    label_y_offset = max(0.145, y_span * 0.095)

    label_y_values = [
        y - (label_y_offset * 1.65 if node == current_node else label_y_offset)
        for node, y in zip(graph.nodes(), node_y)
    ]
    traces.append(
        go.Scatter(
            x=node_x,
            y=label_y_values,
            mode="text",
            text=node_labels,
            textposition="bottom center",
            textfont=dict(size=10.5, color="#141726", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Layer 6: Item legenda warna slot agar Visual Linking mudah terbaca
    for c_idx in sorted(used_colors):
        s_info = get_slot_info(c_idx, days=days, sessions=sessions)
        traces.append(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker=dict(size=12, color=s_info["color"]["fill"], line=dict(width=1.5, color="#FFFFFF")),
                name=f"Slot {c_idx + 1}: {s_info['short_label']}",
                showlegend=True,
                hoverinfo="skip",
            )
        )

    if has_uncolored:
        traces.append(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker=dict(
                    size=12,
                    color=UNCOLORED_STYLE["fill"],
                    line=dict(width=1.5, color=UNCOLORED_STYLE["border"]),
                ),
                name="Belum Dijadwalkan",
                showlegend=True,
                hoverinfo="skip",
            )
        )

    n_nodes = graph.number_of_nodes()
    x_pad = max(0.55, x_span * 0.24) if n_nodes <= 2 else max(0.32, x_span * 0.22)
    y_pad_top = max(0.38, y_span * 0.18) if n_nodes <= 2 else max(0.24, y_span * 0.16)
    y_pad_bottom = max(0.55, y_span * 0.34) if n_nodes <= 2 else max(0.50, y_span * 0.34)

    fig = go.Figure(data=traces)
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=18, b=16),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FAFBFD",
        hovermode="closest",
        dragmode="pan",
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=[min(xs) - x_pad, max(xs) + x_pad],
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=[min(ys) - y_pad_bottom, max(ys) + y_pad_top],
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.02,
            xanchor="center",
            x=0.5,
            font=dict(size=11, color="#4B5563", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
            bgcolor="rgba(255,255,255,0.94)",
            bordercolor="#EEF0F6",
            borderwidth=1,
            itemsizing="constant",
        ),
    )
    return fig


def create_pyvis_html(
    graph: nx.Graph,
    coloring_snapshot: dict[str, int],
    current_node: str | None = None,
    pos: dict[str, tuple[float, float]] | None = None,
    days: list[str] | None = None,
    sessions: list[str] | None = None,
    height: str = "560px",
) -> str:
    """Bangun visualisasi Conflict Graph drag-and-drop berbasis PyVis yang selaras dengan layout Plotly."""
    net = Network(
        height=height,
        width="100%",
        bgcolor="#FAFBFD",
        font_color="#141726",
        cdn_resources="in_line",
        directed=False,
    )

    layout_pos = pos if pos is not None else compute_deterministic_layout(graph, seed=42)

    colored_neighbors_of_current: set[str] = set()
    if current_node and current_node in graph:
        for nb in graph.neighbors(current_node):
            if nb in coloring_snapshot and nb != current_node:
                colored_neighbors_of_current.add(nb)

    for node in graph.nodes():
        color_idx = coloring_snapshot.get(node)
        degree = graph.degree(node)
        category = graph.nodes[node].get("category", "Umum")
        neighbors = sorted(graph.neighbors(node))
        neighbors_str = ", ".join(neighbors) if neighbors else "Tidak ada konflik"

        if color_idx is not None:
            slot_info = get_slot_info(color_idx, days=days, sessions=sessions)
            fill_hex = slot_info["color"]["fill"]
            border_hex = slot_info["color"]["border"]
            slot_text = slot_info["label"]
            short_label = f"[{color_idx + 1}] {node}"
        else:
            fill_hex = UNCOLORED_STYLE["fill"]
            border_hex = UNCOLORED_STYLE["border"]
            slot_text = "Belum dijadwalkan"
            short_label = node

        is_current = node == current_node
        is_conflict_nb = node in colored_neighbors_of_current

        if is_current:
            node_size = 32
            border_color = "#0F172A"
            border_width = 5
        elif is_conflict_nb:
            node_size = 26
            border_color = "#EF4444"
            border_width = 3
        elif color_idx is not None:
            node_size = 24
            border_color = border_hex
            border_width = 2
        else:
            node_size = 21
            border_color = UNCOLORED_STYLE["border"]
            border_width = 2

        tooltip = (
            f"{node}\n"
            f"Kategori: {category}\n"
            f"Konflik (Degree): {degree}\n"
            f"Tetangga: {neighbors_str}\n"
            f"Slot Waktu: {slot_text}"
        )

        node_kwargs: dict[str, Any] = {
            "label": short_label,
            "title": tooltip,
            "size": node_size,
            "color": {
                "background": fill_hex,
                "border": border_color,
                "highlight": {"background": fill_hex, "border": "#0F172A"},
                "hover": {"background": fill_hex, "border": "#0F172A"},
            },
            "borderWidth": border_width,
            "font": {"size": 12, "color": "#141726", "face": "Plus Jakarta Sans, Inter, Segoe UI, sans-serif"},
        }
        if node in layout_pos:
            px, py = layout_pos[node]
            node_kwargs["x"] = px * 320.0
            node_kwargs["y"] = -py * 320.0

        net.add_node(node, **node_kwargs)

    for u, v in graph.edges():
        is_active_conflict = (
            current_node is not None
            and (
                (u == current_node and v in colored_neighbors_of_current)
                or (v == current_node and u in colored_neighbors_of_current)
            )
        )
        net.add_edge(
            u,
            v,
            color="#EF4444" if is_active_conflict else "#CBD5E1",
            width=3.6 if is_active_conflict else 1.6,
        )

    # Physics non-aktif secara default agar posisi awal sama persis dengan Plotly,
    # namun setiap node tetap bisa di-drag bebas dengan mulus oleh pengguna!
    options: dict[str, Any] = {
        "nodes": {
            "shape": "dot",
            "shadow": {"enabled": True, "color": "rgba(15, 23, 42, 0.12)", "size": 6, "x": 1, "y": 2},
        },
        "edges": {
            "smooth": {"enabled": True, "type": "continuous"},
        },
        "physics": {
            "enabled": False,
        },
        "interaction": {
            "hover": True,
            "dragNodes": True,
            "dragView": True,
            "zoomView": True,
            "tooltipDelay": 120,
        },
    }
    net.set_options(json.dumps(options))
    html_str = net.generate_html()
    html_str = html_str.replace(
        "border: 1px solid lightgray;",
        "border: 1px solid #EEF0F6; border-radius: 14px;",
    )
    return html_str


def create_comparison_chart(
    comparison_results: list[dict[str, Any]],
    height: int = 380,
) -> go.Figure:
    """Buat Bar Chart interaktif Plotly yang membandingkan jumlah slot antar 3 algoritma."""
    names = [r["algorithm"] for r in comparison_results]
    slot_counts = [r["metrics"]["num_colors"] for r in comparison_results]
    exec_times = [r["metrics"]["execution_time_ms"] for r in comparison_results]
    eff_pcts = [r["metrics"].get("efficiency_vs_greedy_pct", 0.0) for r in comparison_results]
    conflicts = [r["metrics"]["conflict_count"] for r in comparison_results]

    min_slots = min(slot_counts) if slot_counts else 0
    bar_colors = [
        "#28B463" if count == min_slots else ("#5243F0" if idx > 0 else "#94A3B8")
        for idx, count in enumerate(slot_counts)
    ]

    hover_texts = []
    for name, slots, ms, eff, conf in zip(names, slot_counts, exec_times, eff_pcts, conflicts):
        eff_label = "Baseline" if name == "Basic Greedy" else (f"+{eff:.1f}% hemat slot" if eff > 0 else f"{eff:.1f}%")
        hover_texts.append(
            f"<b>{name}</b><br>"
            f"Jumlah Slot Waktu: <b>{slots} slot</b><br>"
            f"Konflik: <b>{conf}</b><br>"
            f"Waktu Eksekusi: <b>{ms:.3f} ms</b><br>"
            f"Efisiensi vs Basic Greedy: <b>{eff_label}</b>"
        )

    fig = go.Figure(
        data=[
            go.Bar(
                x=names,
                y=slot_counts,
                text=[f"{c} Slot" for c in slot_counts],
                textposition="outside",
                textfont=dict(size=13, color="#141726", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
                marker=dict(
                    color=bar_colors,
                    line=dict(color="#FFFFFF", width=1.5),
                    cornerradius=12,
                ),
                hovertext=hover_texts,
                hoverinfo="text",
                width=0.48,
            )
        ]
    )

    max_y = max(slot_counts) if slot_counts else 1
    fig.update_layout(
        title=dict(
            text="Jumlah Slot Waktu per Algoritma",
            font=dict(size=15, color="#141726", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
            x=0.0,
        ),
        height=height,
        margin=dict(l=20, r=20, t=54, b=36),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FAFBFD",
        yaxis=dict(
            title="Jumlah Slot Waktu (Warna Digunakan)",
            dtick=1,
            range=[0, max_y + 1.4],
            gridcolor="#EEF0F6",
            zerolinecolor="#DDE2EC",
            title_font=dict(size=12, color="#4B5563", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
            tickfont=dict(size=12, color="#8B92A5", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
        ),
        xaxis=dict(
            title="",
            tickfont=dict(size=13, color="#141726", family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif"),
        ),
        showlegend=False,
    )
    return fig
