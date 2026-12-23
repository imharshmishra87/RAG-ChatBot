from fastapi import Request
from slowapi import Limiter


def get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


limiter = Limiter(
    key_func=get_client_ip,
    strategy="moving-window",
    default_limits=["60/minute"],
    swallow_errors=True,
    in_memory_fallback_enabled=True,
)
