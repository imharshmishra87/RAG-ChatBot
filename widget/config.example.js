/**
 * Course Assistant Frontend Configuration Example
 * Copy to config.js or override in production.
 *
 * NOTE: Never include private backend credentials, database passwords,
 * or secret keys in this file. It is served publicly to the browser.
 */

export const config = {
  // Base URL of the FastAPI backend
  apiBaseUrl: "http://127.0.0.1:8000",

  // Assistant branding
  assistantName: "Course Assistant",

  // Environment mode ('development' | 'production')
  environment: "development",

  // Network timeout in milliseconds (FastAPI LLM generation may take 5-15s)
  requestTimeoutMs: 35000,

  // Fallback identifiers for local testing if query params are omitted
  fallbackCourseId: "genai bootcamp 2026",
  fallbackVideoId: "yt rag course 101",

  // Enable client-side mock fallback if backend is unreachable during static UI testing
  enableMockFallbackInDev: false
};
