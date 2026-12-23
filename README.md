# YouTube RAG Chatbot — Embeddable Course Assistant (CaaS)

A multi-tenant Retrieval-Augmented Generation (RAG) chatbot designed to plug into **any online course platform or LMS** with a single `<script>` tag. Built with FastAPI, Pinecone, HuggingFace embeddings, Google Gemini, and PostgreSQL.

It ships with a **built-in demo LMS (`widget/`)** so you can showcase the full Student, Instructor, Admin, and 3rd-party embed experience without needing a separate course website.

---

## Architecture

- **Backend API:** FastAPI ([app/main.py](app/main.py)), SQLAlchemy (PostgreSQL / SQLite), APScheduler (cleans up idle chat sessions every 15 minutes), `slowapi` rate limiting.
- **Embeddings & Vector DB:** HuggingFace `sentence-transformers/all-MiniLM-L6-v2` (384-dim, CPU/GPU auto-fallback) + Pinecone Serverless with **per-tenant namespaces**.
- **LLM Generation:** Google Gemini via LangChain (`ChatGoogleGenerativeAI`), configurable via `GEMINI_MODEL`.
- **Auth & Multi-Tenancy:**
  - Internal RBAC (`Student`, `Instructor`, `Admin`) using bcrypt + JWT access tokens + HttpOnly refresh cookies.
  - External LMS CaaS integration (`/api/v1/*`) using SHA-256-hashed `caas_live_*` API keys for transcript ingestion and `X-Tenant-ID` for decoupled student chat.
- **Frontend & Embed SDK (`widget/`):** Mounted directly by FastAPI at `/app` — zero separate frontend build step required.

---

## Live Views (Served at `/app`)

Once running, open:

| View | Path | Purpose |
|---|---|---|
| **External LMS Demo (Embed Showcase)** | `/app/external_lms_demo.html` | Simulates a 3rd-party course site embedding the chatbot with 1 `<script>` tag |
| **Login Gateway** | `/app/login.html` | Role-based sign-in for Student, Instructor, and Admin |
| **Student LMS** | `/app/courses.html` | Course player with side-by-side RAG assistant |
| **Instructor Studio** | `/app/instructor.html` | Upload, update, and delete lecture transcripts (auto-chunked & indexed in Pinecone) |
| **Admin Console** | `/app/admin.html` | Manage tenants, generate `caas_live_*` API keys, and purge course vectors |
| **Interactive API Docs** | `/docs` | Swagger UI for all endpoints |
| **Health Check** | `/health` | Readiness probe for deployment platforms |

---

## Embed on Any Course Website (1-Line Integration)

```html
<script
  src="https://your-deployment-url/app/embed/widget.js"
  data-tenant="default"
  data-course="genai_bootcamp_2026"
  data-video="yt_rag_course_101"
  data-title="Building a YouTube RAG Chatbot with FastAPI"
  defer>
</script>
```

The widget automatically infers the backend API URL from the script origin (override with `data-api-base` if hosted separately).

---

## Local Setup

1. **Create / activate virtualenv and install dependencies:**
   ```bash
   source myvenv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure `.env`** (see [.env.example](.env.example)):
   ```env
   GEMINI_API_KEY=your_gemini_api_key
   PINECONE_API_KEY=your_pinecone_api_key
   SECRET_KEY=your_long_random_secret
   database_url=postgresql://username:password@localhost:5432/youtube_rag
   ```

3. **Start the server:**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   Open [http://localhost:8000/app/external_lms_demo.html](http://localhost:8000/app/external_lms_demo.html) or [http://localhost:8000/docs](http://localhost:8000/docs).

---

## Deploy (Docker / Render)

This repo includes a production [Dockerfile](Dockerfile) (using CPU-only PyTorch to stay lightweight) and a [render.yaml](render.yaml) Blueprint:

1. Commit and push your branch to GitHub.
2. On **Render** (or Railway / Fly.io):
   - **New → Blueprint** (for Render, detects `render.yaml`) or **New → Web Service → Docker**.
   - Set environment variables: `GEMINI_API_KEY`, `PINECONE_API_KEY`, `DATABASE_URL` (e.g., from Neon/Supabase/Render Postgres — `postgres://` is normalized automatically), and `SECRET_KEY`.
   - Deploy and verify `https://<your-app>/health` returns `{"status": "OK", ...}`.
3. Share `https://<your-app>/app/external_lms_demo.html` as your live resume demo link.

> **Note:** On low-memory free tiers (512 MB RAM), loading `sentence-transformers/all-MiniLM-L6-v2` with PyTorch can approach memory limits. If a deploy hits OOM, consider a 1–2 GB plan (e.g., Railway / Fly.io / Hugging Face Spaces CPU Basic with 16 GB RAM).

---

## Running Tests

```bash
# Frontend widget & catalog logic tests (Node.js)
node tests/test_widget_logic.mjs

# Backend integration tests (requires configured DB + demo users + Pinecone)
python3 -m unittest tests/test_auth_tokens.py tests/test_caas_integration.py
```

---

## Showcase Tip: No Own Course Site or Videos?

You don't need either to demo this professionally:
1. Pick 2–3 **public, educational YouTube lectures** (e.g., CS50, MIT OpenCourseWare, freeCodeCamp, 3Blue1Brown).
2. Grab their transcript text and upload them via **Instructor Studio** (`/app/instructor.html`) or `POST /api/v1/transcripts/upload`.
3. Update the YouTube `<iframe>` URL in `widget/external_lms_demo.html` (and playlist IDs) to match those lectures.
4. Now recruiters can watch a real public lecture right next to your live, citation-bounded AI Teaching Assistant embedded via a single `<script>` tag.
