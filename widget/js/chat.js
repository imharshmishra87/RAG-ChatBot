/**
 * Chat View and DOM Renderer Module
 * Handles safe rendering, message management, scroll behavior, and UI states.
 */

class ChatRenderer {
  constructor() {
    this.messagesContainer = null;
    this.viewport = null;
    this.welcomeCard = null;
    this.typingIndicator = null;
    this.statusBadge = null;
    this.userScrolledUp = false;
  }

  init({ messagesContainer, viewport, welcomeCard, typingIndicator, statusBadge }) {
    this.messagesContainer = messagesContainer;
    this.viewport = viewport;
    this.welcomeCard = welcomeCard;
    this.typingIndicator = typingIndicator;
    this.statusBadge = statusBadge;

    this.bindScrollListener();
  }

  bindScrollListener() {
    if (!this.viewport) return;
    this.viewport.addEventListener("scroll", () => {
      const threshold = 60;
      const distanceFromBottom = this.viewport.scrollHeight - (this.viewport.scrollTop + this.viewport.clientHeight);
      this.userScrolledUp = distanceFromBottom > threshold;
    }, { passive: true });
  }

  scrollToBottom(force = false) {
    if (!this.viewport) return;
    if (force || !this.userScrolledUp) {
      this.viewport.scrollTop = this.viewport.scrollHeight;
    }
  }

  setWelcomeVisible(visible) {
    if (!this.welcomeCard) return;
    if (visible) {
      this.welcomeCard.classList.remove("hidden");
    } else {
      this.welcomeCard.classList.add("hidden");
    }
  }

  setTyping(isTyping) {
    if (!this.typingIndicator) return;
    if (isTyping) {
      this.typingIndicator.classList.remove("hidden");
      this.scrollToBottom();
      this.setStatus("busy", "Thinking...");
    } else {
      this.typingIndicator.classList.add("hidden");
      this.setStatus("online", "Ready");
    }
  }

  setStatus(state, text) {
    if (!this.statusBadge) return;
    this.statusBadge.className = `status-indicator ${state}`;
    const textEl = this.statusBadge.querySelector(".status-text");
    if (textEl) textEl.textContent = text;
  }

  clearMessages() {
    if (!this.messagesContainer) return;
    this.messagesContainer.innerHTML = "";
    this.setWelcomeVisible(true);
    this.userScrolledUp = false;
  }

  appendUserMessage(text) {
    this.setWelcomeVisible(false);

    const row = document.createElement("div");
    row.className = "message-row user";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";

    const content = document.createElement("div");
    content.className = "message-content";
    content.textContent = text;

    const meta = document.createElement("div");
    meta.className = "message-meta";
    meta.textContent = this.formatTime(new Date());

    bubble.appendChild(content);
    bubble.appendChild(meta);
    row.appendChild(bubble);

    this.messagesContainer.appendChild(row);
    this.scrollToBottom(true);

    return row;
  }

  appendAssistantMessage(text, { sources = null, id = null } = {}) {
    this.setWelcomeVisible(false);

    const row = document.createElement("div");
    row.className = "message-row assistant";
    if (id) row.dataset.messageId = id;

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";

    const content = document.createElement("div");
    content.className = "message-content";
    this.renderFormattedContent(content, text);

    bubble.appendChild(content);

    // Render sources if supplied by backend (no fabrication)
    if (sources && Array.isArray(sources) && sources.length > 0) {
      const sourcesBox = document.createElement("div");
      sourcesBox.className = "sources-container";

      const label = document.createElement("span");
      label.className = "sources-label";
      label.textContent = "Transcript References:";
      sourcesBox.appendChild(label);

      const chips = document.createElement("div");
      chips.className = "sources-chips";

      sources.forEach((src) => {
        const chip = document.createElement("span");
        chip.className = "source-chip";
        chip.textContent = String(src);
        chips.appendChild(chip);
      });

      sourcesBox.appendChild(chips);
      bubble.appendChild(sourcesBox);
    }

    const meta = document.createElement("div");
    meta.className = "message-meta";
    meta.textContent = `Course Assistant • ${this.formatTime(new Date())}`;
    bubble.appendChild(meta);

    row.appendChild(bubble);
    this.messagesContainer.appendChild(row);
    this.scrollToBottom();

    return row;
  }

  /**
   * Initializes a live streaming assistant bubble with blinking cursor.
   */
  startStreamingAssistantMessage() {
    this.setWelcomeVisible(false);

    const row = document.createElement("div");
    row.className = "message-row assistant streaming";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";

    const content = document.createElement("div");
    content.className = "message-content";

    const cursor = document.createElement("span");
    cursor.className = "streaming-cursor";
    cursor.textContent = "▍";

    bubble.appendChild(content);
    bubble.appendChild(cursor);

    const meta = document.createElement("div");
    meta.className = "message-meta";
    meta.textContent = `Course Assistant • ${this.formatTime(new Date())}`;
    bubble.appendChild(meta);

    row.appendChild(bubble);
    this.messagesContainer.appendChild(row);
    this.scrollToBottom();

    return { row, content, cursor, bubble };
  }

