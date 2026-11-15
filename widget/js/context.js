/**
 * Context and Session Management Module
 * Handles LMS query parameter extraction, validation, and session lifecycle.
 */

import { config } from "./config.js";

function safeStorageGet(type, key) {
  try {
    const storage = type === "local" ? window.localStorage : window.sessionStorage;
    return storage ? storage.getItem(key) : null;
  } catch {
    return null;
  }
}

function safeStorageSet(type, key, value) {
  try {
    const storage = type === "local" ? window.localStorage : window.sessionStorage;
    if (storage) {
      if (value === null || value === undefined) {
        storage.removeItem(key);
      } else {
        storage.setItem(key, String(value));
      }
    }
  } catch {
    // Sandboxed iframes may block storage access
  }
}

function safeStorageRemove(type, key) {
  try {
    const storage = type === "local" ? window.localStorage : window.sessionStorage;
    if (storage) storage.removeItem(key);
  } catch {
    // Ignore
  }
}

class ContextManager {
  constructor() {
    this.courseId = null;
    this.videoId = null;
    this.videoTitle = null;
    this.sessionId = null;
    this.authToken = null;
    this.currentUser = null;
    this.tokenListeners = [];
    this.contextListeners = [];

    this.bindParentWindowMessaging();
  }

  /**
   * Initializes context from URL parameters, session storage, or defaults.
   */
  init() {
    const search = (typeof window !== "undefined" && window.location) ? window.location.search : "";
    const urlParams = new URLSearchParams(search);

    // 1. Course and Video Identifiers
    this.courseId = (urlParams.get("course_id") || "").trim();
    this.videoId = (urlParams.get("video_id") || "").trim();
    this.videoTitle = (urlParams.get("title") || "").trim();

    // In development mode, fallback if missing
    if (!this.courseId && config.fallbackCourseId && config.environment === "development") {
      this.courseId = config.fallbackCourseId;
    }
    if (!this.videoId && config.fallbackVideoId && config.environment === "development") {
      this.videoId = config.fallbackVideoId;
    }

    // 2. Auth token (Passed via query param, sessionStorage, localStorage, or parent LMS)
    this.authToken =
      urlParams.get("token") ||
      safeStorageGet("session", "course_assistant_token") ||
      safeStorageGet("local", "course_assistant_token") ||
      null;

    // 3. Cached user profile
    try {
      const cachedUser = safeStorageGet("session", "course_assistant_user") || safeStorageGet("local", "course_assistant_user");
      if (cachedUser) {
        this.currentUser = JSON.parse(cachedUser);
      }
    } catch {
      this.currentUser = null;
    }

    // 4. Conversation Session
    const passedSessionId = (urlParams.get("session_id") || "").trim();
    if (passedSessionId) {
      this.sessionId = passedSessionId;
    } else {
      // Check session storage scoped to this course and video
      const storageKey = this.getStorageKey();
      const storedSession = safeStorageGet("session", storageKey);
      if (storedSession) {
        this.sessionId = storedSession;
      } else {
        this.sessionId = this.generateSessionId();
        this.persistSession();
      }
    }

    return this.getContext();
  }

  /**
   * Listens for postMessage from parent LMS container.
   */
  bindParentWindowMessaging() {
    if (typeof window === "undefined" || !window.addEventListener) return;

    window.addEventListener("message", (event) => {
      if (!event.data || typeof event.data !== "object") return;

      // Handle LMS single sign-on token injection
      if (
        (event.data.type === "SET_AUTH_TOKEN" || event.data.type === "COURSE_ASSISTANT_TOKEN") &&
        (typeof event.data.token === "string" || event.data.token === null)
      ) {
        this.setAuthToken(event.data.token, event.data.user || null);
      }

      // Handle lesson context update from parent video player
      if (event.data.type === "SET_LESSON_CONTEXT") {
        this.setLessonContext({
          courseId: event.data.course_id,
          videoId: event.data.video_id,
          videoTitle: event.data.title || ""
        });
      }
    });
  }

  /**
   * Generates a cryptographically secure UUIDv4.
   */
  generateSessionId() {
    if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
      return crypto.randomUUID();
    }
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      const v = c === "x" ? r : (r & 0x3) | 0x8;
      return v.toString(16);
    });
  }

  getStorageKey() {
    return `session_${this.courseId || "default"}_${this.videoId || "default"}`;
  }

  persistSession() {
    if (this.sessionId) {
      safeStorageSet("session", this.getStorageKey(), this.sessionId);
    }
  }

  startNewSession() {
    this.sessionId = this.generateSessionId();
    this.persistSession();
    return this.sessionId;
  }

  setAuthToken(token, user = null) {
    this.authToken = token;
    this.currentUser = user;

    if (token) {
      safeStorageSet("session", "course_assistant_token", token);
      safeStorageSet("local", "course_assistant_token", token);
      if (user) {
        const userStr = JSON.stringify(user);
        safeStorageSet("session", "course_assistant_user", userStr);
        safeStorageSet("local", "course_assistant_user", userStr);
      }
    } else {
      this.clearAuthToken();
    }

    this.notifyTokenListeners(token, user);
  }

  clearAuthToken() {
    this.authToken = null;
    this.currentUser = null;
    safeStorageRemove("session", "course_assistant_token");
    safeStorageRemove("session", "course_assistant_user");
    safeStorageRemove("local", "course_assistant_token");
    safeStorageRemove("local", "course_assistant_user");
    this.notifyTokenListeners(null, null);
  }

  onTokenChange(callback) {
    if (typeof callback === "function") {
      this.tokenListeners.push(callback);
    }
  }

  notifyTokenListeners(token, user) {
    this.tokenListeners.forEach((fn) => {
      try {
        fn(token, user);
      } catch (e) {
        console.error("[ContextManager] Listener error:", e);
      }
    });
  }

  /**
   * Switches the active course and video identifiers immediately.
   * Generates a fresh session_id so questions for the new video start cleanly.
   */
  setLessonContext({ courseId, videoId, videoTitle = "" }) {
    this.courseId = (courseId || "").trim();
    this.videoId = (videoId || "").trim();
    this.videoTitle = (videoTitle || "").trim();

    // Fresh session ID for the newly selected lecture
    this.sessionId = this.generateSessionId();
    this.persistSession();

    this.notifyContextListeners(this.getContext());
    return this.getContext();
  }

  onContextChange(callback) {
    if (typeof callback === "function") {
      this.contextListeners.push(callback);
    }
  }

  notifyContextListeners(ctx) {
    this.contextListeners.forEach((fn) => {
      try {
        fn(ctx);
      } catch (e) {
        console.error("[ContextManager] Context listener error:", e);
      }
    });
  }

  getAuthToken() {
    return this.authToken;
  }

  getCurrentUser() {
    return this.currentUser;
  }

  validateContext() {
    const errors = [];
    if (!this.courseId) errors.push("Missing required 'course_id'.");
    if (!this.videoId) errors.push("Missing required 'video_id'.");
    if (!this.sessionId) errors.push("Missing valid 'session_id'.");

    return {
      isValid: errors.length === 0,
      errors
    };
  }

  getContext() {
    return {
      courseId: this.courseId,
      videoId: this.videoId,
      videoTitle: this.videoTitle,
      sessionId: this.sessionId,
      authToken: this.authToken,
      currentUser: this.currentUser
    };
  }
}

export const contextManager = new ContextManager();
