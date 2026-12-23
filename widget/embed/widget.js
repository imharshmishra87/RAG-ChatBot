/**
 * Chatbot-as-a-Service (CaaS) Drop-in Embed SDK
 * Enables 1-line integration on any 3rd-party course platform or LMS.
 * 
 * Usage:
 * <script src="http://127.0.0.1:5173/embed/widget.js"
 *   data-api-base="http://127.0.0.1:8000"
 *   data-tenant="test_org_alpha"
 *   data-course="alpha_cs50"
 *   data-video="lec_01_binary"
 *   data-title="Introduction to Binary"
 *   defer>
 * </script>
 */

(function () {
  "use strict";

  // Prevent multiple initializations
  if (window.CaasChatbotInitialized) return;
  window.CaasChatbotInitialized = true;

  // 1. Detect configuration from current script tag
  const currentScript = document.currentScript || (function () {
    const scripts = document.getElementsByTagName("script");
    return scripts[scripts.length - 1];
  })();

  const inferredApiBase = (function () {
    try {
      if (currentScript && currentScript.src) {
        const parsed = new URL(currentScript.src, window.location.href);
        if (!["5173", "3000"].includes(parsed.port)) {
          return parsed.origin;
        }
      }
    } catch (_) {}
    return "http://127.0.0.1:8000";
  })();

  const config = {
    apiBase: ((currentScript && currentScript.getAttribute("data-api-base")) || inferredApiBase).replace(/\/+$/, ""),
    tenantId: (currentScript && currentScript.getAttribute("data-tenant")) || "default",
    courseId: (currentScript && currentScript.getAttribute("data-course")) || "demo_course",
    videoId: (currentScript && currentScript.getAttribute("data-video")) || "demo_video",
    videoTitle: (currentScript && currentScript.getAttribute("data-title")) || "Lecture Overview",
    position: (currentScript && currentScript.getAttribute("data-position")) || "bottom-right",
    themeColor: (currentScript && currentScript.getAttribute("data-theme")) || "#6366f1",
  };

  // Generate or retrieve persistent student session UUID
  let sessionId = sessionStorage.getItem("caas_student_session");
  if (!sessionId) {
    sessionId = "caas_sess_" + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
    sessionStorage.setItem("caas_student_session", sessionId);
  }

  // 2. Inject Styles
  const styleEl = document.createElement("style");
  styleEl.textContent = `
    .caas-launcher-btn {
      position: fixed;
      ${config.position === "bottom-left" ? "left: 24px;" : "right: 24px;"}
      bottom: 24px;
      z-index: 999999;
      width: 58px;
      height: 58px;
      border-radius: 50%;
      background: linear-gradient(135deg, ${config.themeColor}, #8b5cf6);
      box-shadow: 0 8px 24px rgba(99, 102, 241, 0.45);
      border: none;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      color: white;
      transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    .caas-launcher-btn:hover {
      transform: scale(1.08) rotate(4deg);
      box-shadow: 0 12px 30px rgba(99, 102, 241, 0.6);
    }
    .caas-window {
      position: fixed;
      ${config.position === "bottom-left" ? "left: 24px;" : "right: 24px;"}
      bottom: 96px;
      z-index: 999999;
      width: 400px;
      max-width: calc(100vw - 32px);
      height: 600px;
      max-height: calc(100vh - 120px);
      background: #0f172a;
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-radius: 20px;
      box-shadow: 0 20px 40px rgba(0, 0, 0, 0.6);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      opacity: 0;
      transform: translateY(20px) scale(0.96);
      pointer-events: none;
      transition: all 0.28s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .caas-window.open {
      opacity: 1;
      transform: translateY(0) scale(1);
      pointer-events: auto;
    }
    .caas-header {
      background: rgba(30, 41, 59, 0.85);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      padding: 14px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .caas-header-title {
      color: #f8fafc;
      font-size: 14px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .caas-badge {
      display: inline-block;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #10b981;
      box-shadow: 0 0 8px #10b981;
    }
    .caas-header-actions button {
      background: none;
      border: none;
      color: #94a3b8;
      cursor: pointer;
      padding: 4px 6px;
      border-radius: 6px;
      transition: all 0.2s;
    }
    .caas-header-actions button:hover {
      color: #f8fafc;
      background: rgba(255, 255, 255, 0.1);
    }
    .caas-submeta {
      font-size: 11px;
      color: #94a3b8;
      padding: 6px 18px;
      background: rgba(15, 23, 42, 0.6);
      border-bottom: 1px solid rgba(255, 255, 255, 0.05);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .caas-messages {
      flex: 1;
      overflow-y: auto;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .caas-msg {
      max-width: 85%;
      padding: 10px 14px;
      border-radius: 14px;
      font-size: 13.5px;
      line-height: 1.45;
      word-break: break-word;
    }
    .caas-msg-user {
      align-self: flex-end;
      background: linear-gradient(135deg, ${config.themeColor}, #7c3aed);
      color: white;
      border-bottom-right-radius: 4px;
    }
    .caas-msg-bot {
      align-self: flex-start;
      background: #1e293b;
      color: #e2e8f0;
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-bottom-left-radius: 4px;
    }
    .caas-msg-bot code {
      background: rgba(0, 0, 0, 0.35);
      padding: 2px 5px;
      border-radius: 4px;
      font-family: monospace;
      font-size: 12px;
    }
    .caas-chips {
      padding: 8px 16px;
      display: flex;
      gap: 6px;
      overflow-x: auto;
      scrollbar-width: none;
    }
    .caas-chip {
      background: rgba(99, 102, 241, 0.12);
      border: 1px solid rgba(99, 102, 241, 0.3);
      color: #a5b4fc;
      font-size: 11.5px;
      padding: 4px 10px;
      border-radius: 999px;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.2s;
    }
    .caas-chip:hover {
      background: rgba(99, 102, 241, 0.25);
      color: #fff;
    }
    .caas-input-area {
      padding: 12px 16px;
      background: #1e293b;
      border-top: 1px solid rgba(255, 255, 255, 0.08);
      display: flex;
      gap: 8px;
      align-items: center;
    }
    .caas-input {
      flex: 1;
      background: #0f172a;
      border: 1px solid rgba(255, 255, 255, 0.15);
      border-radius: 12px;
      color: #fff;
      padding: 10px 14px;
      font-size: 13px;
      resize: none;
      outline: none;
      height: 42px;
      max-height: 100px;
      box-sizing: border-box;
      font-family: inherit;
    }
    .caas-input:focus {
      border-color: ${config.themeColor};
    }
    .caas-send-btn {
      width: 38px;
      height: 38px;
      border-radius: 10px;
      background: ${config.themeColor};
      color: white;
      border: none;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: opacity 0.2s;
    }
    .caas-send-btn:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
  `;
  document.head.appendChild(styleEl);

  // 3. Create DOM Elements
  const launcherBtn = document.createElement("button");
  launcherBtn.className = "caas-launcher-btn";
  launcherBtn.setAttribute("aria-label", "Open AI Course Assistant");
  launcherBtn.innerHTML = `
    <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12 2a2 2 0 0 1 2 2v2a2 2 0 0 1-2 2 2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"></path>
      <path d="M4 11v2a8 8 0 0 0 16 0v-2"></path>
      <rect x="2" y="9" width="20" height="8" rx="4"></rect>
      <line x1="8" y1="13" x2="8" y2="13.01"></line>
      <line x1="16" y1="13" x2="16" y2="13.01"></line>
    </svg>
  `;

  const chatWin = document.createElement("div");
  chatWin.className = "caas-window";
  chatWin.innerHTML = `
    <div class="caas-header">
      <div class="caas-header-title">
        <span class="caas-badge"></span>
        <span>AI Lecture Tutor</span>
      </div>
      <div class="caas-header-actions">
        <button id="caas-reset-btn" title="Reset Session">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>
        </button>
        <button id="caas-close-btn" title="Close">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
    </div>
    <div class="caas-submeta" id="caas-context-label">
      📖 ${escapeHtml(config.videoTitle)} (${escapeHtml(config.videoId)})
    </div>
    <div class="caas-messages" id="caas-msgs">
      <div class="caas-msg caas-msg-bot">
        👋 Hi! I'm your AI lecture assistant. Ask me anything about <strong>${escapeHtml(config.videoTitle)}</strong>!
      </div>
    </div>
    <div class="caas-chips">
      <div class="caas-chip" data-prompt="Summarize this lecture in 3 key points">⚡ 3-Point Summary</div>
      <div class="caas-chip" data-prompt="Explain the most important concept in simple terms">💡 Explain Simply</div>
      <div class="caas-chip" data-prompt="Give me a quick practice question on this topic">📝 Practice Quiz</div>
    </div>
    <div class="caas-input-area">
      <textarea class="caas-input" id="caas-input" placeholder="Ask about this video... (Enter to send)"></textarea>
      <button class="caas-send-btn" id="caas-send-btn">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
      </button>
    </div>
  `;

  document.body.appendChild(launcherBtn);
  document.body.appendChild(chatWin);

  // 4. Element references
  const msgsContainer = chatWin.querySelector("#caas-msgs");
  const inputEl = chatWin.querySelector("#caas-input");
  const sendBtn = chatWin.querySelector("#caas-send-btn");
  const closeBtn = chatWin.querySelector("#caas-close-btn");
  const resetBtn = chatWin.querySelector("#caas-reset-btn");
  const contextLabel = chatWin.querySelector("#caas-context-label");

  let isStreaming = false;

  // 5. Open / Close Toggle
  function toggleChat() {
    chatWin.classList.toggle("open");
    if (chatWin.classList.contains("open")) {
      inputEl.focus();
    }
  }

  launcherBtn.addEventListener("click", toggleChat);
  closeBtn.addEventListener("click", toggleChat);

  // Reset Session
  resetBtn.addEventListener("click", () => {
    sessionId = "caas_sess_" + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
    sessionStorage.setItem("caas_student_session", sessionId);
    msgsContainer.innerHTML = `
      <div class="caas-msg caas-msg-bot">
        🔄 New session started. What would you like to explore about <strong>${escapeHtml(config.videoTitle)}</strong>?
      </div>
    `;
  });

  // Prompt chips
  chatWin.querySelectorAll(".caas-chip").forEach(chip => {
    chip.addEventListener("click", () => {
      const prompt = chip.getAttribute("data-prompt");
      if (prompt && !isStreaming) {
        inputEl.value = prompt;
        sendMessage();
      }
    });
  });

  // Input listeners
  inputEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
  sendBtn.addEventListener("click", sendMessage);

  // 6. Send & Stream Engine
  async function sendMessage() {
    const text = inputEl.value.trim();
    if (!text || isStreaming) return;

    // Add user message
    appendMessage(text, "user");
    inputEl.value = "";
    isStreaming = true;
    sendBtn.disabled = true;

    // Create placeholder for streaming bot answer
    const botMsgEl = appendMessage("", "bot");
    let accumulated = "";

    try {
      const response = await fetch(`${config.apiBase}/api/v1/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Tenant-ID": config.tenantId,
        },
        body: JSON.stringify({
          input: text,
          course_id: config.courseId,
          video_id: config.videoId,
          session_id: sessionId,
          tenant_id: config.tenantId,
        }),
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => ({}));
        throw new Error(errJson.detail || `Server returned ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith("data: ")) {
            const rawData = trimmed.replace("data: ", "");
            if (rawData === "[DONE]") break;

            try {
              const parsed = JSON.parse(rawData);
              if (parsed.chunk) {
                accumulated += parsed.chunk;
                botMsgEl.innerHTML = renderMarkdown(accumulated);
                msgsContainer.scrollTop = msgsContainer.scrollHeight;
              } else if (parsed.error) {
                accumulated = `⚠️ ${parsed.error}`;
                botMsgEl.innerHTML = renderMarkdown(accumulated);
              }
            } catch (e) {
              // Ignore non-json chunks
            }
          }
        }
      }
    } catch (err) {
      botMsgEl.innerHTML = `<span style="color:#f87171;">⚠️ ${escapeHtml(err.message)}</span>`;
    } finally {
      isStreaming = false;
      sendBtn.disabled = false;
      inputEl.focus();
    }
  }

  function appendMessage(text, sender) {
    const el = document.createElement("div");
    el.className = `caas-msg caas-msg-${sender}`;
    el.innerHTML = renderMarkdown(text);
    msgsContainer.appendChild(el);
    msgsContainer.scrollTop = msgsContainer.scrollHeight;
    return el;
  }

  function escapeHtml(str) {
    return (str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function renderMarkdown(raw) {
    if (!raw) return "";
    let safe = escapeHtml(raw);

    // 1. Clean markdown headings: "### Title" -> styled bold header
    safe = safe.replace(/^#{1,4}\s+(.*?)$/gm, '<strong style="display:block;margin:8px 0 3px;color:#a5b4fc;font-size:13.5px;">$1</strong>');

    // 2. Convert LaTeX block $$...$$ and inline $...$ into clean code badges
    safe = safe.replace(/\$\$([^$]+)\$\$/g, '<code>$1</code>');
    safe = safe.replace(/\$([^$\n]+)\$/g, '<code>$1</code>');

    // 3. Bold **text**
    safe = safe.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");

    // 4. Inline `code`
    safe = safe.replace(/`([^`]+)`/g, "<code>$1</code>");

    // 5. Line breaks
    safe = safe.replace(/\n/g, "<br/>");
    return safe;
  }

  // 7. Global API for Host LMS page interaction
  window.CaasChatbot = {
    setLesson: function (data) {
      if (!data) return;
      if (data.course_id) config.courseId = data.course_id;
      if (data.video_id) config.videoId = data.video_id;
      if (data.video_title) config.videoTitle = data.video_title;

      contextLabel.textContent = `📖 ${config.videoTitle} (${config.videoId})`;
      appendMessage(`📌 *Switched context to ${config.videoTitle}*`, "bot");
    },
    open: function () {
      chatWin.classList.add("open");
      inputEl.focus();
    },
    close: function () {
      chatWin.classList.remove("open");
    },
    toggle: toggleChat,
  };

  // Support postMessage from parent iframe or host window
  window.addEventListener("message", (e) => {
    if (e.data && e.data.type === "SET_LESSON_CONTEXT") {
      window.CaasChatbot.setLesson(e.data);
    }
  });

})();
