document.addEventListener("DOMContentLoaded", () => {
  // Determine API base URL:
  // 1. If served directly by FastAPI on port 8000 (e.g. http://localhost:8000/ui), use window.location.origin.
  // 2. If served by VS Code Live Server (port 5500, 3000, etc.) or file://, connect to FastAPI at http://127.0.0.1:8000.
  let API_BASE = "http://127.0.0.1:8000";
  if (window.location.protocol.startsWith("http") && (window.location.port === "8000" || window.location.port === "")) {
    API_BASE = window.location.origin.replace(/\/+$/, "");
  }
  console.log(`[Adaptive LLM Router] Target backend API: ${API_BASE}`);

  // Elements
  const chatForm = document.getElementById("chat-form");
  const promptInput = document.getElementById("prompt-input");
  const submitBtn = document.getElementById("submit-btn");
  const btnSpinner = document.getElementById("btn-spinner");
  const charCount = document.getElementById("char-count");
  const presetButtons = document.querySelectorAll(".preset-btn");

  // Health indicators
  const ollamaStatusPill = document.getElementById("ollama-status");
  const groqStatusPill = document.getElementById("groq-status");

  // Routing visualizer elements
  const pipelineStatusBadge = document.getElementById("pipeline-status-badge");
  const activeTierTag = document.getElementById("active-tier-tag");
  const tierCardLow = document.getElementById("tier-card-low");
  const tierCardMedium = document.getElementById("tier-card-medium");
  const tierCardHigh = document.getElementById("tier-card-high");
  const fallbackBanner = document.getElementById("fallback-banner");
  const fallbackMessage = document.getElementById("fallback-message");

  // Classification info
  const confidenceBadge = document.getElementById("confidence-badge");
  const reasoningTagsContainer = document.getElementById("reasoning-tags");
  const explanationText = document.getElementById("explanation-text");

  // Cost metrics
  const savingsPercentPill = document.getElementById("savings-percent-pill");
  const adaptiveCostVal = document.getElementById("adaptive-cost-val");
  const baselineCostVal = document.getElementById("baseline-cost-val");
  const savingsAmountVal = document.getElementById("savings-amount-val");
  const savingsMeterText = document.getElementById("savings-meter-text");
  const savingsMeterBar = document.getElementById("savings-meter-bar");
  const costNotes = document.getElementById("cost-notes");

  // Telemetry
  const classificationLatencyVal = document.getElementById("classification-latency-val");
  const generationLatencyVal = document.getElementById("generation-latency-val");
  const totalLatencyVal = document.getElementById("total-latency-val");
  const inputTokensVal = document.getElementById("input-tokens-val");
  const outputTokensVal = document.getElementById("output-tokens-val");
  const totalTokensVal = document.getElementById("total-tokens-val");

  // Response
  const activeModelBadge = document.getElementById("active-model-badge");
  const responseContent = document.getElementById("response-content");
  const copyBtn = document.getElementById("copy-btn");

  // Memory elements
  const convIdShort = document.getElementById("conv-id-short");
  const conversationSelect = document.getElementById("conversation-select");
  const newChatBtn = document.getElementById("new-chat-btn");
  const memorySavingsPill = document.getElementById("memory-savings-pill");
  const summarizerBadge = document.getElementById("summarizer-badge");
  const rawTokensVal = document.getElementById("raw-tokens-val");
  const optTokensVal = document.getElementById("opt-tokens-val");
  const reductionPctVal = document.getElementById("reduction-pct-val");
  const memorySummaryText = document.getElementById("memory-summary-text");

  // Authentication elements
  const authOverlay = document.getElementById("auth-overlay");
  const tabLoginBtn = document.getElementById("tab-login-btn");
  const tabSignupBtn = document.getElementById("tab-signup-btn");
  const authAlert = document.getElementById("auth-alert");
  const loginForm = document.getElementById("login-form");
  const loginIdentifier = document.getElementById("login-identifier");
  const loginPassword = document.getElementById("login-password");
  const loginSubmitBtn = document.getElementById("login-submit-btn");
  const loginSpinner = document.getElementById("login-spinner");
  const loginPwdToggle = document.getElementById("login-pwd-toggle");
  const signupForm = document.getElementById("signup-form");
  const signupFullname = document.getElementById("signup-fullname");
  const signupUsername = document.getElementById("signup-username");
  const signupEmail = document.getElementById("signup-email");
  const signupPassword = document.getElementById("signup-password");
  const signupConfirmPassword = document.getElementById("signup-confirm-password");
  const signupSubmitBtn = document.getElementById("signup-submit-btn");
  const signupSpinner = document.getElementById("signup-spinner");
  const signupPwdToggle = document.getElementById("signup-pwd-toggle");
  const signupConfirmPwdToggle = document.getElementById("signup-confirm-pwd-toggle");
  const switchToSignup = document.getElementById("switch-to-signup");
  const switchToLogin = document.getElementById("switch-to-login");
  const userProfilePill = document.getElementById("user-profile-pill");
  const userDisplayName = document.getElementById("user-display-name");
  const logoutBtn = document.getElementById("logout-btn");

  // Auth Helpers
  function getAuthToken() {
    return localStorage.getItem("access_token");
  }

  function setAuthToken(token) {
    if (token) {
      localStorage.setItem("access_token", token);
    } else {
      localStorage.removeItem("access_token");
    }
  }

  function getAuthHeaders() {
    const headers = { "Content-Type": "application/json" };
    const token = getAuthToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
  }

  function showAuthAlert(message, type = "error") {
    if (!authAlert) return;
    authAlert.textContent = message;
    authAlert.className = `auth-alert ${type}`;
    authAlert.style.display = "block";
  }

  function hideAuthAlert() {
    if (authAlert) {
      authAlert.style.display = "none";
      authAlert.textContent = "";
    }
  }

  function showAuthModal(tab = "login") {
    if (!authOverlay) return;
    authOverlay.style.display = "flex";
    switchAuthTab(tab);
  }

  function hideAuthModal() {
    if (!authOverlay) return;
    authOverlay.style.display = "none";
    hideAuthAlert();
  }

  function switchAuthTab(tab) {
    hideAuthAlert();
    if (tab === "login") {
      tabLoginBtn.classList.add("active");
      tabSignupBtn.classList.remove("active");
      loginForm.style.display = "flex";
      signupForm.style.display = "none";
      loginIdentifier.focus();
    } else {
      tabSignupBtn.classList.add("active");
      tabLoginBtn.classList.remove("active");
      signupForm.style.display = "flex";
      loginForm.style.display = "none";
      signupFullname.focus();
    }
  }

  function setupPasswordToggle(inputEl, btnEl) {
    if (!inputEl || !btnEl) return;
    btnEl.addEventListener("click", () => {
      const isPwd = inputEl.type === "password";
      inputEl.type = isPwd ? "text" : "password";
      const icon = btnEl.querySelector(".pwd-icon");
      if (icon) icon.textContent = isPwd ? "🙈" : "👁️";
    });
  }

  setupPasswordToggle(loginPassword, loginPwdToggle);
  setupPasswordToggle(signupPassword, signupPwdToggle);
  setupPasswordToggle(signupConfirmPassword, signupConfirmPwdToggle);

  tabLoginBtn.addEventListener("click", () => switchAuthTab("login"));
  tabSignupBtn.addEventListener("click", () => switchAuthTab("signup"));
  switchToSignup.addEventListener("click", (e) => {
    e.preventDefault();
    switchAuthTab("signup");
  });
  switchToLogin.addEventListener("click", (e) => {
    e.preventDefault();
    switchAuthTab("login");
  });

  function renderUserProfile(user) {
    if (userDisplayName) {
      userDisplayName.textContent = user.username || user.full_name || "User";
      userDisplayName.title = `${user.full_name} (${user.email})`;
    }
    if (userProfilePill) userProfilePill.style.display = "inline-flex";
    if (logoutBtn) logoutBtn.style.display = "inline-block";
  }

  let latestResponseText = "";
  let activeSessionNonce = 0;
  let activeChatAbortController = null;
  let currentConversationId = localStorage.getItem("current_conversation_id");

  function invalidatePendingRequests() {
    activeSessionNonce += 1;
    if (activeChatAbortController) {
      try {
        activeChatAbortController.abort();
      } catch (_) {}
      activeChatAbortController = null;
    }
  }

  function resetDashboardUI(summaryMessage) {
    latestResponseText = "";
    if (promptInput) promptInput.value = "";
    if (charCount) charCount.textContent = "0 characters";
    resetTierHighlights();
    if (activeTierTag) {
      activeTierTag.textContent = "Awaiting";
      activeTierTag.style.color = "";
    }
    if (pipelineStatusBadge) {
      pipelineStatusBadge.textContent = "Standby";
      pipelineStatusBadge.style.background = "";
      pipelineStatusBadge.style.color = "";
    }
    if (activeModelBadge) activeModelBadge.textContent = "Awaiting Output";
    if (confidenceBadge) confidenceBadge.textContent = "Confidence: --";
    if (explanationText) {
      explanationText.textContent = "Submit a prompt to view detailed multi-dimensional complexity analysis.";
    }
    if (reasoningTagsContainer) {
      reasoningTagsContainer.innerHTML = '<span class="empty-tag-hint">Awaiting prompt classification...</span>';
    }
    if (adaptiveCostVal) adaptiveCostVal.textContent = "$0.000000";
    if (baselineCostVal) baselineCostVal.textContent = "$0.000000";
    if (savingsAmountVal) savingsAmountVal.textContent = "$0.000000";
    if (savingsPercentPill) savingsPercentPill.textContent = "--% Savings";
    if (savingsMeterBar) savingsMeterBar.style.width = "0%";
    if (savingsMeterText) savingsMeterText.textContent = "0% reduced";
    if (costNotes) {
      costNotes.textContent = "Ollama API cost is $0.00. Hardware and electricity are amortized locally.";
    }
    if (classificationLatencyVal) classificationLatencyVal.textContent = "-- s";
    if (generationLatencyVal) generationLatencyVal.textContent = "-- s";
    if (totalLatencyVal) totalLatencyVal.textContent = "-- s";
    if (inputTokensVal) inputTokensVal.textContent = "--";
    if (outputTokensVal) outputTokensVal.textContent = "--";
    if (totalTokensVal) totalTokensVal.textContent = "--";
    if (memorySavingsPill) memorySavingsPill.textContent = "0 Tokens Saved";
    if (summarizerBadge) {
      summarizerBadge.textContent = "Window Active";
      summarizerBadge.style.background = "";
      summarizerBadge.style.color = "";
    }
    if (rawTokensVal) rawTokensVal.textContent = "--";
    if (optTokensVal) optTokensVal.textContent = "--";
    if (reductionPctVal) reductionPctVal.textContent = "0.0%";
    if (memorySummaryText) {
      memorySummaryText.textContent =
        summaryMessage ||
        "No summary generated yet. Messages will be preserved and summarized when the conversation history reaches the configured threshold.";
    }
    if (responseContent) {
      responseContent.innerHTML = `
        <div class="placeholder-state">
          <div class="placeholder-icon">💬</div>
          <p>Type a prompt or choose a preset on the left, then click <strong>Route & Generate</strong>.</p>
          <p class="placeholder-sub">The system will dynamically evaluate reasoning complexity, route to the right model, and optimize memory via LangGraph.</p>
        </div>
      `;
    }
    if (submitBtn) submitBtn.disabled = false;
    if (btnSpinner) btnSpinner.style.display = "none";
  }

  function applyChatMetricsAndRouting(data, isRestored = false) {
    if (!data) return;

    if (pipelineStatusBadge) {
      pipelineStatusBadge.textContent = isRestored ? "Restored" : "Complete";
      pipelineStatusBadge.style.background = "rgba(16, 185, 129, 0.2)";
      pipelineStatusBadge.style.color = "#34d399";
    }

    if (data.classification && data.routing) {
      highlightRoute(
        data.classification.recommended_tier,
        data.routing.actual_model_used,
        data.routing.fallback_occurred,
        data.routing.fallback_reason
      );
      if (activeModelBadge) {
        activeModelBadge.textContent = isRestored
          ? `Restored from Session (${data.routing.actual_model_used})`
          : `${data.routing.actual_model_used} (${String(data.routing.provider || "").toUpperCase()})`;
      }
    }

    if (data.classification) {
      if (confidenceBadge && typeof data.classification.confidence === "number") {
        confidenceBadge.textContent = `Confidence: ${(data.classification.confidence * 100).toFixed(0)}%`;
      }
      if (explanationText) {
        explanationText.textContent = data.classification.explanation || "No explanation provided.";
      }
      if (reasoningTagsContainer) {
        reasoningTagsContainer.innerHTML = "";
        if (data.classification.reasoning_requirements && data.classification.reasoning_requirements.length > 0) {
          data.classification.reasoning_requirements.forEach((req) => {
            const tag = document.createElement("span");
            tag.className = "reasoning-tag";
            tag.textContent = req;
            reasoningTagsContainer.appendChild(tag);
          });
        } else {
          reasoningTagsContainer.innerHTML = '<span class="empty-tag-hint">Standard direct query</span>';
        }
      }
    }

    if (data.metrics && data.metrics.cost_analysis) {
      const cost = data.metrics.cost_analysis;
      if (adaptiveCostVal) adaptiveCostVal.textContent = `$${cost.adaptive_cost.toFixed(6)}`;
      if (baselineCostVal) baselineCostVal.textContent = `$${cost.baseline_cost.toFixed(6)}`;
      if (savingsAmountVal) savingsAmountVal.textContent = `+$${cost.savings_amount.toFixed(6)}`;
      if (savingsPercentPill) savingsPercentPill.textContent = `${cost.savings_percentage.toFixed(1)}% Savings`;
      const safePct = Math.max(0, Math.min(100, cost.savings_percentage));
      if (savingsMeterBar) savingsMeterBar.style.width = `${safePct}%`;
      if (savingsMeterText) savingsMeterText.textContent = `${cost.savings_percentage.toFixed(1)}% reduced`;
      if (costNotes) costNotes.textContent = cost.notes || "";
    }

    if (data.metrics) {
      if (classificationLatencyVal && typeof data.metrics.classification_latency === "number") {
        classificationLatencyVal.textContent = `${data.metrics.classification_latency.toFixed(3)} s`;
      }
      if (generationLatencyVal && typeof data.metrics.generation_latency === "number") {
        generationLatencyVal.textContent = `${data.metrics.generation_latency.toFixed(3)} s`;
      }
      if (totalLatencyVal && typeof data.metrics.total_latency === "number") {
        totalLatencyVal.textContent = `${data.metrics.total_latency.toFixed(3)} s`;
      }
      if (inputTokensVal) inputTokensVal.textContent = data.metrics.input_tokens !== null ? data.metrics.input_tokens : "--";
      if (outputTokensVal) outputTokensVal.textContent = data.metrics.output_tokens !== null ? data.metrics.output_tokens : "--";
      if (totalTokensVal) totalTokensVal.textContent = data.metrics.total_tokens !== null ? data.metrics.total_tokens : "--";

      if (data.metrics.memory_metrics) {
        const mem = data.metrics.memory_metrics;
        if (memorySavingsPill) {
          memorySavingsPill.textContent = `${mem.tokens_saved} Tokens Saved`;
        }
        if (rawTokensVal) rawTokensVal.textContent = mem.original_conversation_tokens;
        if (optTokensVal) optTokensVal.textContent = mem.optimized_context_tokens;
        if (reductionPctVal) {
          reductionPctVal.textContent = `${mem.token_reduction_percentage.toFixed(1)}%`;
        }
        if (summarizerBadge) {
          if (mem.summarization_triggered) {
            summarizerBadge.textContent = "Summarized (120B)";
            summarizerBadge.style.background = "rgba(16, 185, 129, 0.2)";
            summarizerBadge.style.color = "#34d399";
          } else {
            summarizerBadge.textContent = "Window Active";
            summarizerBadge.style.background = "";
            summarizerBadge.style.color = "";
          }
        }
      }
    }
  }

  function clearAuthSession() {
    invalidatePendingRequests();
    setAuthToken(null);
    localStorage.removeItem("current_user");
    localStorage.removeItem("cached_memory_summary");
    localStorage.removeItem("current_conversation_id");
    currentConversationId = null;
    if (convIdShort) convIdShort.textContent = "new";
    if (conversationSelect) {
      conversationSelect.innerHTML = '<option value="" style="background:var(--bg-secondary);">new</option>';
    }
    resetDashboardUI();
    if (userProfilePill) userProfilePill.style.display = "none";
    if (logoutBtn) logoutBtn.style.display = "none";
    showAuthModal("login");
  }

  // Handle Logout
  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearAuthSession();
      showAuthAlert("You have been signed out successfully.", "success");
    });
  }

  // Login Form Submission
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAuthAlert();
    const identifier = loginIdentifier.value.trim();
    const password = loginPassword.value;

    if (!identifier || !password) {
      showAuthAlert("Please provide both email/username and password.");
      return;
    }

    loginSubmitBtn.disabled = true;
    loginSpinner.style.display = "inline-block";

    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email_or_username: identifier, password: password }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Authentication failed. Please check your credentials.");
      }

      setAuthToken(data.access_token);
      localStorage.setItem("current_user", JSON.stringify(data.user));
      renderUserProfile(data.user);
      hideAuthModal();

      // Reset form and clear any prior user's UI/conversation state completely
      loginForm.reset();
      invalidatePendingRequests();
      localStorage.removeItem("current_conversation_id");
      localStorage.removeItem("cached_memory_summary");
      currentConversationId = null;
      resetDashboardUI("New conversation session initialized.");

      // Start fresh empty conversation for newly logged-in user and populate their own thread list
      await createNewConversationOnBackend();
      await loadUserConversations();
    } catch (err) {
      showAuthAlert(err.message, "error");
    } finally {
      loginSubmitBtn.disabled = false;
      loginSpinner.style.display = "none";
    }
  });

  // Signup Form Submission
  signupForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAuthAlert();

    const fullName = signupFullname.value.trim();
    const username = signupUsername.value.trim();
    const email = signupEmail.value.trim();
    const password = signupPassword.value;
    const confirmPassword = signupConfirmPassword.value;

    if (!fullName || !username || !email || !password) {
      showAuthAlert("All fields are required.");
      return;
    }

    if (password.length < 6) {
      showAuthAlert("Password must be at least 6 characters.");
      return;
    }

    if (password !== confirmPassword) {
      showAuthAlert("Passwords do not match.");
      return;
    }

    signupSubmitBtn.disabled = true;
    signupSpinner.style.display = "inline-block";

    try {
      // 1. Register
      const regRes = await fetch(`${API_BASE}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: fullName,
          username: username,
          email: email,
          password: password,
        }),
      });

      const regData = await regRes.json();
      if (!regRes.ok) {
        throw new Error(regData.detail || "Registration failed.");
      }

      // 2. Automatically log in upon successful registration
      const loginRes = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email_or_username: username, password: password }),
      });

      const loginData = await loginRes.json();
      if (!loginRes.ok) {
        showAuthAlert("Account created successfully! Please sign in with your credentials.", "success");
        switchAuthTab("login");
        return;
      }

      setAuthToken(loginData.access_token);
      localStorage.setItem("current_user", JSON.stringify(loginData.user));
      renderUserProfile(loginData.user);
      hideAuthModal();

      signupForm.reset();
      invalidatePendingRequests();
      localStorage.removeItem("current_conversation_id");
      localStorage.removeItem("cached_memory_summary");
      currentConversationId = null;
      resetDashboardUI("New conversation session initialized.");
      await createNewConversationOnBackend();
      await loadUserConversations();
    } catch (err) {
      showAuthAlert(err.message, "error");
    } finally {
      signupSubmitBtn.disabled = false;
      signupSpinner.style.display = "none";
    }
  });

  // Verify Current User Session on startup
  async function checkAuthSessionOnStartup() {
    resetDashboardUI();
    const token = getAuthToken();
    if (!token) {
      clearAuthSession();
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        headers: { "Authorization": `Bearer ${token}` },
      });
      if (!res.ok) {
        clearAuthSession();
        return;
      }
      const user = await res.json();
      localStorage.setItem("current_user", JSON.stringify(user));
      renderUserProfile(user);
      hideAuthModal();

      // Only restore an explicit selected conversation ID if one belongs to this session;
      // otherwise initialize a clean, empty conversation.
      if (currentConversationId) {
        await restoreConversationMemory(currentConversationId);
      } else {
        await createNewConversationOnBackend();
      }
      await loadUserConversations();
    } catch (err) {
      console.warn("Could not verify session with backend:", err);
      const cachedUserStr = localStorage.getItem("current_user");
      if (cachedUserStr) {
        try {
          renderUserProfile(JSON.parse(cachedUserStr));
          hideAuthModal();
        } catch (_) {}
      }
    }
  }

  function updateActiveThreadDisplay(convId) {
    if (convIdShort) {
      convIdShort.textContent = convId ? convId.slice(0, 8) : "new";
    }
    if (conversationSelect && convId) {
      const hasOption = Array.from(conversationSelect.options).some(opt => opt.value === convId);
      if (!hasOption) {
        const opt = document.createElement("option");
        opt.value = convId;
        opt.textContent = `${convId.slice(0, 12)} (New Chat)`;
        opt.style.background = "var(--bg-secondary)";
        conversationSelect.prepend(opt);
      }
      conversationSelect.value = convId;
    }
  }

  async function loadUserConversations() {
    if (!conversationSelect || !getAuthToken()) return;
    const nonce = activeSessionNonce;
    try {
      const res = await fetch(`${API_BASE}/api/conversations`, {
        headers: getAuthHeaders(),
      });
      if (nonce !== activeSessionNonce) return;
      if (!res.ok) return;
      const data = await res.json();
      const convs = (data && Array.isArray(data.conversations)) ? data.conversations : [];
      conversationSelect.innerHTML = "";
      convs.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c.conversation_id;
        opt.textContent = `${c.conversation_id.slice(0, 8)} — ${c.title || "New Chat"}`;
        opt.style.background = "var(--bg-secondary)";
        conversationSelect.appendChild(opt);
      });
      if (currentConversationId) {
        updateActiveThreadDisplay(currentConversationId);
      }
    } catch (e) {
      console.warn("Failed to load conversation list:", e);
    }
  }

  // Securely create a new conversation thread on backend associated with current authenticated user
  async function createNewConversationOnBackend() {
    const nonce = activeSessionNonce;
    try {
      const res = await fetch(`${API_BASE}/api/conversations/new`, {
        method: "POST",
        headers: getAuthHeaders(),
      });
      if (nonce !== activeSessionNonce) return currentConversationId;
      if (res.status === 401) {
        clearAuthSession();
        return null;
      }
      if (res.ok) {
        const data = await res.json();
        if (data && data.conversation_id) {
          currentConversationId = data.conversation_id;
          localStorage.setItem("current_conversation_id", currentConversationId);
          localStorage.removeItem("cached_memory_summary");
          updateActiveThreadDisplay(currentConversationId);
          return currentConversationId;
        }
      }
    } catch (e) {
      console.warn("Could not create conversation on backend:", e);
    }
    return currentConversationId;
  }

  // Restore ONLY the specified conversation from PostgreSQL after verifying ownership
  async function restoreConversationMemory(targetConvId) {
    const nonce = activeSessionNonce;
    const convToLoad = targetConvId || currentConversationId;
    if (!convToLoad) {
      resetDashboardUI("Ready. Conversation memory and summarization will track here.");
      await createNewConversationOnBackend();
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/api/conversations/${convToLoad}`, {
        headers: getAuthHeaders(),
      });
      if (nonce !== activeSessionNonce) return;

      if (res.status === 401) {
        clearAuthSession();
        return;
      }

      if (res.status === 403 || res.status === 404) {
        console.warn(`Thread ${convToLoad} invalid or inaccessible (${res.status}). Provisioning fresh conversation.`);
        localStorage.removeItem("current_conversation_id");
        localStorage.removeItem("cached_memory_summary");
        currentConversationId = null;
        resetDashboardUI("New conversation session initialized.");
        await createNewConversationOnBackend();
        await loadUserConversations();
        return;
      }

      if (!res.ok) {
        resetDashboardUI();
        return;
      }

      const data = await res.json();
      if (nonce !== activeSessionNonce) return;

      if (data && data.conversation_id) {
        currentConversationId = data.conversation_id;
        localStorage.setItem("current_conversation_id", currentConversationId);
        updateActiveThreadDisplay(currentConversationId);
      }

      // If conversation is empty (no messages yet), ensure UI stays cleanly empty
      if (!data || !data.messages || data.messages.length === 0) {
        resetDashboardUI("Ready. Conversation memory and summarization will track here.");
        return;
      }

      // Restore verified conversation's memory summary & metrics
      if (data.summary) {
        if (memorySummaryText) memorySummaryText.textContent = data.summary;
        if (summarizerBadge) {
          summarizerBadge.textContent = "Summarized (120B)";
          summarizerBadge.style.background = "rgba(16, 185, 129, 0.2)";
          summarizerBadge.style.color = "#34d399";
        }
        if (memorySavingsPill) {
          memorySavingsPill.textContent = `${data.messages_summarized || 0} Msgs Compressed`;
        }
      } else {
        if (memorySummaryText) {
          memorySummaryText.textContent = `Active session (${data.messages.length} messages in database). Sliding window active; summarization triggers at threshold (6 messages).`;
        }
        if (summarizerBadge) {
          summarizerBadge.textContent = `Window Active (${data.messages.length} msgs)`;
          summarizerBadge.style.background = "";
          summarizerBadge.style.color = "";
        }
      }

      // Restore corresponding classification/routing/metrics if available
      if (data.last_response_metadata) {
        applyChatMetricsAndRouting(data.last_response_metadata, true);
      } else {
        if (pipelineStatusBadge) {
          pipelineStatusBadge.textContent = "Restored";
          pipelineStatusBadge.style.background = "rgba(16, 185, 129, 0.2)";
          pipelineStatusBadge.style.color = "#34d399";
        }
      }

      // Restore latest assistant response strictly for THIS conversation
      const lastAssistant = [...data.messages].reverse().find(m => m.role === "assistant");
      if (lastAssistant && responseContent) {
        responseContent.innerHTML = renderFormattedResponse(lastAssistant.content);
        if (activeModelBadge && !data.last_response_metadata) {
          activeModelBadge.textContent = "Restored from Session";
        }
      } else if (responseContent) {
        resetDashboardUI();
      }
    } catch (err) {
      console.warn("Could not load persistent memory from PostgreSQL:", err);
      if (nonce === activeSessionNonce) {
        resetDashboardUI();
      }
    }
  }

  if (conversationSelect) {
    conversationSelect.addEventListener("change", async () => {
      const selectedId = conversationSelect.value;
      if (!selectedId || selectedId === currentConversationId) return;
      invalidatePendingRequests();
      currentConversationId = selectedId;
      localStorage.setItem("current_conversation_id", currentConversationId);
      resetDashboardUI("Loading conversation memory...");
      await restoreConversationMemory(selectedId);
    });
  }

  // Check authentication session on application startup
  checkAuthSessionOnStartup();

  // Handle New Chat click
  if (newChatBtn) {
    newChatBtn.addEventListener("click", async () => {
      invalidatePendingRequests();
      localStorage.removeItem("current_conversation_id");
      localStorage.removeItem("cached_memory_summary");
      currentConversationId = null;
      resetDashboardUI("New conversation session initialized. Previous memory cleared for this session.");
      await createNewConversationOnBackend();
      await loadUserConversations();
    });
  }

  // 1. Check Health & Connectivity
  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/health`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      // Ollama status
      if (data.ollama && data.ollama.online) {
        ollamaStatusPill.innerHTML = `<span class="status-dot status-online"></span> Ollama: ${data.ollama.model_present ? "Ready" : "Missing Model"}`;
      } else {
        ollamaStatusPill.innerHTML = `<span class="status-dot status-offline"></span> Ollama: Offline`;
      }

      // Groq status
      if (data.groq && data.groq.configured) {
        groqStatusPill.innerHTML = `<span class="status-dot status-online"></span> Groq: Configured`;
      } else {
        groqStatusPill.innerHTML = `<span class="status-dot status-offline"></span> Groq: Missing Key`;
      }
    } catch (err) {
      console.warn("Backend health check failed:", err);
      ollamaStatusPill.innerHTML = `<span class="status-dot status-offline"></span> Backend: Offline`;
      groqStatusPill.innerHTML = `<span class="status-dot status-offline"></span> Backend: Offline`;
    }
  }

  checkHealth();
  setInterval(checkHealth, 30000);

  // 2. Character counter
  promptInput.addEventListener("input", () => {
    charCount.textContent = `${promptInput.value.length} characters`;
  });

  // 3. Preset Buttons
  presetButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      promptInput.value = btn.dataset.prompt;
      charCount.textContent = `${promptInput.value.length} characters`;
      promptInput.focus();
    });
  });

  // 4. Reset Active Tier Visualizer
  function resetTierHighlights() {
    tierCardLow.className = "tier-card";
    tierCardMedium.className = "tier-card";
    tierCardHigh.className = "tier-card";
    fallbackBanner.style.display = "none";
  }

  // 5. Highlight Route in Pipeline
  function highlightRoute(tier, modelName, isFallback, fallbackReason) {
    resetTierHighlights();
    const upperTier = (tier || "MEDIUM").toUpperCase();

    activeTierTag.textContent = upperTier;

    if (upperTier === "LOW") {
      tierCardLow.className = "tier-card active-tier tier-low-active";
      activeTierTag.style.color = "var(--tier-low)";
    } else if (upperTier === "MEDIUM") {
      tierCardMedium.className = "tier-card active-tier tier-med-active";
      activeTierTag.style.color = "var(--tier-med)";
    } else if (upperTier === "HIGH") {
      tierCardHigh.className = "tier-card active-tier tier-high-active";
      activeTierTag.style.color = "var(--tier-high)";
    }

    if (isFallback) {
      fallbackBanner.style.display = "flex";
      fallbackMessage.textContent = fallbackReason || "Fallback routing triggered due to provider unavailability.";
    }
  }

  // 6. Escape HTML for safe display
  function escapeHtml(text) {
    const div = document.createElement("div");
    div.innerText = text;
    return div.innerHTML;
  }

  // 7. Format AI response (code blocks & paragraphs)
  function renderFormattedResponse(text) {
    latestResponseText = text;
    // Replace markdown code blocks ```code```
    const codeBlockRegex = /```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g;
    let formatted = escapeHtml(text).replace(codeBlockRegex, (match, lang, code) => {
      return `<pre><code>${code.trim()}</code></pre>`;
    });

    // Replace inline `code`
    formatted = formatted.replace(/`([^`]+)`/g, "<code>$1</code>");

    // Replace newlines with <br> inside regular paragraphs
    formatted = formatted.replace(/\n\n/g, "</p><p>").replace(/\n/g, "<br>");
    return `<p>${formatted}</p>`;
  }

  // 8. Form Submission
  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const prompt = promptInput.value.trim();
    if (!prompt) return;

    if (!currentConversationId) {
      await createNewConversationOnBackend();
    }

    const requestNonce = activeSessionNonce;
    const targetConversationId = currentConversationId;
    if (activeChatAbortController) {
      try { activeChatAbortController.abort(); } catch (_) {}
    }
    activeChatAbortController = new AbortController();

    // UI Loading state
    submitBtn.disabled = true;
    btnSpinner.style.display = "inline-block";
    pipelineStatusBadge.textContent = "Processing...";
    pipelineStatusBadge.style.background = "rgba(59, 130, 246, 0.2)";
    pipelineStatusBadge.style.color = "#60a5fa";

    responseContent.innerHTML = `
      <div class="placeholder-state">
        <div class="spinner" style="display:inline-block; width:30px; height:30px; margin-bottom:12px;"></div>
        <p>Analyzing prompt complexity & routing to optimal model tier...</p>
      </div>
    `;

    try {
      const response = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: getAuthHeaders(),
        body: JSON.stringify({ prompt, conversation_id: targetConversationId }),
        signal: activeChatAbortController.signal,
      });

      // Ignore stale async response if user switched threads, clicked + New Chat, or signed out
      if (requestNonce !== activeSessionNonce || targetConversationId !== currentConversationId) {
        return;
      }

      if (response.status === 401) {
        clearAuthSession();
        throw new Error("Your session has expired. Please sign in again.");
      }

      if (!response.ok) {
        let errDetail = `Server error (HTTP ${response.status})`;
        try {
          const errorData = await response.json();
          if (errorData && errorData.detail) {
            errDetail = typeof errorData.detail === "string" ? errorData.detail : JSON.stringify(errorData.detail);
          }
        } catch (_) {
          const text = await response.text().catch(() => "");
          if (text) errDetail = text;
        }
        throw new Error(errDetail);
      }

      const data = await response.json();
      if (requestNonce !== activeSessionNonce || targetConversationId !== currentConversationId) {
        return;
      }

      applyChatMetricsAndRouting(data, false);

      // Memory Metrics & Summary
      if (data.conversation_id) {
        currentConversationId = data.conversation_id;
        localStorage.setItem("current_conversation_id", currentConversationId);
        updateActiveThreadDisplay(currentConversationId);
      }

      if (memorySummaryText) {
        if (data.conversation_summary) {
          memorySummaryText.textContent = data.conversation_summary;
        } else {
          memorySummaryText.textContent = "No summary generated yet. Messages are being preserved in the recent sliding window.";
        }
      }

      // Render response
      responseContent.innerHTML = renderFormattedResponse(data.result.response);
      await loadUserConversations();

    } catch (err) {
      if (err && err.name === "AbortError") {
        return;
      }
      if (requestNonce !== activeSessionNonce || targetConversationId !== currentConversationId) {
        return;
      }
      console.error("Chat execution failed:", err);
      pipelineStatusBadge.textContent = "Error";
      pipelineStatusBadge.style.background = "rgba(239, 68, 68, 0.2)";
      pipelineStatusBadge.style.color = "#f87171";

      // Telemetry
      classificationLatencyVal.textContent = "-- s";
      generationLatencyVal.textContent = "-- s";
      totalLatencyVal.textContent = "-- s";
      inputTokensVal.textContent = "--";
      outputTokensVal.textContent = "--";
      totalTokensVal.textContent = "--";
      adaptiveCostVal.textContent = "--";
      baselineCostVal.textContent = "--";
      savingsAmountVal.textContent = "--";
      savingsPercentPill.textContent = "-- % Savings";

      let errorMsg = err.message || "Failed to communicate with backend.";
      let errorCategory = "Execution Error";

      if (errorMsg.includes("403") || errorMsg.includes("belongs to another user") || errorMsg.includes("Access denied")) {
        errorCategory = "Conversation Ownership Error";
        console.warn("Detected 403 ownership conflict. Automatically switching to a new owned conversation.");
        localStorage.removeItem("current_conversation_id");
        localStorage.removeItem("cached_memory_summary");
        currentConversationId = null;
        createNewConversationOnBackend();
        errorMsg = `${errorMsg}\n\nNotice: Your conversation ID has been refreshed automatically to resolve ownership. Please resend your prompt.`;
      } else if (errorMsg.includes("401") || errorMsg.includes("session has expired") || errorMsg.includes("Not authenticated")) {
        errorCategory = "Authentication Error";
      } else if (errorMsg.includes("classifier") || errorMsg.includes("Classification")) {
        errorCategory = "Classifier Error";
      } else if (errorMsg.includes("Groq") || errorMsg.includes("Ollama") || errorMsg.includes("model")) {
        errorCategory = "Model Generation Error";
      }

      if (err.name === "TypeError" || errorMsg.includes("Failed to fetch") || errorMsg.includes("Network request failed")) {
        errorMsg = `Could not connect to the backend at ${API_BASE}. If you opened this file directly from disk (file://), open http://localhost:8000/ui in your browser instead so that requests are served in the same origin.`;
      }

      responseContent.innerHTML = `
        <div style="color: #f87171; padding: 14px; background: rgba(239, 68, 68, 0.12); border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 8px; line-height: 1.6;">
          <strong>${escapeHtml(errorCategory)}:</strong><br>${escapeHtml(errorMsg).replace(/\n\n/g, "<br><br>")}
        </div>
      `;
    } finally {
      if (requestNonce === activeSessionNonce) {
        submitBtn.disabled = false;
        btnSpinner.style.display = "none";
      }
    }
  });

  // 9. Copy response button
  copyBtn.addEventListener("click", () => {
    if (!latestResponseText) return;
    navigator.clipboard.writeText(latestResponseText).then(() => {
      const originalText = copyBtn.querySelector("span").textContent;
      copyBtn.querySelector("span").textContent = "Copied!";
      setTimeout(() => {
        copyBtn.querySelector("span").textContent = originalText;
      }, 2000);
    });
  });
});

