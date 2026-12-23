from app.Validation.DataValidation import (
    validate,
    Updatedata,
)
from pinecone.exceptions import PineconeException
from app.Core.tenant_security import get_api_key_or_instructor, TenantContext
from app.Services.Text_Splitter import Textsplit
from app.Services.Embedding_Generation import Repository
from fastapi import status, APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
from langchain_core.documents import Document
from app.Services.ChatGeneration import Basechat
import torch

# Class initialisation
splitter = Textsplit()
repobj = Repository()
model = Basechat()

"""Only For Demo To The Recruiter"""


def isexist(course_id: str | None, video_id: str | None):
    PROTECTED_COURSE = {"CRS-ML-2026-001"}
    PROTECTED_VIDEO = {"VID-ML-LR-001"}
    if course_id in PROTECTED_COURSE or video_id in PROTECTED_VIDEO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can not delete a protected course or a video",
        )


router = APIRouter(prefix="/Instructor", tags=["instructor"])


@router.post("/upload")
def uploadfile(
    file: validate,
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    # This method is mainly responsible for uploading the transcripts -> Chunking it -> Further storing it as an embedding in the database.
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
        # Split documents into chunks using recurrsive character text splitter
    except ValueError as v:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(v))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )

    try:
        data = repobj.adddocuments(newchunks, tenant_id=effective_tenant)
        # Adding those chunks into database by first converting them into embeddings

    except torch.OutOfMemoryError as oom:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        raise HTTPException(
            detail=f"Server GPU memory exhausted processing this request. Try smaller inputs.{str(oom)}",
            status_code=503,
        )
    except RuntimeError as r:
        raise HTTPException(
            detail=str(r), status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    except ValueError as v:
        raise HTTPException(detail=str(v), status_code=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        raise HTTPException(
            detail=f"Internal Server error: {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return JSONResponse(status_code=200, content=data["Message"])


@router.delete("/course/{course_id}/video/{video_id}")
def deletevideo(
    course_id: str,
    video_id: str,
    tenant_id: str = Query("default"),
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    # Mainly responsible for deleting the course video transcript
    effective_tenant = auth.tenant_id if auth.tenant_id != "default" else tenant_id

    isexist(None, video_id)

    try:
        repobj.similarity_search(
            query=".",
            course_id=course_id,
            video_id=video_id,
            tenant_id=effective_tenant,
        )
        # responsible for checking whether if the course or video exist in the database.
    except ValueError as v:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(v))

    try:
        repobj.deletevideocourse(course_id, video_id, tenant_id=effective_tenant)
        # Deletes the course video using the filter method

    except PineconeException as pe:
        raise HTTPException(
            detail=f"Failed to delete the video: {str(pe)}",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
    except Exception as e:
        raise HTTPException(
            detail=f"Internal Sever error occurred : {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    return JSONResponse(status_code=status.HTTP_200_OK, content="Successfully deleted")


@router.put("/course/{course_id}/video/{video_id}")
def update(
    course_id: str,
    video_id: str,
    data: Updatedata,
    auth: TenantContext = Depends(get_api_key_or_instructor),
):
    # Mainly responsible for updating the video transcript
    effective_tenant = (
        auth.tenant_id if auth.tenant_id != "default" else (data.tenant_id or "default")
    )

    data.course_id = course_id
    data.video_id = video_id
    isexist(course_id, video_id)

    try:
        match = repobj.similarity_search(
            query=".",
            course_id=course_id,
            video_id=video_id,
            tenant_id=effective_tenant,
        )
        # responsible for checking whether if the course or video exist in the database
    except ValueError as v:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(v))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )

    try:
        repobj.deletevideocourse(
            data.course_id, data.video_id, tenant_id=effective_tenant
        )
    except PineconeException as pe:
        raise HTTPException(
            detail=f"Failed to delete the video: {str(pe)}",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
    except Exception as e:
        raise HTTPException(
            detail=f"Internal Sever error occurred : {str(e)}",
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
    except ValueError as v:
        raise HTTPException(status_code=404, detail=str(v))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    try:
        data_res = repobj.adddocuments(newchunks, tenant_id=effective_tenant)
    except torch.OutOfMemoryError as oom:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        raise HTTPException(
            detail="Server GPU memory exhausted processing this request. Try smaller inputs.",
            status_code=503,
        )
    except RuntimeError as r:
        raise HTTPException(detail=str(r), status_code=500)
    except ValueError as v:
        raise HTTPException(detail=str(v), status_code=400)
    except Exception as e:
        raise HTTPException(detail=f"Internal Server error: {str(e)}", status_code=500)

    return {"Status": "Success", "Message": data_res["Message"]}
