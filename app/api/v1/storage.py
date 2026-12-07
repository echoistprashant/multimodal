"""Tenant-Scoped Storage Serving API Endpoint."""

import mimetypes
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.security import get_current_tenant
from app.storage.s3 import get_storage_provider

router = APIRouter(prefix="/api/v1/storage", tags=["Storage"])


@router.get(
    "/{object_key:path}",
    summary="Fetch stored document or rendered page asset",
)
async def get_stored_object(
    object_key: str,
    tenant_id: Annotated[str, Depends(get_current_tenant)],
) -> Response:
    """Serve stored object bytes over HTTP while enforcing tenant ownership and traversal safety."""
    clean_key = object_key.lstrip("/\\")
    parts = clean_key.split("/")
    if len(parts) >= 2 and parts[0] == "tenants" and parts[1] != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied for cross-tenant storage object.",
        )

    storage = get_storage_provider()
    try:
        data = await storage.get_object(clean_key)
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Storage object not found.")

    media_type, _ = mimetypes.guess_type(clean_key)
    return Response(content=data, media_type=media_type or "application/octet-stream")
