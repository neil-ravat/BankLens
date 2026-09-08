"""Real-dataset benchmark endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.services.rabobank_benchmark import summarize_rabobank_graphs

router = APIRouter(prefix="/benchmarks", tags=["Benchmarks"])


@router.get("/rabobank")
async def get_rabobank_benchmark() -> dict[str, object]:
    """Summarize the locally mounted Rabobank graphs for authenticated analysts."""
    try:
        return {"dataset": "Rabobank transaction network", "graphs": summarize_rabobank_graphs()}
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rabobank graph files are not mounted. Add GN.gpickle and GT.gpickle to demo/datasets/rabobank.",
        ) from exc
