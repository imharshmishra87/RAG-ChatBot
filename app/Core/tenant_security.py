import hashlib
import secrets
from typing import Optional
from fastapi import Request, Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session

from app.Core.config import settings
from app.Core.database import get_db
from app.Model.model import Tenant, User

oauth_scheme = OAuth2PasswordBearer(tokenUrl="login", auto_error=False)


def generate_api_key(prefix: str = "caas_live_") -> tuple[str, str]:
    """
    Generates a secure API key and its SHA-256 hash.
    Returns: (raw_key, hashed_key)
    """
    raw_token = secrets.token_hex(24)
    raw_key = f"{prefix}{raw_token}"
    hashed_key = hash_api_key(raw_key)
    return raw_key, hashed_key


def hash_api_key(api_key: str) -> str:
    """Hashes an API key using SHA-256."""
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


class TenantContext:
    def __init__(
        self,
        tenant_id: str,
        name: str = "",
        role: str = "instructor",
        user_id: Optional[int] = None,
        is_api_key: bool = False,
        tenant: Optional[Tenant] = None,
    ):
        self.tenant_id = tenant_id
        self.name = name
        self.role = role
        self.user_id = user_id
        self.is_api_key = is_api_key
        self.tenant = tenant


class ChatPrincipal:
    def __init__(
        self,
        user_id: Optional[int] = None,
        role: str = "Student",
        tenant_id: str = "default",
        external_user_id: Optional[str] = None,
        is_external: bool = False,
    ):
        self.user_id = user_id
        self.role = role
        self.tenant_id = tenant_id
        self.external_user_id = external_user_id
        self.is_external = is_external


def get_optional_current_user(
    request: Request,
    token_from_docs: Optional[str] = Depends(oauth_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    token = request.cookies.get("access_token")
    if not token and token_from_docs:
        token = token_from_docs
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.replace("Bearer ", "").strip()

    if not token or token.startswith("caas_"):
        return None

    try:
        payload = jwt.decode(
            token=token,
            key=settings.secret_key,
            algorithms=[settings.algorithm],
        )
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return db.query(User).filter(User.id == int(user_id)).first()
    except (JWTError, ValueError):
        return None


def get_api_key_or_instructor(
    request: Request,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> TenantContext:
    """
    Authenticates requests for course and transcript management:
    1. Checks X-API-Key or Bearer caas_* header against the Tenant database.
    2. Fallback: Checks session / JWT bearer token for internal Instructor or Admin users.
    """
    api_key = x_api_key
    auth_header = request.headers.get("Authorization")
    if not api_key and auth_header and "caas_" in auth_header:
        api_key = auth_header.replace("Bearer ", "").strip()

    if api_key:
        hashed = hash_api_key(api_key)
        tenant = db.query(Tenant).filter(Tenant.api_key_hash == hashed).first()
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API Key",
            )
        return TenantContext(
            tenant_id=tenant.tenant_id,
            name=tenant.name,
            role="instructor",
            user_id=None,
            is_api_key=True,
            tenant=tenant,
        )

    if user:
        if user.role.lower() in ("instructor", "admin"):
            return TenantContext(
                tenant_id="default",
                name=user.email,
                role=user.role,
                user_id=user.id,
                is_api_key=False,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access this route",
            )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing authentication cookies",
    )


def get_chat_principal(
    request: Request,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ChatPrincipal:
    """
    Authenticates chat participants:
    1. If internal user JWT / cookie is supplied, resolves to the authenticated User.
    2. If X-Tenant-ID header (or query param) is present, validates tenant and allows external student.
    3. If neither is present, enforces internal user login (raising 401 if unauthenticated).
    """
    tenant_param = x_tenant_id or request.query_params.get("tenant_id")

    if user:
        return ChatPrincipal(
            user_id=user.id,
            role=user.role,
            tenant_id=tenant_param or "default",
            is_external=False,
        )

    if tenant_param:
        if tenant_param != "default":
            tenant = db.query(Tenant).filter(Tenant.tenant_id == tenant_param).first()
            if not tenant:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Tenant '{tenant_param}' not found",
                )
        return ChatPrincipal(
            user_id=None,
            role="Student",
            tenant_id=tenant_param,
            is_external=True,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing authentication cookies or Bearer token",
    )
