# YouTube RAG Chatbot

A minimal, embeddable AI Teaching Assistant for online course videos. Drop one `<script>` tag onto any course website to let students ask questions grounded strictly in that lecture's transcript.

- **No end-user login bloat** — the host website owns student auth.
- **Locked-down write API** — uploading/updating/deleting transcripts requires `X-API-Key: <ADMIN_API_KEY>`.
- **Production docs hidden** — `/docs`, `/redoc`, and `/openapi.json` are disabled unless `ENABLE_DOCS=true`.
- **Lightweight deploy** — uses Google Gemini `gemini-embedding-001` (384-dim via Matryoshka truncation, no PyTorch & no extra Hugging Face token), running smoothly on Render's **512 MB free tier**.

---

## Project Structure

```text
app/
├── main.py                        # FastAPI app, CORS, rate limit, ENABLE_DOCS, mounts /app
├── scheduler.py                   # APScheduler job (cleans inactive chat sessions)
├── Core/
│   ├── config.py                  # Environment settings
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
```

---

## Embed on Any Course Page

```html
<script
  src="https://your-deployment-url/app/embed/widget.js"
  data-course="genai_bootcamp_2026"
  data-video="yt_rag_101"
  data-title="Building a YouTube RAG Chatbot"
  defer>
</script>
```

---

## API Overview

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/health` | None | Readiness probe |
| `POST` | `/chat/` | None (rate-limited 20/min) | Single-turn RAG reply |
| `POST` | `/chat/stream` | None (rate-limited 20/min) | Streaming SSE RAG reply |
| `GET` | `/chat/history/{session_id}` | None | Fetch chat history for a session |
| `POST` | `/videos/upload` | `X-API-Key` | Chunk, embed & store a lecture transcript |
| `PUT` | `/videos/{course_id}/{video_id}` | `X-API-Key` | Replace a lecture transcript |
| `DELETE` | `/videos/{course_id}/{video_id}` | `X-API-Key` | Delete one video's vectors |
| `DELETE` | `/videos/{course_id}` | `X-API-Key` | Delete all vectors for a course |

### Upload a Transcript (Example)

```bash
curl -X POST https://your-deployment-url/videos/upload \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $ADMIN_API_KEY" \
  -d '{
    "course_id": "genai_bootcamp_2026",
    "video_id": "yt_rag_101",
    "video_title": "Building a YouTube RAG Chatbot",
    "transcript": "<paste full lecture transcript (100+ chars)>"
  }'
```

---

## Local Setup

```bash
source myvenv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your keys
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000/` for the demo page, or `http://localhost:8000/docs` (when `ENABLE_DOCS=true`).

---

## Tests

```bash
python3 -m unittest tests/test_core.py -v
```

---

## Screenshots

*(Add screenshots of the Demo LMS page and previous Instructor/Admin console views here to showcase the full vision.)*

> Previous full multi-tenant / RBAC version is preserved in git history at commit `b750ae3`.
