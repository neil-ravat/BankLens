#!/usr/bin/env python3
"""Summarize the local Rabobank transaction-network graphs."""

import argparse
import json
import pickle
from pathlib import Path


def summarize(path: Path) -> dict[str, object]:
    with path.open("rb") as source:
        graph = pickle.load(source)

    weighted_degree = {
        node: sum(float(data.get("weight", 1)) for _, _, data in graph.edges(node, data=True))
        for node in graph
    }
    top_nodes = sorted(weighted_degree.items(), key=lambda item: item[1], reverse=True)[:10]
    return {
        "file": path.name,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "density": graph.number_of_edges() / max(graph.number_of_nodes() * (graph.number_of_nodes() - 1), 1),
        "top_weighted_nodes": [{"node": node, "weighted_degree": value} for node, value in top_nodes],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Rabobank graph files used by BankLens.")
    parser.add_argument(
        "directory",
        nargs="?",
        type=Path,
        default=Path("demo/datasets/rabobank"),
        help="Directory containing GN.gpickle and GT.gpickle.",
    )
    args = parser.parse_args()
    results = [summarize(args.directory / name) for name in ("GN.gpickle", "GT.gpickle")]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
