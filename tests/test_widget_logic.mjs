/**
 * Functional unit tests for frontend widget logic.
 * Uses Node 22 native test runner (node:test, node:assert).
 */

import test from "node:test";
import assert from "node:assert/strict";

// Mock browser globals for Node environment
const mockStorage = new Map();
globalThis.window = {
  location: { search: "?course_id=course-abc&video_id=video-xyz&title=Introduction+to+RAG" },
  sessionStorage: {
    getItem: (k) => mockStorage.get(`session:${k}`) || null,
    setItem: (k, v) => mockStorage.set(`session:${k}`, String(v)),
    removeItem: (k) => mockStorage.delete(`session:${k}`)
  },
  localStorage: {
    getItem: (k) => mockStorage.get(`local:${k}`) || null,
    setItem: (k, v) => mockStorage.set(`local:${k}`, String(v)),
    removeItem: (k) => mockStorage.delete(`local:${k}`)
  },
  addEventListener: () => {}
};
globalThis.localStorage = globalThis.window.localStorage;
globalThis.sessionStorage = globalThis.window.sessionStorage;

import { contextManager } from "../widget/js/context.js";
import { apiClient, ApiError } from "../widget/js/api.js";

test("ContextManager correctly extracts LMS URL parameters", () => {
  const ctx = contextManager.init();

  assert.equal(ctx.courseId, "course-abc");
  assert.equal(ctx.videoId, "video-xyz");
  assert.equal(ctx.videoTitle, "Introduction to RAG");
  assert.ok(ctx.sessionId, "A valid session_id should be present");
  assert.match(ctx.sessionId, /^[0-9a-f-]{36}$/, "Session ID should be a UUIDv4");

  const validation = contextManager.validateContext();
  assert.equal(validation.isValid, true);
  assert.equal(validation.errors.length, 0);
});

test("ContextManager handles missing parameters with validation errors", () => {
  globalThis.window.location.search = "";
  contextManager.courseId = "";
  contextManager.videoId = "";

  const validation = contextManager.validateContext();
  assert.equal(validation.isValid, false);
  assert.ok(validation.errors.some(e => e.includes("course_id")));
  assert.ok(validation.errors.some(e => e.includes("video_id")));
});

test("ContextManager generates new session when requested", () => {
  globalThis.window.location.search = "?course_id=course-abc&video_id=video-xyz";
  contextManager.init();
  const firstSession = contextManager.getContext().sessionId;

  const newSession = contextManager.startNewSession();
  assert.notEqual(firstSession, newSession, "New session ID must be unique");
  assert.match(newSession, /^[0-9a-f-]{36}$/);
});

test("ContextManager switches course and video IDs immediately with fresh session", () => {
  let contextEvent = null;
  contextManager.onContextChange((ctx) => {
    contextEvent = ctx;
  });

  // Initial state
  contextManager.setLessonContext({
    courseId: "genai_bootcamp_2026",
    videoId: "yt_rag_course_101",
    videoTitle: "FastAPI RAG 101"
  });

  const session1 = contextManager.getContext().sessionId;
  assert.equal(contextManager.getContext().courseId, "genai_bootcamp_2026");
  assert.equal(contextManager.getContext().videoId, "yt_rag_course_101");
  assert.equal(contextEvent.courseId, "genai_bootcamp_2026");

  // Switch to a new video in a different course
  contextManager.setLessonContext({
    courseId: "python_course",
    videoId: "py_001",
    videoTitle: "Decorators"
  });

  const session2 = contextManager.getContext().sessionId;
  assert.equal(contextManager.getContext().courseId, "python_course", "Course ID must be updated immediately");
  assert.equal(contextManager.getContext().videoId, "py_001", "Video ID must be updated immediately");
  assert.equal(contextManager.getContext().videoTitle, "Decorators");
  assert.notEqual(session1, session2, "Session ID must be refreshed when switching videos");
  assert.equal(contextEvent.courseId, "python_course");
  assert.equal(contextEvent.videoId, "py_001");
});

test("ContextManager manages auth token lifecycle and listeners", () => {
  let notifiedToken = null;
  contextManager.onTokenChange((token) => {
    notifiedToken = token;
  });

  contextManager.setAuthToken("sample-jwt-token-123", { email: "student@example.com" });
  assert.equal(contextManager.getAuthToken(), "sample-jwt-token-123");
  assert.equal(notifiedToken, "sample-jwt-token-123");
  assert.equal(contextManager.getCurrentUser().email, "student@example.com");

  contextManager.clearAuthToken();
  assert.equal(contextManager.getAuthToken(), null);
  assert.equal(notifiedToken, null);
  assert.equal(contextManager.getCurrentUser(), null);
});

test("ApiClient attaches Authorization Bearer header when token is supplied", async () => {
  let capturedHeaders = null;

  globalThis.fetch = async (url, options) => {
    capturedHeaders = options.headers;
    return new Response(JSON.stringify({ AI: "Answer text" }), {
      status: 200,
      headers: { "Content-Type": "application/json" }
    });
  };

  const res = await apiClient.sendQuestion({
    input: "Explain vectors",
    courseId: "course-1",
    videoId: "video-1",
    sessionId: "sess-1",
    token: "my-valid-bearer-token"
  });

  assert.equal(res.answer, "Answer text");
  assert.ok(capturedHeaders, "Headers must be passed to fetch");
  assert.equal(capturedHeaders["Authorization"], "Bearer my-valid-bearer-token");
});

