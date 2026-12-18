"""Implementasi algoritma Graph Coloring (Basic Greedy, Welsh-Powell, DSatur),
batasan kapasitas ruangan, step-by-step trace, dan validator konflik."""

from __future__ import annotations

import time
from collections import Counter
from typing import Any, Callable

import networkx as nx


ALGORITHM_META: dict[str, dict[str, str]] = {
    "basic_greedy": {
        "key": "basic_greedy",
        "name": "Basic Greedy",
        "short_name": "Basic Greedy",
        "description": "Mewarnai vertex sesuai urutan input dengan slot terkecil yang tersedia.",
        "complexity": "O(V + E)",
    },
    "welsh_powell": {
        "key": "welsh_powell",
        "name": "Welsh-Powell",
        "short_name": "Welsh-Powell",
        "description": "Mengurutkan vertex berdasarkan degree (konflik) tertinggi ke terendah sebelum pewarnaan greedy.",
        "complexity": "O(V log V + E)",
    },
    "dsatur": {
        "key": "dsatur",
        "name": "DSatur (Degree of Saturation)",
        "short_name": "DSatur",
        "description": "Memilih vertex belum terwarnai dengan jumlah warna tetangga berbeda tertinggi secara dinamis.",
        "complexity": "O(V² + E)",
    },
}


def build_conflict_graph(items: list[dict[str, Any]]) -> nx.Graph:
    """Bangun graf tak berarah (Conflict Graph) dengan mempertahankan urutan input vertex."""
    graph = nx.Graph()

    # Tambahkan semua vertex terlebih dahulu agar urutan input terjaga
    valid_names: set[str] = set()
    for item in items:
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        category = str(item.get("category", "Umum") or "Umum").strip()
        graph.add_node(name, category=category)
        valid_names.add(name)

    # Tambahkan edge konflik antar vertex yang valid (abaikan self-loop)
    for item in items:
        u = str(item.get("name", "")).strip()
        if u not in valid_names:
            continue
        for v_raw in item.get("conflicts", []):
            v = str(v_raw).strip()
            if v and v != u and v in valid_names:
                graph.add_edge(u, v)

    return graph


def verify_schedule(
    graph: nx.Graph,
    coloring: dict[str, int],
    max_per_slot: int | None = None,
) -> dict[str, Any]:
    """
    Validasi hasil pewarnaan graf:
    - Tidak ada dua vertex bertetangga dengan warna sama (0 konflik).
    - Semua vertex terwarnai.
    - Jika max_per_slot aktif, jumlah kegiatan per slot tidak melebihi batas.
    """
    conflicts: list[tuple[str, str]] = []
    for u, v in graph.edges():
        if u in coloring and v in coloring and coloring[u] == coloring[v]:
            conflicts.append((u, v))

    uncolored_nodes = [n for n in graph.nodes() if n not in coloring]

    capacity_violations: dict[int, int] = {}
    if max_per_slot is not None and max_per_slot > 0:
        slot_counts = Counter(coloring.values())
        for color_idx, count in slot_counts.items():
            if count > max_per_slot:
                capacity_violations[color_idx] = count

    is_valid = (
        len(conflicts) == 0
        and len(uncolored_nodes) == 0
        and len(capacity_violations) == 0
    )

    return {
        "is_valid": is_valid,
        "conflict_count": len(conflicts),
        "conflicts": conflicts,
        "uncolored_nodes": uncolored_nodes,
        "capacity_violations": capacity_violations,
    }


def _format_label_list(labels: list[str]) -> str:
    """Format daftar label slot ke Bahasa Indonesia yang natural."""
    if not labels:
        return ""
    if len(labels) == 1:
        return labels[0]
    if len(labels) == 2:
        return f"{labels[0]} & {labels[1]}"
    return ", ".join(labels[:-1]) + f", & {labels[-1]}"


