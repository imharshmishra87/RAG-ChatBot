/**
 * Application Bootstrap and Event Wiring Module
 */

import { config } from "./config.js";
import { contextManager } from "./context.js";
import { chatRenderer } from "./chat.js";
import { apiClient, ApiError } from "./api.js";

class AssistantApp {
  constructor() {
    this.isSubmitting = false;
    this.pendingQuestion = null;

    // Core Chat Elements
    this.form = null;
    this.textarea = null;
    this.sendButton = null;
    this.charCounter = null;
    this.newChatBtn = null;
    this.noticeBanner = null;
    this.noticeContent = null;
    this.noticeDismiss = null;
    this.lessonBadge = null;

    // Auth Modal & Header Elements
    this.authButton = null;
    this.authButtonLabel = null;
    this.authModal = null;
    this.authModalClose = null;
    this.tabLoginBtn = null;
    this.tabTokenBtn = null;
    this.authLoginForm = null;
    this.authTokenForm = null;
    this.loginEmailInput = null;
    this.loginPasswordInput = null;
    this.manualTokenInput = null;
    this.loginErrorMsg = null;
    this.tokenErrorMsg = null;
    this.authSignedInView = null;
    this.profileEmailEl = null;
    this.profileRoleEl = null;
    this.logoutBtn = null;
  }

  init() {
    this.grabElements();
    this.initContextAndUI();
    this.bindEvents();
    this.bindAuthEvents();
    this.verifyExistingAuth();

    console.info(`[CourseAssistant] Initialized in ${config.environment} mode.`);
  }

  grabElements() {
    this.form = document.getElementById("chat-form");
    this.textarea = document.getElementById("chat-input");
    this.sendButton = document.getElementById("send-button");
    this.charCounter = document.getElementById("char-counter");
    this.newChatBtn = document.getElementById("new-chat-button");
    this.noticeBanner = document.getElementById("notice-banner");
    this.noticeContent = document.getElementById("notice-content");
    this.noticeDismiss = document.getElementById("notice-dismiss");
    this.lessonBadge = document.getElementById("lesson-badge");

    // Auth Elements
    this.authButton = document.getElementById("auth-button");
    this.authButtonLabel = document.getElementById("auth-button-label");
    this.authModal = document.getElementById("auth-modal");
    this.authModalClose = document.getElementById("auth-modal-close");
    this.tabLoginBtn = document.getElementById("tab-login-btn");
    this.tabTokenBtn = document.getElementById("tab-token-btn");
    this.authLoginForm = document.getElementById("auth-login-form");
    this.authTokenForm = document.getElementById("auth-token-form");
    this.loginEmailInput = document.getElementById("login-email");
    this.loginPasswordInput = document.getElementById("login-password");
    this.manualTokenInput = document.getElementById("manual-token-input");
    this.loginErrorMsg = document.getElementById("login-error-msg");
    this.tokenErrorMsg = document.getElementById("token-error-msg");
    this.authSignedInView = document.getElementById("auth-signed-in-view");
    this.profileEmailEl = document.getElementById("profile-email");
    this.profileRoleEl = document.getElementById("profile-role");
    this.logoutBtn = document.getElementById("logout-btn");

    // Initialize Chat Renderer
    chatRenderer.init({
      messagesContainer: document.getElementById("messages-container"),
      viewport: document.getElementById("chat-viewport"),
      welcomeCard: document.getElementById("welcome-card"),
      typingIndicator: document.getElementById("typing-indicator"),
      statusBadge: document.getElementById("status-badge")
    });
  }

  initContextAndUI() {
    const ctx = contextManager.init();

    // Display human-readable lesson title if provided (internal IDs remain hidden)
    if (ctx.videoTitle) {
      this.lessonBadge.textContent = ctx.videoTitle;
      this.lessonBadge.classList.remove("hidden");
    } else {
      this.lessonBadge.classList.add("hidden");
    }

    // Validate context
    const validation = contextManager.validateContext();
    if (!validation.isValid) {
      this.showNotice(
        "Please open this assistant from a course lesson.",
        "error"
      );
    }

    // Sync header auth UI
    this.updateAuthHeaderUI();

    // Listen to token changes
    contextManager.onTokenChange(async (token) => {
      this.updateAuthHeaderUI();
      if (token) {
        const currentCtx = contextManager.getContext();
        if (currentCtx.sessionId) {
          await this.loadExistingHistory(currentCtx.sessionId, token);
        }
      }
    });

    // Listen to dynamic lesson context changes (switching videos or courses)
    contextManager.onContextChange((newCtx) => {
      // Display human-readable title if available (internal IDs remain hidden)
      if (newCtx.videoTitle) {
        this.lessonBadge.textContent = newCtx.videoTitle;
        this.lessonBadge.classList.remove("hidden");
      } else {
        this.lessonBadge.classList.add("hidden");
      }

      // Clear previous video's messages and display fresh welcome state
      chatRenderer.clearMessages();
      chatRenderer.setWelcomeVisible(true);
      chatRenderer.setStatus("online", "Ready");
      this.hideNotice();
      this.pendingQuestion = null;

      console.info(
        `[CourseAssistant] Context switched -> Course: "${newCtx.courseId}", Video: "${newCtx.videoId}" (Session: ${newCtx.sessionId})`
      );
    });

    // Try loading existing conversation history if a session and token already exist
    if (ctx.sessionId && ctx.authToken) {
      this.loadExistingHistory(ctx.sessionId, ctx.authToken);
    }

    // Notify parent container (LMS or embedding page) that the assistant module is initialized and ready
    if (typeof window !== "undefined" && window.parent && window.parent !== window) {
      try {
        window.parent.postMessage({ type: "ASSISTANT_READY" }, "*");
      } catch {
        // Sandboxed iframe guard
      }
    }
  }

