from app.Core.security import required_role
from pinecone.exceptions import PineconeException
from app.Services.Embedding_Generation import Repository
from fastapi import status, APIRouter, Depends, Query, Request, Header
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session
from app.Core.database import get_db
from app.Model.model import Tenant, User
from app.Validation.DataValidation import TenantCreate, TenantResponse
from app.Core.tenant_security import (
    generate_api_key,
    hash_api_key,
    TenantContext,
    get_optional_current_user,
)

# Class initialisation
repobj = Repository()

router = APIRouter(prefix="/admin", tags=["admin"])


def get_admin_or_tenant_key(
    request: Request,
    x_api_key: str | None = Header(None, alias="X-API-Key"),
    user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> TenantContext:
    api_key = x_api_key
    auth_header = request.headers.get("Authorization")
    if not api_key and auth_header and "caas_" in auth_header:
        api_key = auth_header.replace("Bearer ", "").strip()

    if api_key:
        hashed = hash_api_key(api_key)
        tenant = db.query(Tenant).filter(Tenant.api_key_hash == hashed).first()
        if not tenant:
            raise HTTPException(status_code=401, detail="Invalid API Key")
        return TenantContext(
            tenant_id=tenant.tenant_id,
            name=tenant.name,
            role="admin",
            is_api_key=True,
            tenant=tenant,
        )

    if user:
        if user.role.lower() == "admin":
            return TenantContext(
                tenant_id="default",
                name=user.email,
                role="admin",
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


@router.delete("/course/{course_id}")
def deletecourse(
    course_id: str,
    tenant_id: str = Query("default"),
    auth: TenantContext = Depends(get_admin_or_tenant_key),
):
    effective_tenant = auth.tenant_id if auth.tenant_id != "default" else tenant_id

    PROTECTED_COURSE = {"CRS-ML-2026-001"}
    if course_id in PROTECTED_COURSE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"'{course_id}' is a protected demo course and cannot be deleted. Feel free to create and delete your own custom test courses!",
        )

    try:
        repobj.deletecourse(course_id, tenant_id=effective_tenant)
    except ValueError as v:
        return JSONResponse(
            status_code=status.HTTP_200_OK, content="Successfully deleted"
        )
    except PineconeException as pe:
        raise HTTPException(
            detail=f"Failed to delete the video: {str(pe)}",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
    except Exception as e:
        raise HTTPException(
            detail=f"Internal Sever error occurred",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    return JSONResponse(status_code=status.HTTP_200_OK, content="Successfully deleted")


@router.post("/tenants", response_model=TenantResponse)
def create_tenant(
    data: TenantCreate,
    current_user: dict = Depends(required_role("admin")),
    db: Session = Depends(get_db),
):
    existing = db.query(Tenant).filter(Tenant.tenant_id == data.tenant_id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tenant '{data.tenant_id}' already exists",
        )

    raw_key, hashed_key = generate_api_key(prefix="caas_live_")
    new_tenant = Tenant(
        tenant_id=data.tenant_id,
        name=data.name,
        api_key_hash=hashed_key,
        allowed_domains=data.allowed_domains,
    )
    db.add(new_tenant)
    db.commit()
    db.refresh(new_tenant)

    return TenantResponse(
        id=new_tenant.id,
        tenant_id=new_tenant.tenant_id,
        name=new_tenant.name,
        allowed_domains=new_tenant.allowed_domains,
        api_key=raw_key,
        created_at=str(new_tenant.created_at),
    )


@router.get("/tenants")
def list_tenants(
    current_user: dict = Depends(required_role("admin")),
    db: Session = Depends(get_db),
):
    tenants = db.query(Tenant).all()
    return [
        {
            "id": t.id,
            "tenant_id": t.tenant_id,
            "name": t.name,
            "allowed_domains": t.allowed_domains,
            "created_at": str(t.created_at),
        }
        for t in tenants
    ]
