from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import Session

from app.Core.database import base


class ChatMessages(base):
    __tablename__ = "chatmessages"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(String, index=True, nullable=False)
    video_id = Column(String, index=True, nullable=False)
    session_id = Column(String, index=True, nullable=False)
    role = Column(String, nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)


def add_data(
    db: Session,
    course_id: str,
    video_id: str,
    session_id: str,
    role: str,
    content: str,
):
    message = ChatMessages(
        course_id=course_id,
        video_id=video_id,
        session_id=session_id,
        role=role,
        content=content,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_history(db: Session, session_id: str, limit: int = 20):
    return (
        db.query(ChatMessages)
        .filter(ChatMessages.session_id == session_id)
        .order_by(ChatMessages.id.desc())
        .limit(limit)
        .all()
    )
