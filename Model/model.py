from Core.database import base
from sqlalchemy import Integer, String, Column, ForeignKey, Text, DateTime
from datetime import datetime
from sqlalchemy.orm import Session, relationship
from typing import Optional


class User(base):

    __tablename__ = "user"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hash = Column(String)
    role = Column(String, default="instructor")
    messages = relationship("ChatMessages", back_populates="user")


class Tenant(base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    api_key_hash = Column(String, nullable=False)
    allowed_domains = Column(String, default="*")
    created_at = Column(DateTime, default=datetime.now)


class ChatMessages(base):
    __tablename__ = "chatmessages"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, index=True, default="default", nullable=False)
    user_id = Column(Integer, ForeignKey("user.id"), nullable=True)
    external_user_id = Column(String, index=True, nullable=True)
    course_id = Column(String, index=True, nullable=False)
    video_id = Column(String, index=True, nullable=False)
    session_id = Column(String, index=True, nullable=False)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    user = relationship("User", back_populates="messages")


def add_data(
    db: Session,
    user_id: Optional[int] = None,
    course_id: str = "",
    video_id: str = "",
    session_id: str = "",
    role: str = "Student",
    content: str = "",
    tenant_id: str = "default",
    external_user_id: Optional[str] = None,
):
    new_messages = ChatMessages(
        user_id=user_id,
        tenant_id=tenant_id or "default",
        external_user_id=external_user_id,
        course_id=course_id,
        session_id=session_id,
        video_id=video_id,
        role=role,
        content=content,
    )
    db.add(new_messages)
    db.commit()
    db.refresh(new_messages)
    return new_messages


def get_history(
    db: Session,
    user_id: Optional[int] = None,
    session_id: str = "",
    tenant_id: str = "default",
    external_user_id: Optional[str] = None,
):
    query = db.query(ChatMessages).filter(ChatMessages.session_id == session_id)
    if user_id is not None:
        query = query.filter(ChatMessages.user_id == user_id)
    else:
        query = query.filter(ChatMessages.tenant_id == (tenant_id or "default"))
        if external_user_id is not None:
            query = query.filter(ChatMessages.external_user_id == external_user_id)

    history = (
        query.order_by(ChatMessages.id.desc())
        .limit(20)
        .all()
    )

    return history
