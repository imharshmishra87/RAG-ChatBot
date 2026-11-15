/**
 * API Client Adapter Module
 * Communicates with the FastAPI backend using the verified Phase 1 schema.
 */

import { config } from "./config.js";

export class ApiError extends Error {
  constructor(message, status = 0, detail = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    Object.setPrototypeOf(this, ApiError.prototype);
  }
}

class ApiClient {
  constructor() {
    this.baseUrl = config.apiBaseUrl.replace(/\/+$/, "");
    this.timeoutMs = config.requestTimeoutMs || 35000;
  }

  setBaseUrl(url) {
    if (url) {
      this.baseUrl = url.replace(/\/+$/, "");
    }
  }

  /**
   * Sends a student question to `POST /chat/` using the verified schema.
   */
  async sendQuestion({ input, courseId, videoId, sessionId, token = null }) {
    const payload = {
      input: input.trim(),
      course_id: courseId,
      video_id: videoId,
      session_id: sessionId
    };

    const headers = {
      "Content-Type": "application/json"
    };

    if (token) {
      headers["Authorization"] = `Bearer ${token.trim()}`;
    }

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);

    try {
      const response = await fetch(`${this.baseUrl}/chat/`, {
        method: "POST",
        headers,
        body: JSON.stringify(payload),
        credentials: "same-origin",
        signal: controller.signal
      });

      clearTimeout(timer);

      if (!response.ok) {
        await this.handleErrorResponse(response);
      }

      const data = await response.json();

      if (typeof data.AI === "string") {
        return {
          answer: data.AI,
          raw: data
        };
      }

      throw new ApiError("Unexpected response format from assistant server.", response.status, data);

    } catch (err) {
      clearTimeout(timer);

      if (err.name === "AbortError") {
        throw new ApiError("The request timed out. Please try asking again.", 408);
      }

      if (err instanceof ApiError) {
        throw err;
      }

      if (config.enableMockFallbackInDev && config.environment === "development") {
        console.warn("[ApiClient] Backend unreachable. Using dev mock response:", err);
        return this.getMockResponse(input);
      }

      throw new ApiError(
        "Could not connect to the course assistant server. Please check your network or server status.",
        0,
        err.message
      );
    }
  }

  /**
   * Streams a student question token-by-token from `POST /chat/stream` using Server-Sent Events (SSE).
   *
   * @param {Object} params
   * @param {string} params.input - The student's question.
   * @param {string} params.courseId - Course identifier.
   * @param {string} params.videoId - Video identifier.
   * @param {string} params.sessionId - Session UUID.
   * @param {string|null} params.token - Bearer JWT token.
   * @param {Function} params.onChunk - Callback invoked as each token chunk arrives: (chunk, fullText) => void.
   * @param {AbortSignal|null} params.signal - Optional abort signal for user cancellation.
   * @returns {Promise<{ answer: string }>}
   */
  async sendQuestionStream({ input, courseId, videoId, sessionId, token = null, onChunk, signal = null }) {
    const payload = {
      input: input.trim(),
      course_id: courseId,
      video_id: videoId,
      session_id: sessionId
    };

    const headers = {
      "Content-Type": "application/json"
    };

    if (token) {
      headers["Authorization"] = `Bearer ${token.trim()}`;
    }

    let response;
    try {
      response = await fetch(`${this.baseUrl}/chat/stream`, {
        method: "POST",
        headers,
        body: JSON.stringify(payload),
        credentials: "same-origin",
        signal
      });
    } catch (err) {
      if (err.name === "AbortError") {
        throw new ApiError("The request was cancelled or timed out.", 408);
      }
      throw new ApiError(
        "Could not connect to the course assistant server. Please check your network or server status.",
        0,
        err.message
      );
    }

    if (!response.ok) {
      await this.handleErrorResponse(response);
    }

    if (!response.body) {
      throw new ApiError("Streaming is not supported by the browser response.", response.status);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let accumulatedText = "";
    let buffer = "";

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop(); // Keep incomplete line in buffer

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed.startsWith("data:")) continue;

          const dataStr = trimmed.slice(5).trim();
          if (dataStr === "[DONE]") {
            return { answer: accumulatedText };
          }

          try {
            const parsed = JSON.parse(dataStr);
            if (parsed.error) {
              const friendlyMsg = parsed.error.includes("Could not found video")
                ? "No transcript is available for this video yet. The assistant cannot answer questions without a transcript."
                : parsed.error;
              throw new ApiError(friendlyMsg, 404, parsed.error);
            }
            if (parsed.chunk) {
              accumulatedText += parsed.chunk;
              if (typeof onChunk === "function") {
                onChunk(parsed.chunk, accumulatedText);
              }
            }
          } catch (e) {
            if (e instanceof ApiError || e.name === "ApiError") throw e;
          }
        }
      }

      return { answer: accumulatedText };
    } finally {
      reader.releaseLock();
    }
  }

  /**
   * Fetches conversation history from `GET /chat/history/{session_id}`.
   */
  async getChatHistory(sessionId, token = null) {
    const headers = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token.trim()}`;
    }

    try {
      const response = await fetch(`${this.baseUrl}/chat/history/${encodeURIComponent(sessionId)}`, {
        method: "GET",
        headers,
        credentials: "include"
      });

      if (!response.ok) {
        return [];
      }

      const history = await response.json();
      return Array.isArray(history) ? history : [];
    } catch {
      return [];
    }
  }

  /**
   * Helper to perform student/instructor login (`POST /login` form-encoded).
   */
  async login(username, password) {
    const form = new URLSearchParams();
    form.append("username", username.trim());
    form.append("password", password);

    const response = await fetch(`${this.baseUrl}/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded"
      },
      body: form.toString(),
      credentials: "same-origin"
    });

    if (!response.ok) {
      await this.handleErrorResponse(response);
    }

    return await response.json();
  }

  /**
   * Verifies an existing access token by calling `GET /me`.
   */
  async getCurrentUser(token) {
    if (!token) return null;

    try {
      const response = await fetch(`${this.baseUrl}/me`, {
        headers: {
          "Authorization": `Bearer ${token.trim()}`
        },
        credentials: "same-origin"
      });

      if (!response.ok) return null;
      return await response.json();
    } catch {
      return null;
    }
  }

  /**
   * Maps HTTP error responses to student-friendly messages.
   */
  async handleErrorResponse(response) {
    let detail = "";
    try {
      const errorJson = await response.json();
      if (typeof errorJson.detail === "string") {
        detail = errorJson.detail;
      } else if (Array.isArray(errorJson.detail)) {
        detail = errorJson.detail.map((d) => d.msg || "Invalid field").join(", ");
      }
    } catch {
      detail = response.statusText;
    }

    switch (response.status) {
      case 400:
        throw new ApiError(detail || "Invalid request. Please check your input.", 400, detail);
      case 401:
        throw new ApiError(
          "Authentication required. Please sign in to ask questions.",
          401,
          detail
        );
      case 403:
        throw new ApiError("You do not have permission to access this lecture's assistant.", 403, detail);
      case 404:
        throw new ApiError(
          detail.includes("Could not found video")
            ? "No transcript is available for this video yet. The assistant cannot answer questions without a transcript."
            : "Requested resource was not found.",
          404,
          detail
        );
      case 422:
        throw new ApiError(`Validation error: ${detail}`, 422, detail);
      case 429:
        throw new ApiError("You have made too many requests. Please wait a moment before trying again.", 429, detail);
      case 500:
      case 502:
      case 503:
        throw new ApiError("The assistant service encountered an internal error. Please try again later.", response.status, detail);
      default:
        throw new ApiError(detail || `Server returned error (${response.status})`, response.status, detail);
    }
  }

  async getMockResponse(query) {
    await new Promise((res) => setTimeout(res, 800));
    return {
      answer: `[Mock Preview] In response to your question "${query}", the key idea is dividing transcripts into semantic chunks to ground the model's responses.`,
      raw: { AI: "mock response" }
    };
  }
}

export const apiClient = new ApiClient();
