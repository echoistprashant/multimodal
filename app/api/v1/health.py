"""Health and Readiness Probes Router.

Provides endpoints for container orchestrators (Kubernetes / ECS / Docker Compose)
to check application liveness and subsystem readiness.
"""

from pathlib import Path
from typing import Any
from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.core.config import get_settings

router = APIRouter()


class HealthResponse(BaseModel):
    """Liveness probe response model."""

    status: str = Field(default="ok", examples=["ok"])
    env: str = Field(..., examples=["development"])
    version: str = Field(default="0.1.0", examples=["0.1.0"])


class ReadyResponse(BaseModel):
    """Readiness probe response model checking dependencies."""

    status: str = Field(default="ready", examples=["ready"])
    checks: dict[str, Any] = Field(default_factory=dict)


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Liveness Probe",
)
async def health_check() -> HealthResponse:
    """Returns 200 OK if the API process is alive."""
    settings = get_settings()
    return HealthResponse(status="ok", env=settings.ENV)


@router.get(
    "/ready",
    response_model=ReadyResponse,
    status_code=status.HTTP_200_OK,
    summary="Readiness Probe",
)
async def readiness_check() -> ReadyResponse:
    """Verify local storage accessibility and active configuration before accepting traffic."""
    settings = get_settings()
    storage_ok = True
    if settings.STORAGE_BACKEND == "local":
        storage_path = Path(settings.LOCAL_STORAGE_DIR)
        storage_path.mkdir(parents=True, exist_ok=True)
        storage_ok = storage_path.exists() and storage_path.is_dir()

    checks: dict[str, Any] = {
        "storage": "ok" if storage_ok else "unavailable",
        "ocr_engine": settings.OCR_ENGINE,
        "vlm_provider": settings.VLM_PROVIDER,
        "database": "configured",
    }
    overall = "ready" if storage_ok else "degraded"
    return ReadyResponse(status=overall, checks=checks)


@router.get(
    "/api/v1/system/info",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="System Architecture and Free-Tier Provider Capabilities",
)
async def system_info() -> dict[str, Any]:
    """Return active pipeline stages, supported document types, and free-tier configuration."""
    settings = get_settings()
    return {
        "project": settings.PROJECT_NAME,
        "version": "1.0.0",
        "env": settings.ENV,
        "completed_phases": 13,
        "pipeline_stages": [
            "triage_routing",
            "layout_tables",
            "structured_extraction",
            "grounding_provenance",
            "validation_stp",
            "rag_indexing",
        ],
        "free_tier_stack": {
            "ocr": settings.OCR_ENGINE,
            "embeddings": "local_dense_bm25_hybrid",
            "vector_store": "pgvector_ready",
            "llm_vlm": "mock_or_free_tier_gemini_ollama",
        },
    }
