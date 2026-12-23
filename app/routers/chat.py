from typing import List
import json
from app.Validation.DataValidation import Chat, ChatmessageResponse
from fastapi import FastAPI, status, APIRouter, Depends
from fastapi.responses import StreamingResponse
from fastapi.exceptions import HTTPException
from app.Services.ChatGeneration import Basechat, VideoNotFoundError
from app.Core.security import get_current_user
from app.Core.tenant_security import get_chat_principal, ChatPrincipal
from app.Model.model import add_data, get_history, ChatMessages
from sqlalchemy.orm import Session
from app.Core.database import get_db

# Class initialisation
model = Basechat()

router = APIRouter(prefix="/chat", tags=["chat_bot"])


@router.get("/sessions")
def get_user_sessions(
    current_user=Depends(get_current_user), db: Session = Depends(get_db)
):
    rows = (
        db.query(ChatMessages.session_id, ChatMessages.course_id, ChatMessages.video_id)
        .filter(ChatMessages.user_id == current_user.id)
        .distinct()
        .all()
    )
    return [{"session_id": r[0], "course_id": r[1], "video_id": r[2]} for r in rows]


@router.get("/history/{session_id}", response_model=List[ChatmessageResponse])
def get_chat_history(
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


@router.post("/")
def chat(
    input: Chat,
    principal: ChatPrincipal = Depends(get_chat_principal),
    db: Session = Depends(get_db),
):
    # Chat generation: performs semantic search filtered by tenant_id, course_id, and video_id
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

    try:
        result = model.chat(
            db=db,
            query=input.input,
            course_id=input.course_id,
            video_id=input.video_id,
            session_id=input.session_id,
            user_id=effective_user_id,
            tenant_id=effective_tenant,
            external_user_id=effective_external_user_id,
        )

        add_data(
            db=db,
            user_id=effective_user_id,
            course_id=input.course_id,
            video_id=input.video_id,
            session_id=input.session_id,
            role="Assistant",
            content=result["AImessage"],
            tenant_id=effective_tenant,
            external_user_id=effective_external_user_id,
        )

        return {"AI": result["AImessage"]}
    except VideoNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)
        )


@router.post("/stream")
def chat_stream(
    input: Chat,
    principal: ChatPrincipal = Depends(get_chat_principal),
    db: Session = Depends(get_db),
):
    effective_tenant = (
        principal.tenant_id if principal.is_external else (input.tenant_id or "default")
    )
    effective_user_id = principal.user_id
    effective_external_user_id = input.external_user_id or principal.external_user_id

    # 1. Save user query to DB immediately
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

            # 2. Save completed AI message to database once stream completes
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
