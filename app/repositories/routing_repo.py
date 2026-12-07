"""Repository for Persisting and Retrieving Document Routing Telemetry."""

from typing import Optional
from app.core.logging import get_logger
from app.routing.telemetry import DocumentRoutingReport

logger = get_logger("app.repositories.routing_repo")

# In-memory fast cache for active job telemetry, keyed by (tenant_id, document_id)
_TELEMETRY_CACHE: dict[str, DocumentRoutingReport] = {}


class RoutingRepository:
    """Data access repository for document routing telemetry with tenant isolation."""

    def save_report(self, report: DocumentRoutingReport, tenant_id: str = "default-tenant") -> None:
        """Persist routing report to tenant-scoped cache."""
        cache_key = f"{tenant_id}::{report.document_id}"
        _TELEMETRY_CACHE[cache_key] = report
        logger.info(f"Persisted routing telemetry for document {report.document_id} (tenant={tenant_id})")

    def get_report(self, document_id: str, tenant_id: str = "default-tenant") -> Optional[DocumentRoutingReport]:
        """Retrieve routing report by document ID and tenant ID."""
        cache_key = f"{tenant_id}::{document_id}"
        if cache_key in _TELEMETRY_CACHE:
            return _TELEMETRY_CACHE[cache_key]
        # Fallback for legacy single-key callers on default-tenant
        if tenant_id == "default-tenant":
            return _TELEMETRY_CACHE.get(document_id)
        return None

    def clear_cache(self) -> None:
        """Utility for test isolation."""
        _TELEMETRY_CACHE.clear()
