from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address
import hashlib


def get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def ip_key(request: Request) -> str:
    return f"ip:{get_client_ip(request)}"


def user_key(request: Request) -> str:
    uid = getattr(request.state, "user_id", None)
    if uid:
        return f"user:{uid}"

    token = None
    auth = request.headers.get("Authorization")
    if auth and "Bearer " in auth:
        token = auth.replace("Bearer ", "").strip()
    if not token:
        token = request.cookies.get("access_token")
    if not token:
        return ip_key(request)

    try:
        from jose import jwt
        from app.Core.config import settings

        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        sub = payload.get("sub")
        if sub:
            return f"user:{sub}"
    except Exception:
        pass

    return ip_key(request)


def tenant_key(request: Request) -> str:
    raw = request.headers.get("x-api-key", "")
    if not raw:
        auth = request.headers.get("authorization", "")
        if "caas_" in auth:
            raw = auth.replace("Bearer ", "").strip()
    if not raw:
        return ip_key(request)

    return "tenant:" + hashlib.sha256(raw.encode()).hexdigest()[:16]


def end_user_key(request: Request) -> str:
    eu = request.headers.get("x-end-user-id", "anon")
    return f"{tenant_key(request)}:eu:{eu[:64]}"


limiter = Limiter(
    key_func=ip_key,
    headers_enabled=True,
    strategy="moving-window",
    default_limits=["120/minute"],
    swallow_errors=True,
    in_memory_fallback_enabled=True,
)
