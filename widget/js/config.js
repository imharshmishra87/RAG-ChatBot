/**
 * Active Frontend Configuration
 */

const defaultApiBase =
  typeof window !== "undefined" &&
  window.location &&
  window.location.origin &&
  window.location.origin !== "null" &&
  !["5173", "3000"].includes(window.location.port)
    ? window.location.origin
    : "http://127.0.0.1:8000";

export const config = {
  apiBaseUrl: defaultApiBase,
  assistantName: "Course Assistant",
  environment: defaultApiBase.includes("127.0.0.1") || defaultApiBase.includes("localhost") ? "development" : "production",
  requestTimeoutMs: 35000,
  fallbackCourseId: "genai_bootcamp_2026",
  fallbackVideoId: "yt_rag_course_101",
  enableMockFallbackInDev: false
};
