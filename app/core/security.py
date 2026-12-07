"""Security and Authentication Core Module.

Provides JWT generation, signature verification, and bcrypt password hashing primitives.
"""

from datetime import datetime, timedelta, timezone
import os
from typing import Any, Annotated
import bcrypt
from fastapi import Header, HTTPException, status
from jose import JWTError, jwt
from pydantic import BaseModel, Field

# JWT Configuration constants (override via JWT_SECRET_KEY in production)
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "mdis-super-secret-development-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours


class TokenPayload(BaseModel):
    """Standardized JWT payload schema."""

    sub: str = Field(..., description="User or subject identifier")
    tenant_id: str = Field(..., description="Tenant ID for multi-tenant isolation")
    role: str = Field(default="viewer", description="Role: viewer | editor | reviewer | admin")
    exp: datetime | None = None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify raw password against bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def get_password_hash(password: str) -> str:
    """Compute bcrypt hash of a password."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def create_access_token(
    subject: str,
    tenant_id: str,
    role: str = "viewer",
    expires_delta: timedelta | None = None,
) -> str:
    """Create a cryptographically signed JWT access token."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: dict[str, Any] = {
        "sub": subject,
        "tenant_id": tenant_id,
        "role": role,
        "exp": expire,
        "iat": now,
    }
    encoded_jwt = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> TokenPayload | None:
    """Decode and validate a JWT access token, returning parsed payload or None."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return TokenPayload(**payload)
    except JWTError:
        return None


def sanitize_tenant_id(tenant_id: str | None) -> str:
    """Sanitize tenant identifier to prevent path traversal and injection."""
    if not tenant_id:
        return "default-tenant"
    cleaned = "".join(c if c.isalnum() or c in "-_" else "_" for c in tenant_id.strip()).strip("_")
    return cleaned or "default-tenant"


async def get_current_tenant(
    authorization: Annotated[str | None, Header()] = None,
    x_tenant_id: Annotated[str | None, Header()] = None,
) -> str:
    """Resolve authenticated tenant from Bearer JWT if present, else sanitized X-Tenant-ID."""
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Authorization header format. Expected Bearer token.",
            )
        payload = decode_access_token(token)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token.",
            )
        return sanitize_tenant_id(payload.tenant_id)

    return sanitize_tenant_id(x_tenant_id)
