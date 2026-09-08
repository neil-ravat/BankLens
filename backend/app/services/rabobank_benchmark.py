"""Read-only, explainable metrics for the Rabobank transaction graphs."""

import pickle
from bisect import bisect_right
from collections import defaultdict
from heapq import nlargest
from pathlib import Path
from typing import Any

from app.config import settings

OUTLIER_PERCENTILE = 99.5
MAX_FLAGGED_ACCOUNTS = 25

_cached_key: tuple[int, int] | None = None
_cached_summary: list[dict[str, Any]] | None = None


def _dataset_dir() -> Path:
    configured = Path(settings.rabobank_dataset_dir)
    if configured.exists():
        return configured
    return Path(__file__).resolve().parents[3] / "demo" / "datasets" / "rabobank"


def _weight(value: Any) -> int:
    return int(float(value))


def _graph_stats(path: Path) -> tuple[int, int, dict[Any, dict[str, int]]]:
    with path.open("rb") as source:
        graph = pickle.load(source)

    stats = defaultdict(
        lambda: {"in_degree": 0, "out_degree": 0, "in_weight": 0, "out_weight": 0}
    )
    for source_node, target_node, data in graph.edges(data=True):
        weight = _weight(data.get("weight", 1))
        stats[source_node]["out_degree"] += 1
        stats[source_node]["out_weight"] += weight
        stats[target_node]["in_degree"] += 1
        stats[target_node]["in_weight"] += weight

    return graph.number_of_nodes(), graph.number_of_edges(), dict(stats)


def _threshold(values: list[float]) -> float:
    if not values:
        return 0
    ordered = sorted(values)
    index = min(int(len(ordered) * (OUTLIER_PERCENTILE / 100)), len(ordered) - 1)
    return ordered[index]


def _rank(sorted_values: list[float], value: float) -> float:
    if not sorted_values:
        return 0
    return round((bisect_right(sorted_values, value) / len(sorted_values)) * 100, 2)


def _concentration(stats: dict[Any, dict[str, int]]) -> dict[str, float]:
    activities = sorted(
        (item["in_weight"] + item["out_weight"] for item in stats.values()),
        reverse=True,
    )
    total = sum(activities)
    return {
        "top_1_share": round(activities[0] / total, 6) if activities and total else 0,
        "top_10_share": round(sum(activities[:10]) / total, 6) if activities and total else 0,
    }


def _account_metrics(
    node: Any,
    graph_stats: dict[Any, dict[str, int]],
    frequency_stats: dict[Any, dict[str, int]],
    money_stats: dict[Any, dict[str, int]],
    thresholds: dict[str, float],
    sorted_values: dict[str, list[float]],
) -> dict[str, Any] | None:
    current = graph_stats[node]
    frequency = frequency_stats.get(node, {})
    money = money_stats.get(node, {})
    weighted_activity = current["in_weight"] + current["out_weight"]
    frequency_weight = frequency.get("in_weight", 0) + frequency.get("out_weight", 0)
    money_weight = money.get("in_weight", 0) + money.get("out_weight", 0)
    average_transfer = money_weight / frequency_weight if frequency_weight else 0
    frequency_percentile = _rank(sorted_values["frequency"], frequency_weight)
    money_percentile = _rank(sorted_values["money"], money_weight)

    signals: list[str] = []
    explanations: list[str] = []
    if thresholds["in_degree"] and current["in_degree"] >= thresholds["in_degree"]:
        signals.append("high_fan_in")
        explanations.append("Receives transactions from an unusually large number of accounts.")
    if thresholds["out_degree"] and current["out_degree"] >= thresholds["out_degree"]:
        signals.append("high_fan_out")
        explanations.append("Sends transactions to an unusually large number of accounts.")
    if thresholds["weighted_activity"] and weighted_activity >= thresholds["weighted_activity"]:
        signals.append("high_weighted_activity")
        explanations.append("Has unusually high weighted activity for this graph.")
    if thresholds["average_transfer"] and average_transfer >= thresholds["average_transfer"]:
        signals.append("high_average_transfer")
        explanations.append("Has an unusually high average transferred amount per transaction.")
    if (
        abs(money_percentile - frequency_percentile) >= 25
        and max(money_percentile, frequency_percentile) >= 90
    ):
        signals.append("money_frequency_mismatch")
        direction = (
            "money activity is high relative to transaction frequency"
            if money_percentile > frequency_percentile
            else "transaction frequency is high relative to money activity"
        )
        explanations.append(f"{direction.capitalize()}.")

    if not signals:
        return None

    relevant_percentiles = [
        _rank(sorted_values["in_degree"], current["in_degree"]),
        _rank(sorted_values["out_degree"], current["out_degree"]),
        _rank(sorted_values["weighted_activity"], weighted_activity),
        _rank(sorted_values["average_transfer"], average_transfer),
        frequency_percentile,
        money_percentile,
    ]
    return {
        "node": str(node),
        "signals": signals,
        "signal_details": [
            {"code": code, "explanation": explanation}
            for code, explanation in zip(signals, explanations, strict=True)
        ],
        "in_degree": current["in_degree"],
        "out_degree": current["out_degree"],
        "in_weight": current["in_weight"],
        "out_weight": current["out_weight"],
        "weighted_activity": weighted_activity,
        "frequency_weight": frequency_weight,
        "money_weight": money_weight,
        "average_transfer": round(average_transfer, 2),
        "anomaly_percentile": max(relevant_percentiles),
    }


