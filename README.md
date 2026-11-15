# YouTube RAG Chatbot ("Course Simplifier")

An intelligent, full-stack educational assistant that allows students to query specific YouTube lecture transcripts using Retrieval-Augmented Generation (RAG). Instructors can upload, chunk, embed, and manage transcripts directly into Pinecone.

---

## 🛠️ Architecture

- **Backend**: FastAPI, SQLAlchemy (PostgreSQL / SQLite), APScheduler (auto-cleans idle chats).
- **Embeddings & Vector Database**: HuggingFace `all-MiniLM-L6-v2` (with automatic GPU/CPU fallback), Pinecone Vector Database.
- **RAG Generation**: Google Gemini via LangChain (`ChatGoogleGenerativeAI`).
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide React, React-Markdown.

---

## 🚀 Getting Started

### 1. Backend Setup

1. **Activate Python Virtual Environment**:
   ```bash
   source myvenv/bin/activate
   ```

2. **Verify Environment Variables (`.env`)**:
   Ensure you have configured:
   ```env
   GEMINI_API_KEY=your_gemini_api_key
   PINECONE_API_KEY=your_pinecone_api_key
   SECRET_KEY=your_jwt_secret_key
   database_url=postgresql://username:password@localhost:5432/your_database
   ```

3. **Start the FastAPI Server**:
   ```bash
   uvicorn app:app --reload --port 8000
   ```
   - Interactive Swagger API docs will be at: [http://localhost:8000/docs](http://localhost:8000/docs)
   - API endpoints:
     - `POST /register`: Create a Student or Instructor account.
     - `POST /login`: OAuth2 login returning JWT.
     - `GET /me`: Authenticated user profile.
     - `POST /chat/`: Query lecture transcripts with context retrieval.
     - `GET /chat/sessions`: Retrieve past chat sessions for user.
     - `GET /chat/history/{session_id}`: Retrieve session chat message history.
     - `POST /Instructor/upload`: Upload transcript to Pinecone.
     - `PUT /Instructor/course/{course_id}/video/{video_id}`: Update video transcript.
     - `DELETE /Instructor/course/{course_id}/video/{video_id}`: Delete video embeddings.
     - `DELETE /admin/course/{course_id}`: Purge all vectors for a course.

---

### 2. Frontend Setup

1. **Navigate to the frontend folder**:
   ```bash
   cd frontend
   ```

2. **Install dependencies** (if not already installed):
   ```bash
   npm install
   ```

3. **Start the Vite development server**:
   ```bash
   npm run dev
   ```
   Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 🌟 Key Features & Views

### 1. Student / Learner Interface
- **Side-by-Side Learning**: Watch the YouTube video directly inside the app while asking questions to the AI assistant.
- **Markdown & Code Rendering**: Rich rendering for explanations, code blocks, lists, and formatted tables.
- **Session Switching**: Browse past sessions or start a new conversation anytime.

### 2. Instructor Studio
- **Transcript Upload**: Paste transcript text or load `.txt` / `.vtt` / `.srt` files directly. Automatically chunks text and stores 384-dimensional embeddings into Pinecone.
- **Update Transcript**: Modify and regenerate embeddings for updated lecture versions.
- **Delete Video**: Safely delete single video vector embeddings.

### 3. Admin Panel
- **Course Purge**: Clear all video vectors under a specific course ID with a confirmation safety guard.