def _build_reason(
    node: str,
    degree: int,
    sat_degree: int,
    algo_key: str,
    forbidden_colors: list[int],
    full_colors: list[int],
    chosen_color: int,
    max_per_slot: int | None,
    slot_label_fn: Callable[[int], str],
) -> str:
    """Buat kalimat penjelasan otomatis dalam Bahasa Indonesia untuk setiap langkah greedy."""
    chosen_label = slot_label_fn(chosen_color)
    if algo_key == "dsatur":
        header = f"Memproses '{node}' (konflik: {degree}, saturasi: {sat_degree})."
    else:
        header = f"Memproses '{node}' (konflik: {degree})."

    notes: list[str] = []
    if forbidden_colors:
        forbidden_labels = [slot_label_fn(c) for c in forbidden_colors]
        notes.append(f"Tetangga memakai {_format_label_list(forbidden_labels)}")
    else:
        notes.append("Belum ada tetangga yang terjadwal")

    if full_colors and max_per_slot is not None:
        full_labels = [slot_label_fn(c) for c in full_colors]
        notes.append(
            f"slot {_format_label_list(full_labels)} penuh (kapasitas {max_per_slot}/{max_per_slot})"
        )

    detail = "; ".join(notes)
    return f"{header} {detail} → Dipilih {chosen_label}."


def _select_lowest_available_color(
    forbidden: set[int],
    slot_counts: dict[int, int],
    max_per_slot: int | None,
) -> tuple[int, list[int]]:
    """Pilih warna/slot terkecil yang tidak dipakai tetangga dan tidak melebihi kapasitas ruangan."""
    full_skipped: list[int] = []
    color = 0
    while True:
        if color in forbidden:
            color += 1
            continue
        if max_per_slot is not None and max_per_slot > 0 and slot_counts.get(color, 0) >= max_per_slot:
            full_skipped.append(color)
            color += 1
            continue
        return color, full_skipped


def _finalize_result(
    algo_key: str,
    graph: nx.Graph,
    coloring: dict[str, int],
    steps: list[dict[str, Any]],
    processing_order: list[str],
    elapsed_ms: float,
    max_per_slot: int | None,
) -> dict[str, Any]:
    """Kemas hasil algoritma beserta validasi dan metrik ringkasan."""
    verification = verify_schedule(graph, coloring, max_per_slot=max_per_slot)
    n_vertices = graph.number_of_nodes()
    n_edges = graph.number_of_edges()
    slot_counts = dict(sorted(Counter(coloring.values()).items()))
    num_colors = len(slot_counts)

    if num_colors == 0 or n_vertices == 0:
        avg_per_slot = 0.0
        utilization_pct = 0.0
    else:
        avg_per_slot = n_vertices / num_colors
        if max_per_slot is not None and max_per_slot > 0:
            utilization_pct = (n_vertices / (num_colors * max_per_slot)) * 100.0
        else:
            max_load = max(slot_counts.values())
            utilization_pct = (n_vertices / (num_colors * max_load)) * 100.0

    return {
        "algorithm_key": algo_key,
        "algorithm": ALGORITHM_META[algo_key]["name"],
        "coloring": coloring,
        "steps": steps,
        "processing_order": processing_order,
        "metrics": {
            "num_vertices": n_vertices,
            "num_edges": n_edges,
            "num_colors": num_colors,
            "execution_time_ms": round(elapsed_ms, 4),
            "conflict_count": verification["conflict_count"],
            "is_valid": verification["is_valid"],
            "slot_counts": slot_counts,
            "avg_per_slot": round(avg_per_slot, 2),
            "slot_utilization_pct": round(utilization_pct, 1),
            "max_per_slot": max_per_slot,
        },
        "verification": verification,
    }