def _summarize_graph(
    filename: str,
    node_count: int,
    edge_count: int,
    graph_stats: dict[Any, dict[str, int]],
    frequency_stats: dict[Any, dict[str, int]],
    money_stats: dict[Any, dict[str, int]],
) -> dict[str, Any]:
    values = {
        "in_degree": [float(item["in_degree"]) for item in graph_stats.values()],
        "out_degree": [float(item["out_degree"]) for item in graph_stats.values()],
        "weighted_activity": [
            float(item["in_weight"] + item["out_weight"]) for item in graph_stats.values()
        ],
        "frequency": [
            float(item.get("in_weight", 0) + item.get("out_weight", 0))
            for item in frequency_stats.values()
        ],
        "money": [
            float(item.get("in_weight", 0) + item.get("out_weight", 0))
            for item in money_stats.values()
        ],
    }
    values["average_transfer"] = [
        money_weight / frequency_weight if frequency_weight else 0
        for node in set(frequency_stats) | set(money_stats)
        for frequency_weight in [
            frequency_stats.get(node, {}).get("in_weight", 0)
            + frequency_stats.get(node, {}).get("out_weight", 0)
        ]
        for money_weight in [
            money_stats.get(node, {}).get("in_weight", 0)
            + money_stats.get(node, {}).get("out_weight", 0)
        ]
    ]
    sorted_values = {key: sorted(items) for key, items in values.items()}
    thresholds = {
        key: _threshold(values[key])
        for key in ("in_degree", "out_degree", "weighted_activity", "average_transfer")
    }
    accounts = [
        account
        for node in graph_stats
        if (account := _account_metrics(
            node, graph_stats, frequency_stats, money_stats, thresholds, sorted_values
        ))
    ]
    flagged_accounts = nlargest(
        MAX_FLAGGED_ACCOUNTS,
        accounts,
        key=lambda item: (len(item["signals"]), item["anomaly_percentile"]),
    )
    total_in_weight = sum(item["in_weight"] for item in graph_stats.values())
    total_out_weight = sum(item["out_weight"] for item in graph_stats.values())
    return {
        "file": filename,
        "label": "Money transferred" if filename.startswith("GT") else "Transaction frequency",
        "nodes": node_count,
        "edges": edge_count,
        "density": edge_count / max(node_count * (node_count - 1), 1),
        "total_in_weight": total_in_weight,
        "total_out_weight": total_out_weight,
        "concentration": _concentration(graph_stats),
        "outlier_percentile": OUTLIER_PERCENTILE,
        "flagged_accounts": flagged_accounts,
    }


def summarize_rabobank_graphs() -> list[dict[str, Any]]:
    """Return explainable graph signals without altering statement analysis."""
    global _cached_key, _cached_summary
    directory = _dataset_dir()
    paths = [directory / name for name in ("GN.gpickle", "GT.gpickle")]
    cache_key = tuple(path.stat().st_mtime_ns for path in paths)
    if _cached_key == cache_key and _cached_summary is not None:
        return _cached_summary

    gn_nodes, gn_edges, frequency_stats = _graph_stats(paths[0])
    gt_nodes, gt_edges, money_stats = _graph_stats(paths[1])
    _cached_summary = [
        _summarize_graph(
            "GN.gpickle", gn_nodes, gn_edges, frequency_stats, frequency_stats, money_stats
        ),
        _summarize_graph("GT.gpickle", gt_nodes, gt_edges, money_stats, frequency_stats, money_stats),
    ]
    _cached_key = cache_key
    return _cached_summary
