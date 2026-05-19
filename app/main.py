import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.engine import GuardrailEngine
from app.schemas import BatchIngestResponse, TelemetryBatch, TelemetryPoint
from app.services.history_store import history_store
from app.services.review_queue import review_queue
from plugins import default_plugins

engine = GuardrailEngine(
    plugins=default_plugins(),
    history=history_store,
    review_queue=review_queue,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield


app = FastAPI(
    title="Self-Healing AI Ingestion Pipeline",
    description="Guardrail service for IoT telemetry: validation, anomaly detection, imputation, and review routing.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ingest", response_model=BatchIngestResponse)
async def ingest_batch(batch: TelemetryBatch) -> BatchIngestResponse:
    """Asynchronously ingest a batch of telemetry readings through the guardrail pipeline."""
    return await engine.process_batch(batch)


@app.post("/ingest/single", response_model=BatchIngestResponse)
async def ingest_single(point: TelemetryPoint) -> BatchIngestResponse:
    """Convenience endpoint for single-point ingestion (wrapped as a batch of one)."""
    return await engine.process_batch(TelemetryBatch(readings=[point]))


@app.get("/review-queue")
async def list_review_queue(limit: int = 50) -> dict:
    """List batches routed to the review queue due to low confidence."""
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 200")
    items = await asyncio.to_thread(review_queue.list_pending, limit)
    return {"count": len(items), "items": items}