  async verifyExistingAuth() {
    const token = contextManager.getAuthToken();
    if (token) {
      try {
        const user = await apiClient.getCurrentUser(token);
        if (user) {
          contextManager.setAuthToken(token, user);
        } else {
          // Token expired or invalid
          console.warn("[CourseAssistant] Stored auth token is invalid or expired.");
          contextManager.clearAuthToken();
        }
      } catch {
        // Leave token as-is if network is temporarily unreachable
      }
    }
  }

  updateAuthHeaderUI() {
    const token = contextManager.getAuthToken();
    const user = contextManager.getCurrentUser();

    if (token) {
      this.authButton.classList.add("authenticated");
      if (user && user.email) {
        const shortEmail = user.email.split("@")[0];
        this.authButtonLabel.textContent = shortEmail;
      } else {
        this.authButtonLabel.textContent = "Signed In";
      }
    } else {
      this.authButton.classList.remove("authenticated");
      this.authButtonLabel.textContent = "Sign In";
    }
  }

  bindEvents() {
    // Form submission
    if (this.form) {
      this.form.addEventListener("submit", (e) => {
        e.preventDefault();
        this.handleUserSubmit();
      });
    }

    // Textarea input handling (auto-expand, char counter, enter-to-submit)
    if (this.textarea) {
      this.textarea.addEventListener("input", () => {
        this.handleTextareaInput();
      });

      this.textarea.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          this.handleUserSubmit();
        }
      });
    }

    // Suggestion chips
    const suggestionsList = document.getElementById("suggestions-list");
    if (suggestionsList) {
      suggestionsList.addEventListener("click", (e) => {
        const chip = e.target.closest(".suggestion-chip");
        if (chip && chip.dataset.prompt) {
          this.submitPrompt(chip.dataset.prompt);
        }
      });
    }

    // New Chat button
    if (this.newChatBtn) {
      this.newChatBtn.addEventListener("click", () => {
        this.handleNewChat();
      });
    }

    // Notice dismiss
    if (this.noticeDismiss) {
      this.noticeDismiss.addEventListener("click", () => {
        this.hideNotice();
      });
    }
  }

  bindAuthEvents() {
    // Open Auth Modal
    if (this.authButton) {
      this.authButton.addEventListener("click", () => {
        this.openAuthModal();
      });
    }

    // Close Auth Modal
    if (this.authModalClose) {
      this.authModalClose.addEventListener("click", () => {
        this.closeAuthModal();
      });
    }

    // Close on overlay backdrop click
    if (this.authModal) {
      this.authModal.addEventListener("click", (e) => {
        if (e.target === this.authModal) {
          this.closeAuthModal();
        }
      });
    }

    // Tabs toggle
    if (this.tabLoginBtn && this.tabTokenBtn) {
      this.tabLoginBtn.addEventListener("click", () => {
        this.showAuthTab("login");
      });
      this.tabTokenBtn.addEventListener("click", () => {
        this.showAuthTab("token");
      });
    }

    // Login Form Submit
    if (this.authLoginForm) {
      this.authLoginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        await this.handleLoginSubmit();
      });
    }

    // Direct Token Form Submit
    if (this.authTokenForm) {
      this.authTokenForm.addEventListener("submit", (e) => {
        e.preventDefault();
        this.handleTokenSubmit();
      });
    }

    // Sign Out Button
    if (this.logoutBtn) {
      this.logoutBtn.addEventListener("click", () => {
        contextManager.clearAuthToken();
        chatRenderer.clearMessages();
        this.showAuthTab("login");
        this.closeAuthModal();
        this.showNotice("Signed out successfully.", "info");
      });
    }
  }

  openAuthModal(reasonMessage = null) {
    if (!this.authModal) return;

    const token = contextManager.getAuthToken();
    const user = contextManager.getCurrentUser();

    if (token && user) {
      // Show signed in view
      this.profileEmailEl.textContent = user.email;
      this.profileRoleEl.textContent = user.role || "Student";
      this.authSignedInView.classList.remove("hidden");
      this.authLoginForm.classList.add("hidden");
      this.authTokenForm.classList.add("hidden");
      this.tabLoginBtn.parentElement.classList.add("hidden");
    } else {
      this.authSignedInView.classList.add("hidden");
      this.tabLoginBtn.parentElement.classList.remove("hidden");
      this.showAuthTab("login");
    }

    if (reasonMessage) {
      this.loginErrorMsg.textContent = reasonMessage;
      this.loginErrorMsg.classList.remove("hidden");
    } else {
      this.loginErrorMsg.classList.add("hidden");
      this.tokenErrorMsg.classList.add("hidden");
    }

    this.authModal.classList.remove("hidden");
    if (this.loginEmailInput && !token) {
      this.loginEmailInput.focus();
    }
  }

  closeAuthModal() {
    if (this.authModal) {
      this.authModal.classList.add("hidden");
    }
  }

  showAuthTab(tabName) {
    if (tabName === "login") {
      this.tabLoginBtn.classList.add("active");
      this.tabTokenBtn.classList.remove("active");
      this.authLoginForm.classList.remove("hidden");
      this.authTokenForm.classList.add("hidden");
    } else {
      this.tabLoginBtn.classList.remove("active");
      this.tabTokenBtn.classList.add("active");
      this.authLoginForm.classList.add("hidden");
      this.authTokenForm.classList.remove("hidden");
    }
  }

  async handleLoginSubmit() {
    const email = this.loginEmailInput.value.trim();
    const password = this.loginPasswordInput.value;
    const submitBtn = document.getElementById("login-submit-btn");

    if (!email || !password) return;

    this.loginErrorMsg.classList.add("hidden");
    submitBtn.disabled = true;
    submitBtn.textContent = "Signing in...";

    try {
      const data = await apiClient.login(email, password);

      if (data && data.access_token) {
        this.closeAuthModal();
        this.showNotice(`Signed in as ${email}`, "info");

        // Load existing conversation history for this session now that we are authenticated
        const currentCtx = contextManager.getContext();
        if (currentCtx.sessionId) {
          await this.loadExistingHistory(currentCtx.sessionId, data.access_token);
        }

        contextManager.setAuthToken(data.access_token, data.user || { email });

        // If there was a pending question waiting for auth, resume it now
        if (this.pendingQuestion) {
          const q = this.pendingQuestion;
          this.pendingQuestion = null;
          await this.submitPrompt(q);
        }
      } else {
        throw new Error("Login did not return an access token.");
      }
    } catch (err) {
      this.loginErrorMsg.textContent = err.message || "Failed to sign in. Please check your credentials.";
      this.loginErrorMsg.classList.remove("hidden");
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Sign In";
    }
  }

  handleTokenSubmit() {
    const rawToken = this.manualTokenInput.value.trim();
    if (!rawToken) {
      this.tokenErrorMsg.textContent = "Please paste a valid JWT token string.";
      this.tokenErrorMsg.classList.remove("hidden");
      return;
    }

    this.closeAuthModal();
    this.showNotice("Authorization token saved.", "info");

    const currentCtx = contextManager.getContext();
    if (currentCtx.sessionId) {
      this.loadExistingHistory(currentCtx.sessionId, rawToken);
    }

    contextManager.setAuthToken(rawToken);

    if (this.pendingQuestion) {
      const q = this.pendingQuestion;
      this.pendingQuestion = null;
      this.submitPrompt(q);
    }
  }

  handleTextareaInput() {
    const text = this.textarea.value;
    const length = text.length;
    const maxLength = 1000;

    // Auto resize textarea height
    this.textarea.style.height = "auto";
    const newHeight = Math.min(this.textarea.scrollHeight, 120);
    this.textarea.style.height = `${newHeight}px`;

    // Character counter
    if (this.charCounter) {
      this.charCounter.textContent = `${length}/${maxLength}`;
      if (length >= maxLength) {
        this.charCounter.className = "char-counter limit";
      } else if (length > maxLength * 0.85) {
        this.charCounter.className = "char-counter warning";
      } else {
        this.charCounter.className = "char-counter";
      }
    }

    // Send button state
    const hasText = text.trim().length > 0;
    this.sendButton.disabled = !hasText || this.isSubmitting;
  }

  async handleUserSubmit() {
    if (this.isSubmitting) return;

    const question = this.textarea.value.trim();
    if (!question) return;

    // Reset textarea
    this.textarea.value = "";
    this.handleTextareaInput();

    await this.submitPrompt(question);
  }

  async submitPrompt(questionText) {
    if (this.isSubmitting) return;

    const ctx = contextManager.getContext();
    const validation = contextManager.validateContext();

    if (!validation.isValid) {
      this.showNotice("Cannot send question: missing lesson identifiers (course_id/video_id).", "error");
      return;
    }

    // Proactively check for authentication
    if (!ctx.authToken) {
      this.pendingQuestion = questionText;
      this.openAuthModal("Authentication required: Please sign in to submit your question.");
      return;
    }

    // Render user message
    chatRenderer.appendUserMessage(questionText);

    // Lock submission state
    this.setSubmittingState(true);
    chatRenderer.setTyping(true);

    let streamHandle = null;

    try {
      // Initialize streaming assistant bubble
      streamHandle = chatRenderer.startStreamingAssistantMessage();
      chatRenderer.setTyping(false); // Real-time stream replaces pulsing dots
      chatRenderer.setStatus("busy", "Generating...");

      await apiClient.sendQuestionStream({
        input: questionText,
        courseId: ctx.courseId,
        videoId: ctx.videoId,
        sessionId: ctx.sessionId,
        token: ctx.authToken,
        onChunk: (_chunk, fullText) => {
          chatRenderer.updateStreamingAssistantMessage(streamHandle, fullText);
        }
      });

      chatRenderer.finishStreamingAssistantMessage(streamHandle);
      chatRenderer.setStatus("online", "Ready");

    } catch (err) {
      if (streamHandle && streamHandle.row) {
        streamHandle.row.remove();
      }
      chatRenderer.setTyping(false);
      chatRenderer.setStatus("error", "Error");

      const isAuthError = err.status === 401;
      const userFacingMsg = err.message || "An unexpected error occurred.";

      if (isAuthError) {
        this.pendingQuestion = questionText;
      }

      chatRenderer.appendErrorMessage(userFacingMsg, {
        onRetry: () => {
          this.submitPrompt(questionText);
        },
        onAuth: isAuthError
          ? () => {
              this.openAuthModal("Session expired or missing. Please sign in again.");
            }
          : null
      });

      if (isAuthError) {
        this.openAuthModal("Session expired or missing. Please sign in to proceed.");
      }

      console.error("[CourseAssistant] Question failed:", err);
    } finally {
      this.setSubmittingState(false);
    }
  }

  async loadExistingHistory(sessionId, token) {
    if (!sessionId || !token || this.isLoadingHistory) return;

    this.isLoadingHistory = true;
    try {
      const history = await apiClient.getChatHistory(sessionId, token);
      if (history && history.length > 0) {
        chatRenderer.clearMessages();
        chatRenderer.setWelcomeVisible(false);

        history.forEach((msg) => {
          const role = (msg.role || "").trim().toLowerCase();
          // Check for Assistant/AI vs all human roles ("user", "student", "instructor")
          if (role === "assistant" || role === "ai" || role === "bot") {
            chatRenderer.appendAssistantMessage(msg.content, { id: msg.id });
          } else {
            chatRenderer.appendUserMessage(msg.content);
          }
        });

        chatRenderer.scrollToBottom(true);
      }
    } catch (err) {
      console.warn("[CourseAssistant] Could not load chat history:", err);
    } finally {
      this.isLoadingHistory = false;
    }
  }

  handleNewChat() {
    const newSessionId = contextManager.startNewSession();
    chatRenderer.clearMessages();
    chatRenderer.setStatus("online", "Ready");
    this.hideNotice();
    if (this.textarea) {
      this.textarea.focus();
    }
    console.info("[CourseAssistant] Started new conversation session:", newSessionId);
  }

  setSubmittingState(isSubmitting) {
    this.isSubmitting = isSubmitting;
    if (this.sendButton) {
      this.sendButton.disabled = isSubmitting || !this.textarea.value.trim();
    }
    if (this.textarea) {
      if (isSubmitting) {
        this.textarea.setAttribute("aria-busy", "true");
      } else {
        this.textarea.removeAttribute("aria-busy");
      }
    }
  }

  showNotice(message, type = "error") {
    if (!this.noticeBanner || !this.noticeContent) return;
    this.noticeContent.textContent = message;
    this.noticeBanner.className = `notice-banner ${type}`;
    this.noticeBanner.classList.remove("hidden");
  }

  hideNotice() {
    if (!this.noticeBanner) return;
    this.noticeBanner.classList.add("hidden");
  }
}

// Instantiate and start
const app = new AssistantApp();
document.addEventListener("DOMContentLoaded", () => {
  app.init();
});
