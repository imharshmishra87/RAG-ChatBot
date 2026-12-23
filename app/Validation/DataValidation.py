from pydantic import BaseModel, ConfigDict, Field


class VideoUpload(BaseModel):
    course_id: str = Field(min_length=1, examples=["genai_bootcamp_2026"])
    video_id: str = Field(min_length=1, examples=["yt_rag_101"])
    video_title: str = Field(min_length=1, examples=["Building a YouTube RAG Chatbot"])
    transcript: str = Field(min_length=100, description="Full lecture transcript text")


class VideoUpdate(BaseModel):
    transcript: str = Field(min_length=100, description="Updated lecture transcript")


class ChatRequest(BaseModel):
    input: str = Field(min_length=1, max_length=2000)
    course_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    session_id: str = Field(min_length=1, max_length=128)


class ChatMessageResponse(BaseModel):
    id: int
    session_id: str
    role: str
    content: str

    model_config = ConfigDict(from_attributes=True)