test("ApiClient maps backend responses correctly matching OpenAPI schema", async () => {
  const mockSuccessResponse = new Response(
    JSON.stringify({ AI: "Here is the explanation from the transcript." }),
    { status: 200, headers: { "Content-Type": "application/json" } }
  );

  globalThis.fetch = async () => mockSuccessResponse;

  const res = await apiClient.sendQuestion({
    input: "What is RAG?",
    courseId: "course-1",
    videoId: "video-1",
    sessionId: "sess-1"
  });

  assert.equal(res.answer, "Here is the explanation from the transcript.");
  assert.equal(res.raw.AI, "Here is the explanation from the transcript.");
});

test("ApiClient maps 404 Video Not Found to student-friendly explanation", async () => {
  const mock404Response = new Response(
    JSON.stringify({ detail: "Could not found video for the particular id : vid-999" }),
    { status: 404, headers: { "Content-Type": "application/json" } }
  );

  globalThis.fetch = async () => mock404Response;

  await assert.rejects(
    async () => {
      await apiClient.sendQuestion({
        input: "Hello",
        courseId: "c1",
        videoId: "vid-999",
        sessionId: "s1"
      });
    },
    (err) => {
      assert.ok(err instanceof ApiError);
      assert.equal(err.status, 404);
      assert.match(err.message, /No transcript is available for this video yet/);
      return true;
    }
  );
});

test("ApiClient maps 401 Unauthorized to authentication notice", async () => {
  const mock401Response = new Response(
    JSON.stringify({ detail: "Missing authentication cookies" }),
    { status: 401, headers: { "Content-Type": "application/json" } }
  );

  globalThis.fetch = async () => mock401Response;

  await assert.rejects(
    async () => {
      await apiClient.sendQuestion({
        input: "Hello",
        courseId: "c1",
        videoId: "v1",
        sessionId: "s1"
      });
    },
    (err) => {
      assert.ok(err instanceof ApiError);
      assert.equal(err.status, 401);
      assert.match(err.message, /Authentication required/);
      return true;
    }
  );
});

test("ApiClient fetches chat history successfully", async () => {
  const dummyHistory = [
    { id: 1, session_id: "s1", role: "Student", content: "What is FastAPI?" },
    { id: 2, session_id: "s1", role: "Assistant", content: "FastAPI is a Python web framework." },
    { id: 3, session_id: "s1", role: "Instructor", content: "Can you elaborate?" },
    { id: 4, session_id: "s1", role: "Assistant", content: "It offers high performance." }
  ];

  globalThis.fetch = async (url, opts) => {
    assert.match(url, /\/chat\/history\/s1/);
    assert.equal(opts.headers["Authorization"], "Bearer token-123");
    return new Response(JSON.stringify(dummyHistory), {
      status: 200,
      headers: { "Content-Type": "application/json" }
    });
  };

  const history = await apiClient.getChatHistory("s1", "token-123");
  assert.equal(history.length, 4);
  assert.equal(history[0].role, "Student");
  assert.equal(history[2].role, "Instructor");
  assert.equal(history[1].role, "Assistant");
});

test("Role classification correctly recognizes Instructor as a human user message", () => {
  function classifyMessageRole(rawRole) {
    const role = (rawRole || "").trim().toLowerCase();
    if (role === "assistant" || role === "ai" || role === "bot") {
      return "assistant";
    }
    return "user";
  }

  assert.equal(classifyMessageRole("Student"), "user");
  assert.equal(classifyMessageRole("user"), "user");
  assert.equal(classifyMessageRole("Instructor"), "user", "Instructor messages must be classified as user messages");
  assert.equal(classifyMessageRole("instructor"), "user");
  assert.equal(classifyMessageRole("Assistant"), "assistant");
  assert.equal(classifyMessageRole("assistant"), "assistant");
  assert.equal(classifyMessageRole("AI"), "assistant");
});

test("Dynamic Course Catalog adds and updates video lessons across views", async () => {
  const { getCourseCatalog, addOrUpdateVideoInCatalog, removeVideoFromCatalog, removeCourseFromCatalog } = await import("../widget/js/catalog.js");

  // 1. Initial catalog contains defaults
  const initial = getCourseCatalog();
  assert.ok(initial.length >= 2, "Initial catalog should contain at least 2 default courses");

  // 2. Add newly uploaded video lesson
  const updated = addOrUpdateVideoInCatalog({
    courseId: "ml_ops_2026",
    videoId: "mlops_001",
    videoTitle: "Model Registry and CI/CD with GitHub Actions"
  });

  const mlOpsCourse = updated.find(c => c.id === "ml_ops_2026");
  assert.ok(mlOpsCourse, "Newly uploaded course must exist in catalog");
  assert.equal(mlOpsCourse.videos.length, 1);
  assert.equal(mlOpsCourse.videos[0].id, "mlops_001");
  assert.equal(mlOpsCourse.videos[0].title, "Model Registry and CI/CD with GitHub Actions");

  // 3. Remove video
  removeVideoFromCatalog({ courseId: "ml_ops_2026", videoId: "mlops_001" });
  const afterVideoDelete = getCourseCatalog().find(c => c.id === "ml_ops_2026");
  assert.equal(afterVideoDelete.videos.length, 0, "Video should be removed from course");

  // 4. Remove course
  removeCourseFromCatalog("ml_ops_2026");
  const afterCoursePurge = getCourseCatalog().find(c => c.id === "ml_ops_2026");
  assert.equal(afterCoursePurge, undefined, "Purged course should not exist in catalog");
});
