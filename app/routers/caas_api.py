"""
Public-facing CaaS (Chatbot-as-a-Service) API v1.
Designed for programmatic B2B integration by external LMS and course platforms.
"""

import json
import torch
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from fastapi.responses import JSONResponse, StreamingResponse
from langchain_core.documents import Document
from pinecone.exceptions import PineconeException
from sqlalchemy.orm import Session

from app.Core.database import get_db
from app.Core.tenant_security import (
    get_api_key_or_instructor,
    get_chat_principal,
    TenantContext,
    ChatPrincipal,
)
from app.Model.model import add_data, get_history, Tenant
from app.Services.ChatGeneration import Basechat
from app.Services.Embedding_Generation import Repository
from app.Services.Text_Splitter import Textsplit
from app.Validation.DataValidation import (
    validate,
    Updatedata,
    Chat,
    ChatmessageResponse,
)

router = APIRouter(prefix="/api/v1", tags=["caas_api_v1"])

splitter = Textsplit()
repobj = Repository()
model = Basechat()


# ==========================================
# 1. Transcript & Course Ingestion (API Key)
# ==========================================


@router.post("/transcripts/upload")
def upload_transcript(
    file: validate,
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    """
    Programmatic lecture ingestion endpoint.
    Requires header: X-API-Key: caas_live_...
    """
    effective_tenant = (
        auth.tenant_id if auth.tenant_id != "default" else (file.tenant_id or "default")
    )

    document = Document(
        page_content=file.transcript,
        metadata={
            "video_id": file.video_id,
            "course_id": file.course_id,
            "video_title": file.video_title,
        },
    )

    try:
        newchunks = splitter.split(document)
    except ValueError as v:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(v))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )

    try:
        data = repobj.adddocuments(newchunks, tenant_id=effective_tenant)
    except torch.OutOfMemoryError as oom:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        raise HTTPException(detail=f"GPU memory exhausted: {str(oom)}", status_code=503)
    except Exception as e:
        raise HTTPException(
            detail=f"Ingestion error: {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "status": "success",
            "tenant_id": effective_tenant,
            "course_id": file.course_id,
            "video_id": file.video_id,
            "message": data["Message"],
        },
    )


@router.put("/transcripts/course/{course_id}/video/{video_id}")
def update_transcript(
    course_id: str,
    video_id: str,
    data: Updatedata,
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    effective_tenant = (
        auth.tenant_id if auth.tenant_id != "default" else (data.tenant_id or "default")
    )
    data.course_id = course_id
    data.video_id = video_id

    try:
        match = repobj.similarity_search(
            query=".",
            course_id=course_id,
            video_id=video_id,
            tenant_id=effective_tenant,
        )
    except ValueError as v:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(v))

    try:
        repobj.deletevideocourse(course_id, video_id, tenant_id=effective_tenant)
    except Exception as e:
        raise HTTPException(
            detail=f"Failed to replace existing video chunks: {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    newdocs = Document(
        page_content=data.transcript,
        metadata={
            "course_id": data.course_id,
            "video_id": data.video_id,
            "video_title": match[0].metadata.get("video_title", "Lecture Video"),
        },
    )

    try:
        newchunks = splitter.split(newdocs)
        data_res = repobj.adddocuments(newchunks, tenant_id=effective_tenant)
    except Exception as e:
        raise HTTPException(
            detail=f"Error re-indexing transcript: {str(e)}", status_code=500
        )

    return {
        "status": "success",
        "tenant_id": effective_tenant,
        "course_id": course_id,
        "video_id": video_id,
        "message": data_res["Message"],
    }


@router.delete("/transcripts/course/{course_id}/video/{video_id}")
def delete_transcript(
    course_id: str,
    video_id: str,
    tenant_id: str = Query("default"),
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    effective_tenant = auth.tenant_id if auth.tenant_id != "default" else tenant_id

    try:
        repobj.similarity_search(
            query=".",
            course_id=course_id,
            video_id=video_id,
            tenant_id=effective_tenant,
        )
    except ValueError as v:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(v))

    try:
        repobj.deletevideocourse(course_id, video_id, tenant_id=effective_tenant)
    except Exception as e:
        raise HTTPException(
            detail=f"Failed to delete transcript: {str(e)}", status_code=500
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "success",
            "message": f"Successfully deleted video {video_id} in course {course_id}",
        },
    )


@router.delete("/courses/{course_id}")
def purge_course(
    course_id: str,
    tenant_id: str = Query("default"),
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    effective_tenant = auth.tenant_id if auth.tenant_id != "default" else tenant_id

    try:
        repobj.deletecourse(course_id, tenant_id=effective_tenant)
    except ValueError:
        pass
    except Exception as e:
        raise HTTPException(
            detail=f"Failed to delete course: {str(e)}", status_code=500
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "success",
            "message": f"Course {course_id} purged from tenant namespace {effective_tenant}",
        },
    )


# ==========================================
# 2. Decoupled Chat Streaming & History
# ==========================================


@router.post("/chat/stream")
def caas_chat_stream(
    input: Chat,
    principal: ChatPrincipal = Depends(get_chat_principal),
    db: Session = Depends(get_db),
):
    effective_tenant = (
        principal.tenant_id if principal.is_external else (input.tenant_id or "default")
    )
    effective_user_id = principal.user_id
    effective_external_user_id = input.external_user_id or principal.external_user_id

    add_data(
        db=db,
        user_id=effective_user_id,
        role=principal.role,
        course_id=input.course_id,
        video_id=input.video_id,
        session_id=input.session_id,
        content=input.input,
        tenant_id=effective_tenant,
        external_user_id=effective_external_user_id,
    )

    def event_generator():
        accumulated_tokens = []
        try:
            for chunk in model.chat_stream(
                db=db,
                query=input.input,
                course_id=input.course_id,
                video_id=input.video_id,
                session_id=input.session_id,
                user_id=effective_user_id,
                tenant_id=effective_tenant,
                external_user_id=effective_external_user_id,
            ):
                accumulated_tokens.append(chunk)
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"

            full_response = "".join(accumulated_tokens)
            if full_response:
                add_data(
                    db=db,
                    user_id=effective_user_id,
                    course_id=input.course_id,
                    video_id=input.video_id,
                    session_id=input.session_id,
                    role="Assistant",
                    content=full_response,
                    tenant_id=effective_tenant,
                    external_user_id=effective_external_user_id,
                )

            yield "data: [DONE]\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/chat/history/{session_id}", response_model=List[ChatmessageResponse])
def caas_chat_history(
    session_id: str,
    principal: ChatPrincipal = Depends(get_chat_principal),
    db: Session = Depends(get_db),
):
    history = get_history(
        db=db,
        user_id=principal.user_id,
        session_id=session_id,
        tenant_id=principal.tenant_id,
        external_user_id=principal.external_user_id,
    )
    return list(reversed(history))


@router.get("/tenant/me")
def get_tenant_info(
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    return {
        "tenant_id": auth.tenant_id,
        "name": auth.name,
        "is_api_key": auth.is_api_key,
    }
