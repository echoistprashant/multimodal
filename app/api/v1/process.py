"""Master End-to-End Pipeline Trigger API Endpoint."""

from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from app.core.security import get_current_tenant
from app.pipeline.master_orchestrator import MasterPipelineOrchestrator
from app.pipeline.orchestrator_schema import (
    FullPipelineResult,
    PipelineExecutionConfig,
    PipelinePageInput,
)

router = APIRouter(prefix="/api/v1/documents", tags=["Pipeline Orchestration"])


class ProcessDocumentRequest(BaseModel):
    """Request payload for running the end-to-end multimodal pipeline on page inputs."""

    model_config = ConfigDict(frozen=True)

    pages: List[PipelinePageInput] = Field(..., min_length=1)
    config: Optional[PipelineExecutionConfig] = Field(default=None)


@router.post(
    "/{document_id}/process",
    response_model=FullPipelineResult,
    summary="Execute full end-to-end MDIS pipeline (Triage -> Layout -> Extraction -> Grounding -> Validation -> RAG)",
)
async def process_document_pipeline(
    document_id: str,
    body: ProcessDocumentRequest,
    tenant_id: Annotated[str, Depends(get_current_tenant)],
) -> FullPipelineResult:
    """Run the complete multimodal document intelligence pipeline scoped by tenant."""
    base_cfg = body.config or PipelineExecutionConfig()
    effective_tenant = tenant_id if tenant_id != "default-tenant" else base_cfg.tenant_id
    scoped_cfg = PipelineExecutionConfig(
        tenant_id=effective_tenant,
        forced_doc_type=base_cfg.forced_doc_type,
        enable_rag_indexing=base_cfg.enable_rag_indexing,
    )
    orchestrator = MasterPipelineOrchestrator()
    return await orchestrator.run(
        document_id=document_id,
        pages=body.pages,
        config=scoped_cfg,
    )
