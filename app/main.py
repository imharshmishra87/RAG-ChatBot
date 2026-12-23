from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.Core.config import settings
from app.Core.database import engine, base
from app.scheduler import scheduler
from app.routers import admin, chat, instructor, auth, caas_api
from contextlib import asynccontextmanager
from sqlalchemy import text
from fastapi.staticfiles import StaticFiles
from app.utils.ratelimit import limiter
from slowapi.middleware import SlowAPIMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler


@asynccontextmanager
async def scheduler_func(app: FastAPI):
    try:
        base.metadata.create_all(bind=engine)
        if engine.dialect.name == "postgresql":
            with engine.connect() as conn:
                conn.execute(
                    text("ALTER TABLE chatmessages ALTER COLUMN user_id DROP NOT NULL;")
                )
                conn.execute(
                    text(
                        "ALTER TABLE chatmessages ADD COLUMN IF NOT EXISTS tenant_id VARCHAR DEFAULT 'default';"
                    )
                )
                conn.execute(
                    text(
                        "ALTER TABLE chatmessages ADD COLUMN IF NOT EXISTS external_user_id VARCHAR;"
                    )
                )
                conn.commit()
    except Exception as e:
        print(f"Database initialization warning: {e}")
    if not scheduler.running:
        print("Scheduler Started")
        scheduler.start()

    yield
    if scheduler.running:
        print("Scheduler Stopped")
        scheduler.shutdown(wait=False)


app = FastAPI(title="Course Simplifier", lifespan=scheduler_func)
app.mount("/app", StaticFiles(directory="widget", html=True), name="widget")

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
    origins.extend(
        [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(instructor.router)
app.include_router(admin.router)
app.include_router(auth.router)
app.include_router(caas_api.router)


@app.get("/")
def home():
    return {
        "Message": "Welcome To The Course Simplifier",
        "demo": "/app/external_lms_demo.html",
        "login": "/app/login.html",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {"status": "OK", "Version": "v1.0.0", "app": "AI ChatBot"}
