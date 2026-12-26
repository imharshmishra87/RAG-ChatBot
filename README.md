<div align="center">

# YouTube RAG Chatbot

**An embeddable AI Teaching Assistant grounded strictly in your course video transcripts.**

Drop a single `<script>` tag onto any course webpage to give students real-time, lecture-scoped answers via Server-Sent Events (SSE) — with built-in prompt-injection defense and zero end-user login bloat.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-RAG-1C3C3C)
![Pinecone](https://img.shields.io/badge/Pinecone-Serverless%20(384--dim)-000000)
![Gemini](https://img.shields.io/badge/Google%20Gemini-Chat%20%26%20Embeddings-4285F4?logo=google&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Render%20Free%20Tier-2496ED?logo=docker&logoColor=white)

**[Live Demo](https://youtube-rag-chatbot-brdu.onrender.com/app/external_lms_demo.html)**

> *Note: Hosted on Render's free tier — if the app is sleeping after 15 minutes of inactivity, the first load may take ~50 seconds to wake up.*

</div>

---

## Screenshots

### Course Page with Embedded AI Lecture Tutor
Side-by-side lecture player, syllabus switcher, and floating AI tutor widget loaded via a single `<script>` tag.

![Demo course page with embedded YouTube RAG chatbot](docs/screenshots/demo-lms.png)

### Prompt-Injection Defense & Lecture Grounding
The assistant strictly ignores override/privilege-escalation prompts and stays bounded to the active video's transcript context.

<p align="center">
  <img src="docs/screenshots/chatbot_interface.png" alt="AI Lecture Tutor blocking a prompt-injection attempt" width="380" />
</p>

### Clean, Minimal REST API (Swagger UI)
Shown below with `ENABLE_DOCS=true` locally. In production, `/docs`, `/redoc`, and `/openapi.json` return `404` by default.

![FastAPI Swagger UI showing chat, videos, and health endpoints](docs/screenshots/apis.png)

---

## Key Highlights

- **1-Line Embeddable Widget** — integrate on any course page with `<script src=".../app/embed/widget.js">`; automatically infers API origin and supports live lesson switching.
- **Grounded RAG + SSE Streaming** — chunks lecture transcripts (`800` chars / `200` overlap), retrieves via Pinecone MMR filtered strictly by `course_id` and `video_id`, and streams responses from Google Gemini.
- **Prompt-Injection Guardrails** — bounded system prompt isolates transcript data and student queries, refusing role overrides and off-topic questions.
- **Lightweight Cloud Deployment** — uses **Google Gemini `gemini-embedding-001`** with `384`-dim Matryoshka truncation (zero PyTorch in Docker), fitting comfortably inside Render's **512 MB free tier**.
- **Simple, Hardened Security** — no unnecessary end-user login; write endpoints require constant-time `X-API-Key` validation (`ADMIN_API_KEY`), chat routes are IP rate-limited (`20/min` via `slowapi`), OpenAPI docs are hidden in production (`ENABLE_DOCS=false`), and `Referrer-Policy: strict-origin-when-cross-origin` prevents YouTube embed Error 153.
- **Auto Cleanup** — APScheduler purges inactive chat sessions older than 15 minutes from PostgreSQL/SQLite.

---

## Embed on Any Course Page

```html
<script
  src="https://youtube-rag-chatbot-brdu.onrender.com/app/embed/widget.js"
  data-course="system_design_2026"
  data-video="redis_architecture_01"
  data-title="Complete System Design Crash Course"
  defer>
</script>
```

---

## API Overview

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/health` | None | Readiness probe |
| `POST` | `/chat/` | None (20/min IP limit) | Single-turn RAG reply |
| `POST` | `/chat/stream` | None (20/min IP limit) | Streaming SSE RAG reply |
| `GET` | `/chat/history/{session_id}` | None | Fetch chat history for a session |
| `POST` | `/videos/upload` | `X-API-Key` | Chunk, embed & store a lecture transcript |
| `PUT` | `/videos/{course_id}/{video_id}` | `X-API-Key` | Replace a lecture transcript |
| `DELETE` | `/videos/{course_id}/{video_id}` | `X-API-Key` | Delete one video's vectors |
| `DELETE` | `/videos/{course_id}` | `X-API-Key` | Delete all vectors for a course |

### Upload a Transcript (Example)

```bash
curl -X POST https://youtube-rag-chatbot-brdu.onrender.com/videos/upload \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $ADMIN_API_KEY" \
  -d '{
    "course_id": "system_design_2026",
    "video_id": "redis_architecture_01",
    "video_title": "Redis Architecture & System Design",
    "transcript": "<paste full lecture transcript (100+ chars)>"
  }'
```

---

## Project Structure

```text
app/
├── main.py                        # FastAPI app, CORS, rate limit, Referrer-Policy, ENABLE_DOCS, mounts /app
├── scheduler.py                   # APScheduler job (cleans inactive chat sessions)
├── Core/
│   ├── config.py                  # Environment settings (pydantic-settings)
│   └── database.py                # SQLAlchemy engine & session
├── Model/model.py                 # Single ChatMessages table + history helpers
├── Validation/DataValidation.py   # Request/response Pydantic schemas
├── Vectordb/pinecone_config.py    # Gemini 384-dim embeddings + Pinecone singleton
├── Services/
│   ├── Text_Splitter.py           # RecursiveCharacterTextSplitter (800 / 200)
│   ├── Embedding_Generation.py    # Pinecone add / search / delete helpers
│   ├── ChatGeneration.py          # System prompt + MMR retriever + Gemini chat/stream
│   └── cleanup.py                 # Deletes chats idle > 15 minutes
├── routers/
│   ├── chat.py                    # POST /chat/, POST /chat/stream, GET /chat/history/{session_id}
│   └── videos.py                  # Upload/update/delete transcripts (X-API-Key protected)
└── utils/ratelimit.py             # IP rate limiting (slowapi)

widget/
├── index.html                     # Redirects to external_lms_demo.html
├── external_lms_demo.html         # Demo course page with video switcher + embedded chatbot
└── embed/widget.js                # 1-line drop-in embeddable chatbot SDK

docs/screenshots/                  # README screenshots
tests/test_core.py                 # Self-contained unit & API smoke tests
```

---

## Local Setup

```bash
source myvenv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in GEMINI_API_KEY, PINECONE_API_KEY, ADMIN_API_KEY, database_url
uvicorn app.main:app --reload --port 8000
```

- Demo page: `http://127.0.0.1:8000/`
- Swagger UI (with `ENABLE_DOCS=true`): `http://127.0.0.1:8000/docs`

### Running Tests

```bash
python3 -m unittest tests/test_core.py -v
```

---

## Deployment (Render Free Tier)

1. Provision a free PostgreSQL database on [Neon](https://neon.tech) or Supabase.
2. Deploy with [render.yaml](render.yaml) (Docker, Free plan, health check `/health`).
3. Set `GEMINI_API_KEY`, `PINECONE_API_KEY`, `DATABASE_URL`, and `ADMIN_API_KEY` (leave `ENABLE_DOCS=false`).
4. Upload your lecture transcripts via `POST /videos/upload` with `X-API-Key`.

> Previous full multi-tenant / RBAC version is preserved in git history at commit `b750ae3`.
