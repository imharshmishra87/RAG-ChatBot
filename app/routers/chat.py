import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.Core.database import get_db
from app.Model.model import add_data, get_history
from app.Services.ChatGeneration import BaseChat, VideoNotFoundError
from app.Validation.DataValidation import ChatMessageResponse, ChatRequest
from app.utils.ratelimit import limiter

chatbot = BaseChat()
router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/history/{session_id}", response_model=List[ChatMessageResponse])
def chat_history(session_id: str, db: Session = Depends(get_db)):
    rows = get_history(db=db, session_id=session_id)
    return list(reversed(rows))


@router.post("/")
@limiter.limit("20/minute")
def chat(request: Request, body: ChatRequest, db: Session = Depends(get_db)):
    add_data(
        db=db,
        course_id=body.course_id,
        video_id=body.video_id,
        session_id=body.session_id,
        role="user",
        content=body.input,
    )
    try:
        answer = chatbot.chat(
            db=db,
            query=body.input,
            course_id=body.course_id,
            video_id=body.video_id,
            session_id=body.session_id,
        )
    except VideoNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    add_data(
        db=db,
        course_id=body.course_id,
        video_id=body.video_id,
        session_id=body.session_id,
        role="assistant",
        content=answer,
    )
    return {"AI": answer}


@router.post("/stream")
@limiter.limit("20/minute")
def chat_stream(request: Request, body: ChatRequest, db: Session = Depends(get_db)):
    add_data(
        db=db,
        course_id=body.course_id,
        video_id=body.video_id,
        session_id=body.session_id,
        role="user",
        content=body.input,
    )

    def event_generator():
        chunks = []
        try:
            for chunk in chatbot.chat_stream(
                db=db,
                query=body.input,
                course_id=body.course_id,
                video_id=body.video_id,
                session_id=body.session_id,
            ):
                chunks.append(chunk)
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"

            full_answer = "".join(chunks)
            if full_answer:
                add_data(
                    db=db,
                    course_id=body.course_id,
                    video_id=body.video_id,
                    session_id=body.session_id,
                    role="assistant",
                    content=full_answer,
                )
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