  /**
   * Progressively updates text inside the streaming bubble as bits arrive.
   */
  updateStreamingAssistantMessage({ content }, fullText) {
    content.innerHTML = "";
    this.renderFormattedContent(content, fullText);
    this.scrollToBottom();
  }

  /**
   * Finalizes the streaming bubble once the stream terminates.
   */
  finishStreamingAssistantMessage({ row, cursor }) {
    if (cursor) cursor.remove();
    if (row) row.classList.remove("streaming");
    this.scrollToBottom();
  }

  appendErrorMessage(errorMessage, { onRetry = null, onAuth = null } = {}) {
    this.setWelcomeVisible(false);

    const row = document.createElement("div");
    row.className = "message-row assistant";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble error-state";

    const content = document.createElement("div");
    content.className = "message-content";
    content.textContent = errorMessage;
    bubble.appendChild(content);

    const actionsContainer = document.createElement("div");
    actionsContainer.className = "message-actions";

    if (onAuth && typeof onAuth === "function") {
      const authBtn = document.createElement("button");
      authBtn.type = "button";
      authBtn.className = "auth-action-btn";
      authBtn.textContent = "🔑 Sign In to Assistant";
      authBtn.addEventListener("click", () => {
        onAuth();
      });
      actionsContainer.appendChild(authBtn);
    }

    if (onRetry && typeof onRetry === "function") {
      const retryBtn = document.createElement("button");
      retryBtn.type = "button";
      retryBtn.className = "retry-action";
      retryBtn.textContent = "↻ Retry question";
      retryBtn.addEventListener("click", () => {
        row.remove();
        onRetry();
      });
      actionsContainer.appendChild(retryBtn);
    }

    if (actionsContainer.hasChildNodes()) {
      bubble.appendChild(actionsContainer);
    }

    row.appendChild(bubble);
    this.messagesContainer.appendChild(row);
    this.scrollToBottom();

    return row;
  }

  renderFormattedContent(container, text) {
    if (!text) return;

    const parts = text.split(/(```[\s\S]*?```)/g);

    parts.forEach((part) => {
      if (part.startsWith("```") && part.endsWith("```")) {
        const pre = document.createElement("pre");
        const code = document.createElement("code");
        const rawCode = part.slice(3, -3).replace(/^[a-zA-Z0-9_-]+\n/, "");
        code.textContent = rawCode.trim();
        pre.appendChild(code);
        container.appendChild(pre);
      } else {
        const paragraphs = part.split(/\n\s*\n/);
        paragraphs.forEach((para) => {
          const trimmed = para.trim();
          if (trimmed.length === 0) return;

          const lines = trimmed.split("\n");
          const isBulletList = lines.length > 1 && lines.every((line) => /^[-*]\s+/.test(line.trim()));

          if (isBulletList) {
            const ul = document.createElement("ul");
            ul.className = "message-list";
            lines.forEach((line) => {
              const li = document.createElement("li");
              const itemText = line.trim().replace(/^[-*]\s+/, "");
              this.renderInlineFormatting(li, itemText);
              ul.appendChild(li);
            });
            container.appendChild(ul);
          } else if (/^#{1,4}\s+/.test(trimmed)) {
            const h = document.createElement("h4");
            h.className = "message-heading";
            const headingText = trimmed.replace(/^#{1,4}\s+/, "");
            this.renderInlineFormatting(h, headingText);
            container.appendChild(h);
          } else {
            const p = document.createElement("p");
            this.renderInlineFormatting(p, trimmed);
            container.appendChild(p);
          }
        });
      }
    });
  }

  renderInlineFormatting(paragraphElement, text) {
    if (!text) return;

    // Convert LaTeX math delimiters $$...$$ and $...$ into inline code tokens `...`
    const cleanedText = text
      .replace(/\$\$([^$]+)\$\$/g, '`$1`')
      .replace(/\$([^$\n]+)\$/g, '`$1`');

    const tokens = cleanedText.split(/(`[^`]+`|\*\*[^*]+\*\*)/g);

    tokens.forEach((piece) => {
      if (!piece) return;
      if (piece.startsWith("`") && piece.endsWith("`") && piece.length >= 2) {
        const code = document.createElement("code");
        code.textContent = piece.slice(1, -1);
        paragraphElement.appendChild(code);
      } else if (piece.startsWith("**") && piece.endsWith("**") && piece.length >= 4) {
        const strong = document.createElement("strong");
        strong.textContent = piece.slice(2, -2);
        paragraphElement.appendChild(strong);
      } else {
        paragraphElement.appendChild(document.createTextNode(piece));
      }
    });
  }

  formatTime(date) {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }
}

export const chatRenderer = new ChatRenderer();
