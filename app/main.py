from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.Core.config import settings
from app.Core.database import base, engine
from app.routers import chat, videos
from app.scheduler import scheduler
from app.utils.ratelimit import limiter


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        base.metadata.create_all(bind=engine)
    except Exception as e:
        print(f"Database initialization warning: {e}")
    if not scheduler.running:
        scheduler.start()
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)


# Docs (/docs, /redoc, /openapi.json) are hidden by default in production.
# Set ENABLE_DOCS=true in your local .env when uploading transcripts or debugging.
app = FastAPI(
    title="YouTube RAG Chatbot",
    lifespan=lifespan,
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
if settings.cors_origins:
    origins.extend([o.strip() for o in settings.cors_origins.split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_referrer_policy(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response

app.include_router(chat.router)
app.include_router(videos.router)
app.mount("/app", StaticFiles(directory="widget", html=True), name="widget")


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse(url="/app/external_lms_demo.html")


@app.get("/health")
def health():
    return {"status": "OK", "version": "2.0.0", "app": "YouTube RAG Chatbot"}
