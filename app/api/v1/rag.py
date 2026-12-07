"""Multimodal Hybrid Search & RAG Q&A API Endpoints."""

from typing import Annotated, List
from fastapi import APIRouter, Depends

from app.core.security import get_current_tenant
from app.pipeline.stage7_index_worker import get_global_vector_store
from app.rag.embed_schema import VectorSearchResult
from app.rag.qa_engine import RAGAnswerGenerator
from app.rag.qa_schema import RAGAnswerResponse, RAGQueryRequest
from app.rag.retriever import HybridRetriever

router = APIRouter(prefix="/api/v1/rag", tags=["Multimodal RAG"])


@router.post(
    "/search",
    response_model=List[VectorSearchResult],
    summary="Hybrid dense + BM25 multimodal document search",
)
def hybrid_search(
    request: RAGQueryRequest,
    tenant_id: Annotated[str, Depends(get_current_tenant)],
) -> List[VectorSearchResult]:
    """Search indexed text, table rows, and figure captions with authenticated tenant isolation."""
    effective_tenant = tenant_id if tenant_id != "default-tenant" else request.tenant_id
    retriever = HybridRetriever(vector_store=get_global_vector_store())
    return retriever.retrieve(
        query=request.query,
        tenant_id=effective_tenant,
        top_k=request.top_k,
        document_id=request.document_id,
        modality=request.modality,
    )


@router.post(
    "/query",
    response_model=RAGAnswerResponse,
    summary="Grounded Multimodal RAG Question Answering with Visual Citations",
)
def rag_query(
    request: RAGQueryRequest,
    tenant_id: Annotated[str, Depends(get_current_tenant)],
) -> RAGAnswerResponse:
    """Answer questions across indexed documents with page numbers and [x0, y0, x1, y1] citations."""
    effective_tenant = tenant_id if tenant_id != "default-tenant" else request.tenant_id
    scoped_req = RAGQueryRequest(
        query=request.query,
        tenant_id=effective_tenant,
        document_id=request.document_id,
        modality=request.modality,
        top_k=request.top_k,
    )
    retriever = HybridRetriever(vector_store=get_global_vector_store())
    engine = RAGAnswerGenerator(retriever=retriever)
    return engine.answer_query(scoped_req)
