document.addEventListener("DOMContentLoaded", function () {
    "use strict";

    // ---------------------------------------------------------
    // PAGE ELEMENTS
    // ---------------------------------------------------------
    const menuToggle = document.getElementById("menu-toggle");
    const mainNav = document.getElementById("main-nav");
    const categorySelect = document.getElementById("category-select");
    const stateSelect = document.getElementById("state-select");
    const categoryCards = document.querySelectorAll(".category-card");

    const launcher = document.getElementById("agent-launcher");
    const invitation = document.getElementById("agent-invitation");
    const yesButton = document.getElementById("agent-yes");
    const noButton = document.getElementById("agent-no");
    const chatbotFrame = document.getElementById("chatbot-frame");

    const voiceIndicator = document.getElementById("voice-indicator");
    const voiceStatus = document.getElementById("voice-status");
    const voicePauseButton = document.getElementById("voice-pause");
    const voiceResumeButton = document.getElementById("voice-resume");
    const voiceStopButton = document.getElementById("voice-stop");
    const historyButton = document.getElementById("conversation-history-button");
    const historyModal = document.getElementById("conversation-history-modal");
    const historyCloseButton = document.getElementById("conversation-history-close");
    const historyBackButton = document.getElementById("conversation-history-back");
    const historyContent = document.getElementById("conversation-history-content");

    if (!launcher || !invitation || !yesButton || !noButton || !chatbotFrame) {
        console.error("BizWorldUSA voice-agent elements are missing from the page.");
        return;
    }

    // ---------------------------------------------------------
    // EXISTING WEBSITE INTERACTIONS
    // ---------------------------------------------------------
    if (menuToggle && mainNav) {
        menuToggle.addEventListener("click", function () {
            const isOpen = mainNav.classList.toggle("open");
            menuToggle.setAttribute("aria-expanded", String(isOpen));
        });
    }

    categoryCards.forEach(function (card) {
        function selectCategory() {
            const value = card.getAttribute("data-category");
            if (categorySelect && value) {
                categorySelect.value = value;
                window.scrollTo({ top: 0, behavior: "smooth" });
                if (stateSelect) {
                    stateSelect.focus({ preventScroll: true });
                }
            }
        }

        card.addEventListener("click", selectCategory);
        card.addEventListener("keydown", function (event) {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                selectCategory();
            }
        });
    });

    // ---------------------------------------------------------
    // INVITATION OPEN/CLOSE
    // ---------------------------------------------------------
    let voiceSessionStarted = false;
    let voiceStartupPending = false;
    let permissionGranted = false;

    function showInvitation() {
        if (voiceSessionStarted || permissionGranted) {
            return;
        }

        invitation.classList.add("is-visible");
        invitation.setAttribute("aria-hidden", "false");
        launcher.setAttribute("aria-expanded", "true");
    }

    function hideInvitation() {
        invitation.classList.remove("is-visible");
        invitation.setAttribute("aria-hidden", "true");
        launcher.setAttribute("aria-expanded", "false");
    }

    async function checkExistingMicrophonePermission() {
        if (!navigator.permissions || !navigator.permissions.query) {
            return false;
        }

        try {
            const permission = await navigator.permissions.query({
                name: "microphone"
            });
            permissionGranted = permission.state === "granted";

            permission.addEventListener("change", function () {
                permissionGranted = permission.state === "granted";
                if (permissionGranted) {
                    hideInvitation();
                }
            });

            return permissionGranted;
        } catch (error) {
            // Browsers that cannot query microphone permission use the
            // normal Yes -> getUserMedia permission flow.
            return false;
        }
    }

    async function startVoiceAgent() {
        if (voiceSessionStarted) return;

        try {
            hideInvitation();
            voiceSessionStarted = true;
            voiceStartupPending = true;
            updateVoiceIndicator("preparing");
            sendToChatbot({
                type: "BIZWORLD_START_VOICE",
                microphonePermissionGranted: permissionGranted
            });
        } catch (error) {
            voiceStartupPending = false;
            voiceSessionStarted = false;
            updateVoiceIndicator("idle");
            console.error("Unable to start BizWorldUSA voice assistant:", error);
            window.alert(error && error.message
                ? error.message
                : "Unable to start the voice assistant.");
        }
    }

    // Keep the launcher visible immediately. If microphone permission has
    // not already been granted, automatically show the invitation after
    // 2.5 seconds. The visitor can also open it by hovering or clicking.
    launcher.classList.add("is-visible");

    checkExistingMicrophonePermission().then(function (alreadyGranted) {
        if (!alreadyGranted) {
            window.setTimeout(function () {
                if (!permissionGranted && !voiceSessionStarted) {
                    showInvitation();
                }
            }, 2500);
        }
    });

    launcher.addEventListener("click", function () {
        if (launcher.classList.contains("is-paused")) {
            sendToChatbot({ type: "BIZWORLD_RESUME_VOICE" });
            updateVoiceIndicator("listening");
            return;
        }
        if (
            launcher.classList.contains("is-active") ||
            launcher.classList.contains("is-loading")
        ) {
            return;
        }
        if (permissionGranted) {
            startVoiceAgent();
        } else {
            showInvitation();
        }
    });
    launcher.addEventListener("mouseenter", function () {
        if (!permissionGranted) showInvitation();
    });
    launcher.addEventListener("focus", function () {
        if (!permissionGranted) showInvitation();
    });

    noButton.addEventListener("click", function () {
        hideInvitation();
        // Deliberately do not set a permanent dismissed flag:
        // the visitor can click/hover the launcher and choose again.
    });

    // ---------------------------------------------------------
    // MICROPHONE PERMISSION AND START SIGNAL
    // ---------------------------------------------------------
    async function requestMicrophonePermission() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error("Microphone access requires HTTPS or localhost and a supported browser.");
        }

        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach(function (track) {
            track.stop();
        });
        permissionGranted = true;
    }

    function sendToChatbot(message) {
        if (!chatbotFrame.contentWindow) {
            throw new Error("The embedded voice engine is not ready.");
        }

        chatbotFrame.contentWindow.postMessage(message, window.location.origin);
    }

    yesButton.addEventListener("click", async function () {
        yesButton.disabled = true;
        yesButton.textContent = "Please allow microphone...";

        try {
            await requestMicrophonePermission();
            await startVoiceAgent();
        } catch (error) {
            console.error("Unable to start BizWorldUSA voice assistant:", error);
            window.alert(error && error.message
                ? error.message
                : "Microphone permission is required to continue.");
        } finally {
            yesButton.disabled = false;
            yesButton.textContent = "Yes";
        }
    });


    // ---------------------------------------------------------
    // CONVERSATION HISTORY
    // ---------------------------------------------------------
    function getHistoryIdentity() {
        let visitorToken = null;
        try {
            // The iframe is same-origin, so its session token can be read by
            // the parent page without exposing it in a URL.
            visitorToken = chatbotFrame.contentWindow.sessionStorage.getItem(
                "gcm_visitor_token"
            );
        } catch (error) {
            console.warn("Unable to read visitor session from voice iframe.", error);
        }

        // The host website may set this only after authenticating the user.
        const externalUserId =
            typeof window.BIZWORLD_EXTERNAL_USER_ID === "string"
                ? window.BIZWORLD_EXTERNAL_USER_ID.trim()
                : "";

        if (externalUserId) {
            return { externalUserId: externalUserId, visitorToken: null };
        }
        return { externalUserId: null, visitorToken: visitorToken };
    }

    function historyApiUrl(path, externalUserId) {
        const url = new URL(path, window.location.origin);
        if (externalUserId) {
            url.searchParams.set("external_user_id", externalUserId);
        }
        return url.toString();
    }

    async function historyFetch(path, externalUserId, visitorToken) {
        const headers = { "Accept": "application/json" };
        if (visitorToken) {
            headers["X-Visitor-Session-Token"] = visitorToken;
        }

        const response = await fetch(historyApiUrl(path, externalUserId), {
            method: "GET",
            headers: headers,
            credentials: "same-origin"
        });

        if (!response.ok) {
            let message = "Unable to load conversation history.";
            try {
                const payload = await response.json();
                if (payload && payload.detail) message = payload.detail;
            } catch (_) {}
            throw new Error(message);
        }
        return response.json();
    }

    function setHistoryMessage(text) {
        historyContent.replaceChildren();
        const message = document.createElement("div");
        message.className = "conversation-history-empty";
        message.textContent = text;
        historyContent.appendChild(message);
    }

    function formatHistoryDate(value) {
        if (!value) return "Date unavailable";
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return "Date unavailable";
        return date.toLocaleString();
    }

    async function showConversationList() {
        historyBackButton.hidden = true;
        setHistoryMessage("Loading conversations...");

        const identity = getHistoryIdentity();
        if (!identity.externalUserId && !identity.visitorToken) {
            setHistoryMessage(
                "No visitor session is available yet. Start the assistant and try again."
            );
            return;
        }

        try {
            const data = await historyFetch(
                "/api/v1/web/conversations?limit=50",
                identity.externalUserId,
                identity.visitorToken
            );

            historyContent.replaceChildren();
            if (!Array.isArray(data.conversations) || data.conversations.length === 0) {
                setHistoryMessage("No previous conversations were found.");
                return;
            }

            const list = document.createElement("div");
            list.className = "conversation-history-list";

            data.conversations.forEach(function (conversation) {
                const item = document.createElement("button");
                item.type = "button";
                item.className = "conversation-history-item";

                const title = document.createElement("strong");
                title.textContent =
                    (conversation.source_channel || "CHAT") + " conversation · " +
                    formatHistoryDate(conversation.created_at);

                const preview = document.createElement("span");
                preview.textContent =
                    (conversation.last_message_preview || "No messages") +
                    " · " + String(conversation.message_count || 0) + " messages";

                const meta = document.createElement("span");
                meta.textContent =
                    "Last activity: " + formatHistoryDate(
                        conversation.last_message_at || conversation.updated_at
                    ) + " · " + (conversation.status || "UNKNOWN");

                item.append(title, preview, meta);
                item.addEventListener("click", function () {
                    showConversationMessages(conversation.conversation_id);
                });
                list.appendChild(item);
            });

            historyContent.appendChild(list);
        } catch (error) {
            console.error("Conversation history load failed:", error);
            setHistoryMessage(error.message || "Unable to load conversation history.");
        }
    }

    async function showConversationMessages(conversationId) {
        historyBackButton.hidden = false;
        setHistoryMessage("Loading messages...");

        const identity = getHistoryIdentity();
        try {
            const data = await historyFetch(
                "/api/v1/web/conversations/" +
                    encodeURIComponent(conversationId) + "/messages?limit=100",
                identity.externalUserId,
                identity.visitorToken
            );

            historyContent.replaceChildren();
            if (!Array.isArray(data.messages) || data.messages.length === 0) {
                setHistoryMessage("This conversation has no messages.");
                return;
            }

            const messageList = document.createElement("div");
            messageList.className = "conversation-history-messages";

            data.messages.forEach(function (entry) {
                const bubble = document.createElement("div");
                bubble.className =
                    "conversation-history-message " +
                    (String(entry.role).toUpperCase() === "USER" ? "user" : "assistant");

                const content = document.createElement("div");
                content.textContent = entry.content || "";

                const time = document.createElement("time");
                time.textContent = formatHistoryDate(entry.created_at);

                bubble.append(content, time);
                messageList.appendChild(bubble);
            });

            historyContent.appendChild(messageList);
        } catch (error) {
            console.error("Conversation messages load failed:", error);
            setHistoryMessage(error.message || "Unable to load messages.");
        }
    }

    function openConversationHistory() {
        historyModal.hidden = false;
        document.body.style.overflow = "hidden";
        showConversationList();
    }

    function closeConversationHistory() {
        historyModal.hidden = true;
        document.body.style.overflow = "";
    }

    if (historyButton && historyModal && historyContent) {
        historyButton.addEventListener("click", openConversationHistory);

        if (historyCloseButton) {
            historyCloseButton.addEventListener("click", closeConversationHistory);
        }
        if (historyBackButton) {
            historyBackButton.addEventListener("click", showConversationList);
        }

        historyModal.addEventListener("click", function (event) {
            if (event.target === historyModal) closeConversationHistory();
        });
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape" && !historyModal.hidden) {
                closeConversationHistory();
            }
        });
    }

    // VOICE STATUS INDICATOR
    // ---------------------------------------------------------
    function updateVoiceIndicator(state) {
        if (!voiceIndicator || !voiceStatus) return;

        voiceIndicator.classList.remove("is-speaking", "is-listening", "is-paused");

        const isProcessing = state === "processing";
        const isPaused = state === "paused";

        // Keep the launcher in its loading state while the iframe is
        // initializing. Some browsers/engines briefly report "idle" during
        // startup; that must not hide the spinner before the greeting begins.
        if (state === "idle" && voiceStartupPending) {
            return;
        }

        // The first greeting's speaking/listening state confirms readiness.
        if (state === "speaking" || state === "listening") {
            voiceStartupPending = false;
            launcher.dataset.greetingReady = "true";
        }
        const greetingReady = launcher.dataset.greetingReady === "true";
        const isLoading = state === "preparing" || (isProcessing && !greetingReady);
        const isActive = ["speaking", "listening", "processing", "paused"].includes(state);

        const launcherState = isPaused
            ? "paused"
            : (isLoading ? "loading" : (["speaking", "listening", "processing"].includes(state) ? "active" : "inactive"));

        launcher.classList.toggle("is-active", launcherState === "active");
        launcher.classList.toggle("is-paused", launcherState === "paused");
        launcher.classList.toggle("is-inactive", launcherState === "inactive");
        launcher.classList.toggle("is-loading", launcherState === "loading");
        launcher.classList.toggle("is-processing", isProcessing && greetingReady);

        const labels = {
            active: "Active",
            paused: "Paused · click to resume",
            inactive: "Inactive · click to activate",
            loading: "Getting ready..."
        };
        const label = isProcessing && greetingReady
            ? "Processing your request..."
            : labels[launcherState];

        launcher.dataset.stateLabel = label;
        launcher.title = label;
        launcher.setAttribute(
            "aria-label",
            launcherState === "active"
                ? (isProcessing ? "BizWorldUSA assistant is processing your request" : "BizWorldUSA virtual assistant is active")
                : launcherState === "paused"
                    ? "BizWorldUSA virtual assistant is paused. Click to resume"
                    : launcherState === "loading"
                        ? "BizWorldUSA virtual assistant is getting ready"
                        : "BizWorldUSA virtual assistant is inactive. Click to activate"
        );

        voiceIndicator.classList.toggle("show", isActive);
        voiceIndicator.classList.toggle("active", isActive);

        if (state === "speaking") {
            voiceIndicator.classList.add("is-speaking");
            voiceStatus.textContent = "Assistant is speaking...";
        } else if (state === "listening") {
            voiceIndicator.classList.add("is-listening");
            voiceStatus.textContent = "";
        } else if (state === "processing") {
            voiceStatus.textContent = "Processing your request...";
        } else if (state === "paused") {
            voiceIndicator.classList.add("is-paused");
            voiceStatus.textContent = "Conversation paused";
        }

        if (voicePauseButton && voiceResumeButton) {
            voicePauseButton.hidden = state === "paused" || !isActive;
            voiceResumeButton.hidden = state !== "paused";
        }
        if (voiceStopButton) voiceStopButton.hidden = !isActive;

        if (state === "idle" || state === "error" || state === "unsupported") {
            voiceStartupPending = false;
            voiceSessionStarted = false;
            launcher.dataset.greetingReady = "false";
            launcher.classList.remove("is-loading", "is-processing");
        } 
    }

    // PARENT-PAGE VOICE CONTROLS
    if (voicePauseButton) {
        voicePauseButton.addEventListener("click", function () {
            sendToChatbot({ type: "BIZWORLD_PAUSE_VOICE" });
        });
    }
    if (voiceResumeButton) {
        voiceResumeButton.addEventListener("click", function () {
            sendToChatbot({ type: "BIZWORLD_RESUME_VOICE" });
        });
    }
    if (voiceStopButton) {
        voiceStopButton.addEventListener("click", function () {
            sendToChatbot({ type: "BIZWORLD_STOP_VOICE" });
            voiceStartupPending = false;
            voiceSessionStarted = false;
            updateVoiceIndicator("idle");
        });
    }

    // Accept messages only from our same-origin chatbot iframe.
    window.addEventListener("message", function (event) {
        if (event.source !== chatbotFrame.contentWindow) {
            return;
        }

        if (event.origin !== window.location.origin) {
            return;
        }

        if (!event.data || typeof event.data !== "object") {
            return;
        }

        if (event.data.type === "BIZWORLD_VOICE_STATE") {
            updateVoiceIndicator(event.data.state);
        }

        if (event.data.type === "BIZWORLD_VOICE_ERROR") {
            updateVoiceIndicator("idle");
            console.error("Voice assistant error:", event.data.message);
        }
    });
});
