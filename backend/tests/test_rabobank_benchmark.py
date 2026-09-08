"""Focused tests for the directed Rabobank graph metrics."""

import pickle
from pathlib import Path

import networkx as nx

from app.services import rabobank_benchmark as benchmark


def test_graph_stats_separate_inbound_and_outbound_activity(tmp_path: Path):
    graph = nx.DiGraph()
    graph.add_edge("a", "b", weight="10")
    graph.add_edge("b", "a", weight="2")
    graph.add_edge("a", "c", weight="1")
    path = tmp_path / "GN.gpickle"
    with path.open("wb") as target:
        pickle.dump(graph, target)

    nodes, edges, stats = benchmark._graph_stats(path)

    assert (nodes, edges) == (3, 3)
    assert stats["a"] == {"in_degree": 1, "out_degree": 2, "in_weight": 2, "out_weight": 11}
    assert stats["b"] == {"in_degree": 1, "out_degree": 1, "in_weight": 10, "out_weight": 2}


def test_outlier_threshold_uses_99_5_percentile():
    assert benchmark._threshold(list(range(1, 1001))) == 996


def test_summary_calculates_concentration_and_cross_graph_transfer(tmp_path: Path, monkeypatch):
    graph_frequency = nx.DiGraph()
    graph_money = nx.DiGraph()
    for source, target, frequency, money in (("a", "b", 10, 1000), ("b", "a", 2, 20), ("a", "c", 1, 500)):
        graph_frequency.add_edge(source, target, weight=str(frequency))
        graph_money.add_edge(source, target, weight=str(money))
    for name, graph in (("GN.gpickle", graph_frequency), ("GT.gpickle", graph_money)):
        with (tmp_path / name).open("wb") as target:
            pickle.dump(graph, target)

    monkeypatch.setattr(benchmark.settings, "rabobank_dataset_dir", str(tmp_path))
    benchmark._cached_key = None
    benchmark._cached_summary = None
    result = benchmark.summarize_rabobank_graphs()

    assert result[0]["concentration"]["top_1_share"] > 0
    assert result[0]["total_in_weight"] == 13
    assert result[1]["total_out_weight"] == 1520
    assert all("signal_details" in account for graph in result for account in graph["flagged_accounts"])


def test_summary_caps_flagged_accounts_at_25():
    stats = {
        str(index): {
            "in_degree": index + 1,
            "out_degree": index + 1,
            "in_weight": index + 1,
            "out_weight": index + 1,
        }
        for index in range(40)
    }

    result = benchmark._summarize_graph("GN.gpickle", 40, 80, stats, stats, stats)

    assert len(result["flagged_accounts"]) <= 25
