import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, status
from langchain_core.documents import Document

from app.Core.config import settings
from app.Services.Embedding_Generation import Repository
from app.Services.Text_Splitter import Textsplit
from app.Validation.DataValidation import VideoUpdate, VideoUpload

splitter = Textsplit()
repo = Repository()

router = APIRouter(prefix="/videos", tags=["videos"])


def require_admin_key(x_api_key: str | None = Header(None, alias="X-API-Key")):
    if not settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ADMIN_API_KEY is not configured on the server",
        )
    if not x_api_key or not secrets.compare_digest(x_api_key, settings.admin_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key",
        )


@router.post("/upload", dependencies=[Depends(require_admin_key)])
def upload_video(body: VideoUpload):
    doc = Document(
        page_content=body.transcript,
        metadata={
            "course_id": body.course_id,
            "video_id": body.video_id,
            "video_title": body.video_title,
        },
    )
    chunks = splitter.split(doc)
    result = repo.add_documents(chunks)
    return {
        "status": "success",
        "course_id": body.course_id,
        "video_id": body.video_id,
        "chunks_stored": result["chunks_stored"],
    }


@router.put("/{course_id}/{video_id}", dependencies=[Depends(require_admin_key)])
def update_video(course_id: str, video_id: str, body: VideoUpdate):
    try:
        matches = repo.find_video(course_id, video_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    title = matches[0].metadata.get("video_title", "Lecture Video")
    repo.delete_video(course_id, video_id)

    doc = Document(
        page_content=body.transcript,
        metadata={"course_id": course_id, "video_id": video_id, "video_title": title},
    )
    chunks = splitter.split(doc)
    result = repo.add_documents(chunks)
    return {
        "status": "success",
        "course_id": course_id,
        "video_id": video_id,
        "chunks_stored": result["chunks_stored"],
    }


@router.delete("/{course_id}/{video_id}", dependencies=[Depends(require_admin_key)])
def delete_video(course_id: str, video_id: str):
    try:
        repo.find_video(course_id, video_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    repo.delete_video(course_id, video_id)
    return {"status": "success", "message": f"Deleted video '{video_id}'"}


@router.delete("/{course_id}", dependencies=[Depends(require_admin_key)])
def delete_course(course_id: str):
    try:
        repo.delete_course(course_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    return {"status": "success", "message": f"Deleted course '{course_id}'"}
