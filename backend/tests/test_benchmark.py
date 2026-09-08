"""Tests for the authenticated real-dataset benchmark boundary."""

from app.routers import benchmark


async def test_rabobank_benchmark_requires_authentication(client):
    response = await client.get("/benchmarks/rabobank")

    assert response.status_code == 401


async def test_rabobank_benchmark_returns_network_metrics(authed_client, monkeypatch):
    monkeypatch.setattr(
        benchmark,
        "summarize_rabobank_graphs",
        lambda: [{"file": "GN.gpickle", "nodes": 3, "edges": 2}],
    )

    response = await authed_client.get("/benchmarks/rabobank")

    assert response.status_code == 200
    assert response.json()["graphs"][0]["nodes"] == 3


async def test_rabobank_benchmark_reports_missing_files(authed_client, monkeypatch):
    def missing_files():
        raise FileNotFoundError("missing")

    monkeypatch.setattr(benchmark, "summarize_rabobank_graphs", missing_files)

    response = await authed_client.get("/benchmarks/rabobank")

    assert response.status_code == 404
    assert "graph files are not mounted" in response.json()["detail"]