def _run_ordered_greedy(
    graph: nx.Graph,
    ordered_nodes: list[str],
    algo_key: str,
    max_per_slot: int | None = None,
    slot_label_fn: Callable[[int], str] | None = None,
) -> dict[str, Any]:
    """Mesin pewarnaan greedy berdasarkan urutan vertex yang ditentukan."""
    label_fn = slot_label_fn or (lambda c: f"Slot {c + 1}")
    t0 = time.perf_counter()

    coloring: dict[str, int] = {}
    slot_counts: dict[int, int] = {}
    steps: list[dict[str, Any]] = []

    for step_idx, node in enumerate(ordered_nodes, start=1):
        neighbors = sorted(graph.neighbors(node))
        colored_neighbors = {nb: coloring[nb] for nb in neighbors if nb in coloring}
        forbidden_set = set(colored_neighbors.values())
        forbidden_sorted = sorted(forbidden_set)
        sat_degree = len(forbidden_set)

        chosen_color, full_skipped = _select_lowest_available_color(
            forbidden_set, slot_counts, max_per_slot
        )
        coloring[node] = chosen_color
        slot_counts[chosen_color] = slot_counts.get(chosen_color, 0) + 1

        degree = graph.degree(node)
        reason = _build_reason(
            node=node,
            degree=degree,
            sat_degree=sat_degree,
            algo_key=algo_key,
            forbidden_colors=forbidden_sorted,
            full_colors=full_skipped,
            chosen_color=chosen_color,
            max_per_slot=max_per_slot,
            slot_label_fn=label_fn,
        )

        steps.append(
            {
                "step": step_idx,
                "current_node": node,
                "degree": degree,
                "saturation_degree": sat_degree,
                "neighbors": neighbors,
                "colored_neighbors": colored_neighbors,
                "forbidden_colors": forbidden_sorted,
                "full_colors": full_skipped,
                "assigned_color": chosen_color,
                "assigned_label": label_fn(chosen_color),
                "reason": reason,
                "coloring_snapshot": dict(coloring),
            }
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _finalize_result(
        algo_key=algo_key,
        graph=graph,
        coloring=coloring,
        steps=steps,
        processing_order=list(ordered_nodes),
        elapsed_ms=elapsed_ms,
        max_per_slot=max_per_slot,
    )


def basic_greedy_coloring(
    graph: nx.Graph,
    max_per_slot: int | None = None,
    slot_label_fn: Callable[[int], str] | None = None,
) -> dict[str, Any]:
    """Basic Greedy: memproses vertex sesuai urutan input."""
    ordered_nodes = list(graph.nodes())
    return _run_ordered_greedy(
        graph=graph,
        ordered_nodes=ordered_nodes,
        algo_key="basic_greedy",
        max_per_slot=max_per_slot,
        slot_label_fn=slot_label_fn,
    )


def welsh_powell_coloring(
    graph: nx.Graph,
    max_per_slot: int | None = None,
    slot_label_fn: Callable[[int], str] | None = None,
) -> dict[str, Any]:
    """Welsh-Powell: mengurutkan vertex berdasarkan degree (konflik) tertinggi ke terendah."""
    input_index = {node: idx for idx, node in enumerate(graph.nodes())}
    ordered_nodes = sorted(
        graph.nodes(),
        key=lambda n: (-graph.degree(n), input_index[n]),
    )
    return _run_ordered_greedy(
        graph=graph,
        ordered_nodes=ordered_nodes,
        algo_key="welsh_powell",
        max_per_slot=max_per_slot,
        slot_label_fn=slot_label_fn,
    )


def dsatur_coloring(
    graph: nx.Graph,
    max_per_slot: int | None = None,
    slot_label_fn: Callable[[int], str] | None = None,
) -> dict[str, Any]:
    """DSatur (Degree of Saturation): memilih vertex belum terwarnai dengan saturasi tertinggi secara dinamis."""
    label_fn = slot_label_fn or (lambda c: f"Slot {c + 1}")
    t0 = time.perf_counter()

    nodes = list(graph.nodes())
    input_index = {node: idx for idx, node in enumerate(nodes)}
    uncolored = set(nodes)
    neighbor_colors: dict[str, set[int]] = {node: set() for node in nodes}

    coloring: dict[str, int] = {}
    slot_counts: dict[int, int] = {}
    steps: list[dict[str, Any]] = []
    processing_order: list[str] = []

    step_idx = 0
    while uncolored:
        step_idx += 1
        # Pilih vertex dengan saturation degree tertinggi, tie-breaker degree tertinggi lalu urutan input
        node = max(
            uncolored,
            key=lambda n: (len(neighbor_colors[n]), graph.degree(n), -input_index[n]),
        )
        uncolored.remove(node)
        processing_order.append(node)

        neighbors = sorted(graph.neighbors(node))
        colored_neighbors = {nb: coloring[nb] for nb in neighbors if nb in coloring}
        forbidden_set = set(neighbor_colors[node])
        forbidden_sorted = sorted(forbidden_set)
        sat_degree = len(forbidden_set)

        chosen_color, full_skipped = _select_lowest_available_color(
            forbidden_set, slot_counts, max_per_slot
        )
        coloring[node] = chosen_color
        slot_counts[chosen_color] = slot_counts.get(chosen_color, 0) + 1

        # Perbarui himpunan warna tetangga pada vertex belum terwarnai
        for nb in graph.neighbors(node):
            if nb in uncolored:
                neighbor_colors[nb].add(chosen_color)

        degree = graph.degree(node)
        reason = _build_reason(
            node=node,
            degree=degree,
            sat_degree=sat_degree,
            algo_key="dsatur",
            forbidden_colors=forbidden_sorted,
            full_colors=full_skipped,
            chosen_color=chosen_color,
            max_per_slot=max_per_slot,
            slot_label_fn=label_fn,
        )

        steps.append(
            {
                "step": step_idx,
                "current_node": node,
                "degree": degree,
                "saturation_degree": sat_degree,
                "neighbors": neighbors,
                "colored_neighbors": colored_neighbors,
                "forbidden_colors": forbidden_sorted,
                "full_colors": full_skipped,
                "assigned_color": chosen_color,
                "assigned_label": label_fn(chosen_color),
                "reason": reason,
                "coloring_snapshot": dict(coloring),
            }
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _finalize_result(
        algo_key="dsatur",
        graph=graph,
        coloring=coloring,
        steps=steps,
        processing_order=processing_order,
        elapsed_ms=elapsed_ms,
        max_per_slot=max_per_slot,
    )


def run_algorithm(
    graph: nx.Graph,
    algorithm_key: str,
    max_per_slot: int | None = None,
    slot_label_fn: Callable[[int], str] | None = None,
) -> dict[str, Any]:
    """Jalankan satu algoritma berdasarkan kunci ('basic_greedy', 'welsh_powell', 'dsatur')."""
    dispatch = {
        "basic_greedy": basic_greedy_coloring,
        "welsh_powell": welsh_powell_coloring,
        "dsatur": dsatur_coloring,
    }
    if algorithm_key not in dispatch:
        raise ValueError(f"Algoritma '{algorithm_key}' tidak dikenal. Pilih dari: {list(dispatch.keys())}")
    return dispatch[algorithm_key](
        graph=graph,
        max_per_slot=max_per_slot,
        slot_label_fn=slot_label_fn,
    )


def compare_algorithms(
    graph: nx.Graph,
    max_per_slot: int | None = None,
    slot_label_fn: Callable[[int], str] | None = None,
) -> list[dict[str, Any]]:
    """Jalankan Basic Greedy, Welsh-Powell, dan DSatur sekaligus untuk perbandingan."""
    keys = ["basic_greedy", "welsh_powell", "dsatur"]
    results = [
        run_algorithm(
            graph=graph,
            algorithm_key=key,
            max_per_slot=max_per_slot,
            slot_label_fn=slot_label_fn,
        )
        for key in keys
    ]

    greedy_slots = results[0]["metrics"]["num_colors"]
    for res in results:
        slots = res["metrics"]["num_colors"]
        if greedy_slots > 0:
            saved = greedy_slots - slots
            pct = (saved / greedy_slots) * 100.0
        else:
            saved = 0
            pct = 0.0
        res["metrics"]["slots_saved_vs_greedy"] = saved
        res["metrics"]["efficiency_vs_greedy_pct"] = round(pct, 1)

    return results
