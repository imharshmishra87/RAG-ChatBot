# Embeddable AI Course Assistant Widget

A lightweight, accessible, and responsive vanilla JavaScript frontend for the YouTube RAG Course Assistant. It can be embedded alongside course video players on any Learning Management System (LMS) using an `<iframe>`.

---

## 1. Multi-Page Architecture & Directory Structure

The frontend consists of 4 independent role-based pages:

```text
widget/
├── login.html            # Page 1: Standalone Login Gateway with automatic role-based redirect
├── courses.html          # Page 2: Student LMS View (Video Player + Scoped AI Chat Assistant)
├── instructor.html       # Page 3: Instructor Studio (Upload, Update, and Delete Lecture Transcripts)
├── admin.html            # Page 4: Admin Governance Console (Purge Course Catalogs & RBAC Audits)
├── demo.html             # Multi-Page Entrypoint Router (redirects based on active session)
├── index.html            # Embeddable Iframe Assistant Widget
├── config.example.js     # Public frontend configuration template
├── css/
│   └── style.css         # Responsive styling & WCAG 2.2 AA accessibility tokens
└── js/
    ├── app.js            # Main application bootstrap and DOM event handling
    ├── api.js            # FastAPI client adapter (POST /chat/stream, /chat/, auth)
    ├── chat.js           # Safe message rendering, auto-scroll, and UI states
    ├── config.js         # Active runtime configuration
    └── context.js        # LMS query parameter extraction & session UUID management
```

---

## 2. Configuration (`widget/js/config.js`)

```javascript
export const config = {
  apiBaseUrl: "http://127.0.0.1:8000",
  assistantName: "Course Assistant",
  environment: "development",
  requestTimeoutMs: 35000,
  fallbackCourseId: "genai bootcamp 2026",
  fallbackVideoId: "yt rag course 101",
  enableMockFallbackInDev: false
};
```

---

## 3. How to Run Locally

You can serve the `widget/` directory using Python's built-in HTTP server or any static file server on port `5173` or `3000` (which match the backend CORS origins in `app.py`):

```bash
# Terminal 1: Start FastAPI backend (if not already running)
./myvenv/bin/uvicorn app:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: Serve widget frontend
python3 -m http.server 5173 --directory widget
```

Then visit:
- **Authentication Gateway**: [http://localhost:5173/login.html](http://localhost:5173/login.html)
- **Student LMS (Courses & AI Assistant)**: [http://localhost:5173/courses.html](http://localhost:5173/courses.html)
- **Instructor Studio**: [http://localhost:5173/instructor.html](http://localhost:5173/instructor.html)
- **Admin Governance Console**: [http://localhost:5173/admin.html](http://localhost:5173/admin.html)
- **Direct Assistant Widget**: [http://localhost:5173/index.html?course_id=genai_bootcamp_2026&video_id=yt_rag_course_101](http://localhost:5173/index.html?course_id=genai_bootcamp_2026&video_id=yt_rag_course_101)

---

## 4. Authentication & Bearer Tokens

The backend enforces user authentication on all `/chat` routes (`Depends(get_current_user)`). The widget supports three ways to authenticate:

### Option A: In-Widget Sign-In (Built-in)
Click **Sign In** in the widget header or submit a question when unauthenticated.
A modal appears allowing you to:
- Log in with email & password (pre-configured demo student: `student@example.com` / `Password123!`).
- Or paste an existing Bearer token string.
- The widget stores the token in `sessionStorage` and automatically attaches `Authorization: Bearer <token>` to all subsequent requests.

### Option B: LMS URL Parameter
Pass the token in the iframe URL:
```html
<iframe src="http://localhost:5173/?course_id=genai+bootcamp+2026&video_id=yt+rag+course+101&token=YOUR_JWT_ACCESS_TOKEN"></iframe>
```

### Option C: LMS Single Sign-On (SSO) via `postMessage`
The parent LMS page can dynamically inject or refresh tokens without reloading the iframe:
```javascript
const iframe = document.getElementById("assistant-iframe");
iframe.contentWindow.postMessage({
  type: "SET_AUTH_TOKEN",
  token: studentAccessToken,
  user: { email: "student@example.com", role: "Student" }
}, "*");
```
*(Demonstrated live in `demo.html` with the "Simulate Student SSO" button).*

---

## 5. Iframe Integration Guide

```html
<iframe
  src="http://localhost:5173/?course_id=genai+bootcamp+2026&video_id=yt+rag+course+101&title=Building+a+YouTube+RAG+Chatbot"
  title="AI Course Assistant"
  width="100%"
  height="650"
  frameborder="0"
  allow="clipboard-write"
  loading="lazy"
></iframe>
```

---

## 6. Real-Time Streaming Protocol (`POST /chat/stream`)

The widget supports streaming AI responses using Server-Sent Events (SSE) with standard `ReadableStream` decoding:

1. **Request**:
   `POST /chat/stream` with JSON body:
   ```json
   {
     "input": "Explain how RAG retrieval works",
     "course_id": "genai_bootcamp_2026",
     "video_id": "yt_rag_course_101",
     "session_id": "c1f7b...-uuid"
   }
   ```
   Headers: `Authorization: Bearer <token>` and `Content-Type: application/json`.

2. **SSE Format**:
   - `data: {"chunk": "token"}\n\n`
   - `data: [DONE]\n\n` on termination.

3. **Frontend UX**:
   - Displays an animated blinking cursor (`▍`) while streaming.
   - Progressively renders text, inline code, bold text, and bullet lists safely without `innerHTML` XSS risk.
   - Automatically maintains scroll tracking unless the student manually scrolls up to inspect previous answers.
   - Backward-compatible: standard `POST /chat/` remains fully operational.
