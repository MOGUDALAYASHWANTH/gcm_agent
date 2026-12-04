document.addEventListener("DOMContentLoaded", () => {
    // -----------------------------------------
    // DOM ELEMENTS
    // -----------------------------------------
    const chatForm = document.getElementById("chat-form");
    const messageInput = document.getElementById("message-input");
    const sendButton = document.getElementById("send-button");
    const chatMessages = document.getElementById("chat-messages");
    const typingIndicator = document.getElementById("typing-indicator");
    const connectionStatus = document.getElementById("connection-status");
    const audioToggle = document.getElementById("audio-toggle");
    const audioStatus = document.getElementById("audio-status");

    // -----------------------------------------
    // CONFIGURATION AND SESSION
    // -----------------------------------------
    const VOICE_API_URL = "/api/v1/chat/voice";
    const TTS_API_URL = "/api/v1/tts";

    // Build the opening greeting using the visitor's local device time.
    // 04:00-11:59: Good Morning
    // 12:00-16:59: Good Afternoon
    // 17:00-17:59: Good Evening
    // 18:00-03:59: Hello (never say Good Night)
    function buildGreetingText() {
        const now = new Date();
        const minutesOfDay = now.getHours() * 60 + now.getMinutes();

        let salutation;
        if (minutesOfDay >= 240 && minutesOfDay < 720) {
            salutation = "Good Morning";
        } else if (minutesOfDay >= 720 && minutesOfDay < 1020) {
            salutation = "Good Afternoon";
        } else if (minutesOfDay >= 1020 && minutesOfDay < 1080) {
            salutation = "Good Evening";
        } else {
            salutation = "Hello";
        }

 const welcomeOptions = [
    "How may I assist you today?",
    "What can I help you explore today?",
    "How can I support your business search today?",
    "What are you looking for today?",
    "How may I help you with your business goals today?",
    "What would you like to work on today?",

    "How can I make your day easier today?",
    "What can I do for you right now?",
    "How may I be of assistance today?",
    "What would you like to discover today?",
    "What brings you here today?",
    "How can I help you move forward today?",
    "What information are you looking for?",
    "What can I help you find?",
    "How can I support you today?",
    "What would you like to know?",
    "How can I assist with your current needs?",
    "What can we work on together today?",
    "What would you like help with today?",
    "How can I help you achieve your objectives?",
    "What challenge can I help you solve today?",
    "Where would you like to begin?",
    "How may I guide you today?",
    "What can I help you accomplish today?",
    "What project are you working on today?",
    "How can I add value to your day?",
    "What topic would you like to explore?",
    "How can I assist with your research today?",
    "What business opportunities are you interested in?",
    "What would you like assistance with?",
    "How may I help you make progress today?",
    "What are you hoping to find today?",
    "How can I support your goals today?",
    "What questions can I answer for you?",
    "What can I help you learn today?",
    "How can I help you get started?",
    "What would you like to investigate today?",
    "How can I support your success today?",
    "What's on your agenda today?",
    "What task can I help you tackle today?",
    "How can I help you find the right information?",
    "What can I assist you with right now?",
    "What are you interested in exploring today?",
    "How can I help make your work easier today?",
    "What would you like to achieve today?",
    "How may I contribute to your success?",
    "How can I support your next step?",
    "What are you curious about today?",
    "How can I help you make informed decisions today?",
    "What can I help you uncover today?",
    "Let's get started. What can I help you with?",
    "I'm here to help. What do you need today?",
    "Ready when you are. How can I assist?",
    "How can I help turn your ideas into action today?",
    "What would you like to focus on today?",
    "How can I assist with your business journey today?",
    "What can I help you accomplish right now?",
    "What are you working toward today?",
    "How may I assist in reaching your goals today?",
    "What would you like help exploring today?"
];
        const welcome = welcomeOptions[Math.floor(Math.random() * welcomeOptions.length)];
        return `${salutation}! Welcome to BizWorldUSA. ${welcome}`;
    }

    let conversationId = sessionStorage.getItem("gcm_conversation_id");
    let visitorSessionToken = sessionStorage.getItem("gcm_visitor_token");

    // -----------------------------------------
    // AUDIO STATE
    // -----------------------------------------
    const audioPlayer = new Audio();
    let audioQueue = [];
    let isPlaying = false;
    let isPaused = false;
    let audioEnabled = true;
    let currentAudioUrl = null;
    let responseStreamDone = true;
    let activeVoiceRequestController = null;

    // -----------------------------------------
    // VOICE / SPEECH RECOGNITION STATE
    // -----------------------------------------
    const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;

    let recognition = null;
    let voiceSessionActive = false;
    let voiceSessionPaused = false;
    let recognitionRunning = false;
    let processingMessage = false;
    let greetingStarted = false;
    let restartRecognitionAfterResponse = false;

    // Voice-only conversation controls and inactivity reminders.
    const INACTIVITY_REMINDER_DELAYS = [30_000, 60_000, 180_000, 300_000, 600_000];
    let lastUserUtterance = "";
    let lastAssistantResponse = "";
    let lastInactivityReminderText = "";
    let inactivityTimer = null;

    function chooseRandom(options, previous = "") {
        const available = options.filter((option) => option !== previous);
        const choices = available.length ? available : options;
        return choices[Math.floor(Math.random() * choices.length)];
    }

    function getConversationTopic() {
        let topic = String(lastUserUtterance || "").trim();
        topic = topic.replace(/^(?:hi|hello|hey)[,!\s]*/i, "");
        topic = topic.replace(/^(?:i am |i'm )?(?:looking for|looking to|searching for|interested in) /i, "");
        topic = topic.replace(/^(?:i want to |i would like to |i'd like to |please )/i, "");
        topic = topic.replace(/^(?:buy|purchase|sell|find|search for|look for|lease|rent) /i, "");
        topic = topic.replace(/^(?:a|an|the) /i, "");
        topic = topic.replace(/[?.!,]+$/g, "").trim();
        if (topic.length > 64) topic = `${topic.slice(0, 61).trim()}...`;
        return topic;
    }

    function buildInactivityReminderText() {
        const topic = getConversationTopic();
        const assistantText = String(lastAssistantResponse || "").toLowerCase();
        let options;

        if (/\b(location|city|state|area|zip code)\b/.test(assistantText) && topic) {
            options = [
                `Would you like to share a location for your ${topic} search?`,
                `I can narrow this down once I know the location. Which area should I check for ${topic}?`,
                `Would you like to continue with your ${topic} search by telling me the preferred location?`
            ];
        } else if (/\b(listings|results|found|matching)\b/.test(assistantText) && topic) {
            options = [
                `Would you like to narrow down the ${topic} results, or explore another option?`,
                `I can help you review or refine the ${topic} options. What would you prefer?`,
                `Would you like to continue with the ${topic} results?`
            ];
        } else if (/\b(action isn't integrated|not integrated|currently help you with)\b/.test(assistantText)) {
            options = [
                "Would you like to try one of the services I mentioned?",
                "I can help with the supported services I listed. Which one would you like to explore?",
                "Would you like me to help you with one of the available BizWorldUSA services?"
            ];
        } else if (topic) {
            options = [
                `Would you like to continue with ${topic}?`,
                `I can help you with ${topic}. Would you like to go ahead?`,
                `Are you still interested in ${topic}, or would you like to explore something else?`
            ];
        } else {
            options = [
                "Are you still there? I'm here whenever you need help.",
                "Would you like to continue? I can help with your business search.",
                "I'm ready when you are. What would you like help with next?"
            ];
        }

        lastInactivityReminderText = chooseRandom(options, lastInactivityReminderText);
        return lastInactivityReminderText;
    }

    function getGreetingResponse(transcript) {
        const normalized = String(transcript || "")
            .toLowerCase()
            .replace(/[^a-z\s']/g, " ")
            .replace(/\s+/g, " ")
            .trim()
            .replace(/^(?:hey|hi|hello) assistant /, (match) => match.trim() + " ");

        const greetingGroups = [
            { pattern: /^(?:good morning|morning)(?: assistant)?$/, options: [
                "Good morning! Lovely to hear from you. What can I help you with today?",
                "Good morning! Welcome back. How may I assist you today?",
                "A very good morning to you! What would you like to explore today?"
            ]},
            { pattern: /^(?:good afternoon|afternoon)(?: assistant)?$/, options: [
                "Good afternoon! It's great to connect with you. How can I help?",
                "Good afternoon! What business opportunity can I help you explore?",
                "A pleasant afternoon to you! What can I do for you today?"
            ]},
            { pattern: /^(?:good evening|evening)(?: assistant)?$/, options: [
                "Good evening! Thanks for stopping by. How may I help you?",
                "Good evening! What would you like to explore with BizWorldUSA?",
                "A very good evening to you! How can I assist today?"
            ]},
           {
    pattern: /^(?:h+i+|hi+|hello+|hey+|heya+|helo+|yo+|sup+|hiya|howdy|greetings|good day|nice to meet you|pleased to meet you|namaste|hola|bonjour|ciao|salaam|hey there|hello there|hi there|yo bro|yo buddy|good to see you|great to see you|long time no see|what'?s up|whats up|wassup|waddup|sup buddy|sup assistant|hello assistant|hi assistant|hey assistant|morning|good morning|afternoon|good afternoon|evening|good evening|how are you|how are you doing|how're you|how have you been|how is it going|how's it going|hows it going|how is everything|how's everything|how are things|how are things going|how do you do|g'day|gday|welcome|good to be here|hello my friend|hi my friend|hey my friend|are you there|anyone there|assistant|dear assistant|dear bot|hello bot|hi bot|hey bot|good vibes|wish you a good day|have a good day|hope you're well|hope you are doing well)(?:\s+assistant)?$/i,
    
    options: [
        "Hello! Great to connect with you. What can I help you with today?",
        "Hi there! What would you like to explore on BizWorldUSA?",
        "Hey! I'm here and ready to help. What are you looking for today?",
        "Hello and welcome! How may I assist you?",
        "Good to see you! What can I do for you today?",
        "Hi! Need help finding something?",
        "Hey there! How can I make your day easier?",
        "Welcome! What would you like to know?",
        "Greetings! How may I assist you today?",
        "Hello! Feel free to ask me anything.",
        "Hey! What's on your mind today?",
        "Hi there! Ready when you are.",
        "Hello! Let's get started.",
        "Hey! How can I assist you today?",
        "Good day! What can I help you with?",
        "Hi! I'm happy to help.",
        "Welcome back! What brings you here today?",
        "Hello there! What would you like assistance with?",
        "Hey! Looking for information or support?",
        "Great to have you here! How can I help?",
        "Hi! Tell me what you need.",
        "Hello! Ready to dive in?",
        "Hey there! Ask away.",
        "Greetings! What can I do for you today?",
        "Hi! Let's find what you're looking for.",
        "Hello! How's your day going?",
        "Hey! What would you like to explore?",
        "Glad you're here! How may I help?",
        "Welcome! Let's get you sorted.",
        "Hi there! What can I help you discover today?",
        "Hello! Just type your question and I'll do my best to help.",
        "Hey! I'm listening.",
        "Hi! What challenge can I help solve today?",
        "Greetings! Ready whenever you are.",
        "Hello! Let's make things happen.",
        "It's great to hear from you. How can I assist?",
        "I'm here and ready whenever you need help.",
        "Glad you stopped by. What can I do for you?",
        "Nice to meet you too! How may I help today?",
        "Thanks for reaching out. What would you like to know?",
        "Always happy to help. What's your question?",
        "Hello friend! How can I assist you today?",
        "Welcome aboard! What brings you here?",
        "Good to have you here. What are you working on?",
        "Hi! Let's get something done today.",
        "I'm ready to help with whatever you need.",
        "Let's explore your question together.",
        "How can I make things easier for you today?",
        "Ready for your next question!",
        "What can we work on together today?"
    ]
}
        ];

        const group = greetingGroups.find((item) => item.pattern.test(normalized));
        return group ? chooseRandom(group.options) : null;
    }


    let inactivityReminderIndex = 0;
    let pausedRecognitionRetryTimer = null;

    function clearInactivityTimer() {
        if (inactivityTimer !== null) {
            window.clearTimeout(inactivityTimer);
            inactivityTimer = null;
        }
    }

    function resetInactivityMonitor() {
        clearInactivityTimer();
        inactivityReminderIndex = 0;
        if (voiceSessionActive && !voiceSessionPaused && recognitionRunning) {
            scheduleNextInactivityReminder();
        }
    }

    function scheduleNextInactivityReminder() {
        if (inactivityTimer !== null) return;
        if (!voiceSessionActive || voiceSessionPaused || processingMessage ||
            !recognitionRunning || inactivityReminderIndex >= INACTIVITY_REMINDER_DELAYS.length) {
            return;
        }

        const delay = INACTIVITY_REMINDER_DELAYS[inactivityReminderIndex];
        inactivityTimer = window.setTimeout(() => {
            inactivityTimer = null;
            if (!voiceSessionActive || voiceSessionPaused || processingMessage) return;
            inactivityReminderIndex += 1;
            speakInactivityReminder();
        }, delay);
    }

    function getVoiceCommand(transcript) {
        const normalized = String(transcript || "")
            .toLowerCase()
            .replace(/[^a-z\s']/g, " ")
            .replace(/\s+/g, " ")
            .trim();

        const commandPhrases = {
    stop: [
        "stop",
        "stop conversation",
        "stop the conversation",
        "end conversation",
        "end the conversation",
        "end session",
        "stop listening",
        "stop assistant",
        "stop the assistant",
        "quit",
        "quit conversation",
        "quit assistant",
        "exit",
        "exit conversation",
        "exit session",
        "terminate",
        "terminate conversation",
        "terminate session",
        "close conversation",
        "close session",
        "shut down",
        "shut down assistant",
        "turn yourself off",
        "disable assistant",
        "cancel conversation",
        "cancel session",
        "that's all",
        "that is all",
        "that's enough",
        "that is enough",
        "enough",
        "we are done",
        "we're done",
        "done for now",
        "finished",
        "i am finished",
        "i'm finished",
        "i am done",
        "i'm done",
        "nothing else",
        "no more questions",
        "goodbye",
        "bye",
        "bye bye",
        "see you",
        "see you later",
        "talk later",
        "catch you later",
        "farewell",
        "have a nice day",
        "thank you goodbye",
        "thanks goodbye",
        "you can stop now",
        "you may stop",
        "stop now",
        "end now",
        "leave conversation",
        "leave session",
        "stop talking",
        "be quiet",
        "go away",
        "disconnect",
        "log off"
    ],

    pause: [
        "pause",
        "pause conversation",
        "pause the conversation",
        "pause assistant",
        "pause the assistant",
        "pause session",
        "pause for a moment",
        "pause for now",
        "hold on",
        "hold on a second",
        "hold on a minute",
        "hold up",
        "wait",
        "wait a second",
        "wait a minute",
        "give me a second",
        "give me a minute",
        "just a second",
        "just a minute",
        "one second",
        "one minute",
        "let me think",
        "let me check",
        "let me look",
        "hang on",
        "hang on a second",
        "hang on a minute",
        "stay there",
        "stay put",
        "not now",
        "pause for now",
        "stop for now",
        "take a break",
        "take a short break",
        "wait there",
        "be right back",
        "i'll be back",
        "i will be back",
        "give me some time",
        "pause listening",
        "stop listening for now",
        "temporarily stop",
        "temporarily pause",
        "hold the conversation",
        "let's pause",
        "lets pause",
        "freeze",
        "freeze conversation",
        "stand by",
        "standby",
        "go on hold",
        "put this on hold"
    ],

    resume: [
        "resume",
        "resume conversation",
        "resume the conversation",
        "resume assistant",
        "resume the assistant",
        "continue",
        "continue conversation",
        "continue the conversation",
        "continue session",
        "continue where we left off",
        "pick up where we left off",
        "carry on",
        "go on",
        "go ahead",
        "proceed",
        "start again",
        "start over",
        "restart conversation",
        "restart session",
        "restart assistant",
        "unpause",
        "unpause conversation",
        "unpause the conversation",
        "start listening",
        "begin listening",
        "listen again",
        "wake up",
        "wake up assistant",
        "i am back",
        "i'm back",
        "back again",
        "let's continue",
        "lets continue",
        "let's proceed",
        "lets proceed",
        "continue please",
        "resume please",
        "you can continue",
        "you may continue",
        "carry on please",
        "keep going",
        "keep talking",
        "continue talking",
        "go ahead please",
        "pick up again",
        "continue from there",
        "okay continue",
        "ok continue",
        "alright continue",
        "all right continue",
        "continue now",
        "resume now",
        "back to work",
        "let's get started again",
        "lets get started again",
        "restart from where we stopped",
        "come back online"
    ]
};

        const stripped = normalized.replace(
            /^(please |can you |assistant |hey assistant )+/,
            ""
        );
        for (const [command, phrases] of Object.entries(commandPhrases)) {
            if (phrases.includes(normalized) || phrases.includes(stripped)) {
                return command;
            }
        }
        return null;
    }

    function notifyParent(state, detail) {
        if (window.parent === window) {
            return;
        }

        window.parent.postMessage(
            {
                type: "BIZWORLD_VOICE_STATE",
                state: state,
                detail: detail || null
            },
            window.location.origin
        );
    }

    function updateStatus(text) {
        connectionStatus.textContent = text;
    }

    function updateAudioStatus(text) {
        audioStatus.textContent = text;
    }

    function addMessage(text, sender) {
        const message = document.createElement("div");
        message.className =
            sender === "user"
                ? "message user-message"
                : "message assistant-message";

        const content = document.createElement("div");
        content.className = "message-content";
        content.textContent = text;

        message.appendChild(content);
        chatMessages.appendChild(message);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return content;
    }

    function setLoading(loading) {
        sendButton.disabled = loading;
        messageInput.disabled = loading;
        typingIndicator.classList.toggle("hidden", !loading);
        sendButton.textContent = loading ? "Sending..." : "Send";
    }

    function updateAudioButton() {
        audioToggle.textContent = isPaused ? "Resume Audio" : "Pause Audio";
    }

    // -----------------------------------------
    // SPEECH RECOGNITION
    // -----------------------------------------
    function initializeRecognition() {
        if (!SpeechRecognition) {
            updateStatus("Voice input is not supported");
            updateAudioStatus(
                "Use a supported browser such as Chrome or Edge for voice input."
            );
            notifyParent("unsupported", "Speech recognition is unavailable");
            return false;
        }

        if (recognition) {
            return true;
        }

        recognition = new SpeechRecognition();
        recognition.lang = document.documentElement.lang || "en-US";
        recognition.continuous = false;
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;

        recognition.onstart = () => {
            recognitionRunning = true;
            if (voiceSessionPaused) {
                updateStatus("Paused - listening for a voice command");
                updateAudioStatus('Say "resume" to continue or "stop" to end.');
                return;
            }
            updateStatus("Listening");
            updateAudioStatus("Assistant is listening...");
            notifyParent("listening");
            scheduleNextInactivityReminder();
        };

        recognition.onresult = (event) => {
            let transcript = "";
            let interimTranscript = "";

            for (let i = event.resultIndex; i < event.results.length; i++) {
                if (event.results[i].isFinal) {
                    transcript += event.results[i][0].transcript;
                } else {
                    interimTranscript += event.results[i][0].transcript;
                }
            }

            transcript = transcript.trim();
            if (!transcript) {
                // Any detected speech resets the silence countdown, even before
                // the browser has finalized the complete sentence.
                if (interimTranscript.trim() && !voiceSessionPaused) {
                    resetInactivityMonitor();
                }
                return;
            }
            console.log("User spoke:", transcript); // <-- Add here


            stopRecognition();

            // While paused, only Resume and Stop are accepted.
            if (voiceSessionPaused) {
                const pausedCommand = getVoiceCommand(transcript);
                if (pausedCommand === "resume") {
                    addMessage(transcript, "user");
                    resetInactivityMonitor();
                    resumeVoiceSession();
                } else if (pausedCommand === "stop") {
                    addMessage(transcript, "user");
                    stopVoiceSession();
                } else {
                    window.setTimeout(() => {
                        if (voiceSessionActive && voiceSessionPaused) startRecognition(true);
                    }, 250);
                }
                return;
            }

            const voiceCommand = getVoiceCommand(transcript);
            if (voiceCommand) {
                addMessage(transcript, "user");
                resetInactivityMonitor();
                if (voiceCommand === "pause") pauseVoiceSession();
                else if (voiceCommand === "resume") resumeVoiceSession();
                else if (voiceCommand === "stop") stopVoiceSession();
                return;
            }

            const greetingReply = getGreetingResponse(transcript);
            if (greetingReply) {
                resetInactivityMonitor();
                addMessage(transcript, "user");
                addMessage(greetingReply, "assistant");
                lastUserUtterance = transcript;
                lastAssistantResponse = greetingReply;
                processingMessage = true;
                restartRecognitionAfterResponse = true;
                speakDirectTTS(greetingReply, "greeting_response");
                return;
            }

            resetInactivityMonitor();
            addMessage(transcript, "user");
            messageInput.value = "";
            processingMessage = true;
            restartRecognitionAfterResponse = true;
            updateStatus("Processing");
            updateAudioStatus("Assistant is processing...");
            notifyParent("processing");
            sendMessage(transcript, { showUserMessage: false });
        };

        recognition.onerror = (event) => {
            console.warn("Speech recognition error:", event.error);
            recognitionRunning = false;

            if (event.error === "not-allowed" || event.error === "service-not-allowed") {
                voiceSessionActive = false;
                updateStatus("Microphone access denied");
                updateAudioStatus("Please allow microphone access in your browser.");
                notifyParent("error", "Microphone access denied");
                return;
            }

            if (event.error === "audio-capture") {
                updateStatus("Microphone unavailable");
                updateAudioStatus("Check that a microphone is connected and enabled.");
                notifyParent("error", "Microphone unavailable");
                return;
            }

            // no-speech and transient recognition errors can safely retry.
            if (voiceSessionActive && !processingMessage && responseStreamDone) {
                window.setTimeout(startRecognition, 500);
            }
        };

        recognition.onend = () => {
            recognitionRunning = false;
            if (voiceSessionActive && voiceSessionPaused) {
                if (pausedRecognitionRetryTimer !== null) {
                    window.clearTimeout(pausedRecognitionRetryTimer);
                }
                pausedRecognitionRetryTimer = window.setTimeout(() => {
                    pausedRecognitionRetryTimer = null;
                    if (voiceSessionActive && voiceSessionPaused && !recognitionRunning) {
                        startRecognition(true);
                    }
                }, 300);
                return;
            }

            if (voiceSessionActive && !processingMessage &&
                responseStreamDone && !isPlaying && audioQueue.length === 0) {
                maybeStartListening();
            }
        };

        return true;
    }


    // console.log("user message is:", transcript);
    function startRecognition(allowPausedCommands = false) {
        const pausedCommandListening = allowPausedCommands && voiceSessionPaused;
        if (!voiceSessionActive || (voiceSessionPaused && !pausedCommandListening)) return;

        if (!pausedCommandListening &&
            (processingMessage || isPlaying || audioQueue.length > 0 || !responseStreamDone || isPaused)) {
            return;
        }

        if (!initializeRecognition()) {
            return;
        }

        if (recognitionRunning) {
            return;
        }

        try {
            recognition.start();
        } catch (error) {
            // InvalidStateError can occur if the browser is still closing
            // the previous recognition session.
            console.warn("Could not start speech recognition:", error);
            window.setTimeout(() => {
                const mayRetry = voiceSessionActive && !recognitionRunning &&
                    (pausedCommandListening
                        ? voiceSessionPaused
                        : (!voiceSessionPaused && !processingMessage && responseStreamDone));
                if (mayRetry) {
                    try {
                        recognition.start();
                    } catch (retryError) {
                        console.warn("Speech recognition retry failed:", retryError);
                    }
                }
            }, 350);
        }
    }

    function stopRecognition() {
        if (!recognition || !recognitionRunning) {
            return;
        }

        try {
            recognition.stop();
        } catch (error) {
            console.debug("Speech recognition stop:", error);
        }

        recognitionRunning = false;
    }

    function maybeStartListening() {
        if (!voiceSessionActive || voiceSessionPaused || processingMessage || !responseStreamDone ||
            isPlaying || audioQueue.length > 0 || isPaused) {
            return;
        }

        processingMessage = false;
        updateStatus("Ready");
        updateAudioStatus("Assistant is listening...");
        startRecognition();
    }

    // -----------------------------------------
    // AUDIO QUEUE / STREAMED GCM TTS
    // -----------------------------------------
    function enqueueAudio(base64Audio) {
        if (!audioEnabled) {
            return;
        }

        try {
            const binaryString = atob(base64Audio);
            const bytes = new Uint8Array(binaryString.length);

            for (let i = 0; i < binaryString.length; i++) {
                bytes[i] = binaryString.charCodeAt(i);
            }

            const audioBlob = new Blob([bytes], { type: "audio/mpeg" });
            const audioUrl = URL.createObjectURL(audioBlob);
            audioQueue.push(audioUrl);
            updateAudioStatus(`Audio queued: ${audioQueue.length}`);
            playNextAudio();
        } catch (error) {
            console.error("Audio decoding failed:", error);
            updateAudioStatus("Unable to decode audio");
        }
    }

    async function playNextAudio() {
        if (isPlaying || isPaused || voiceSessionPaused || !audioEnabled || audioQueue.length === 0) {
            if (!isPlaying && audioQueue.length === 0) {
                maybeStartListening();
            }
            return;
        }

        currentAudioUrl = audioQueue.shift();
        audioPlayer.src = currentAudioUrl;
        isPlaying = true;

        stopRecognition();
        updateAudioButton();
        updateAudioStatus("Assistant is speaking...");
        notifyParent("speaking");

        try {
            await audioPlayer.play();
        } catch (error) {
            console.warn("Browser blocked audio playback:", error);
            isPlaying = false;
            isPaused = true;
            audioQueue.unshift(currentAudioUrl);
            currentAudioUrl = null;
            audioPlayer.removeAttribute("src");
            updateAudioButton();
            updateAudioStatus("Tap Resume Audio to start playback");
            notifyParent("audio_blocked");
        }
    }

    function finishCurrentAudio() {
        isPlaying = false;

        if (currentAudioUrl) {
            URL.revokeObjectURL(currentAudioUrl);
            currentAudioUrl = null;
        }

        audioPlayer.removeAttribute("src");
        audioPlayer.load();

        if (audioQueue.length > 0 && !isPaused) {
            playNextAudio();
            return;
        }

        updateAudioButton();
        if (responseStreamDone) {
            updateAudioStatus("Audio playback complete");
            maybeStartListening();
        }
    }

    audioPlayer.addEventListener("ended", finishCurrentAudio);

    audioPlayer.addEventListener("error", () => {
        console.error("Audio playback error");
        finishCurrentAudio();
        updateAudioStatus("Audio playback error");
    });

    audioToggle.addEventListener("click", async () => {
        if (isPlaying && !audioPlayer.paused) {
            audioPlayer.pause();
            isPaused = true;
            updateAudioStatus("Audio paused");
            updateAudioButton();
            return;
        }

        if (isPaused && currentAudioUrl) {
            try {
                await audioPlayer.play();
                isPaused = false;
                isPlaying = true;
                updateAudioStatus("Assistant is speaking...");
                updateAudioButton();
                notifyParent("speaking");
            } catch (error) {
                console.error("Unable to resume audio:", error);
                updateAudioStatus("Unable to resume audio");
            }
            return;
        }

        isPaused = false;
        playNextAudio();
    });

    // -----------------------------------------
    // SERVER-SENT EVENTS
    // -----------------------------------------
    function handleSSEEvent(eventBlock) {
        const lines = eventBlock.split(/\r?\n/);
        let eventName = "message";
        const dataLines = [];

        for (const line of lines) {
            if (line.startsWith("event:")) {
                eventName = line.substring(6).trim();
            } else if (line.startsWith("data:")) {
                dataLines.push(line.substring(5).trimStart());
            }
        }

        if (dataLines.length === 0) {
            return;
        }

        let data;
        try {
            data = JSON.parse(dataLines.join("\n"));
        } catch (error) {
            console.error("Invalid SSE JSON:", error);
            return;
        }

        switch (eventName) {
            case "response":
                handleResponse(data);
                break;
            case "audio":
                handleAudio(data);
                break;
            case "done":
                handleDone(data);
                break;
            case "error":
                handleError(data);
                break;
            default:
                console.log("Unknown SSE event:", eventName);
        }
    }

    function handleResponse(data) {
        conversationId = data.conversation_id || conversationId;
        if (conversationId) {
            sessionStorage.setItem("gcm_conversation_id", conversationId);
        }

        if (data.visitor_session_token) {
            visitorSessionToken = data.visitor_session_token;
            sessionStorage.setItem("gcm_visitor_token", visitorSessionToken);
        }

        if (data.message) {
            lastAssistantResponse = data.message;
            addMessage(data.message, "assistant");
        }

        updateStatus("Response received");
    }

    function handleAudio(data) {
        if (!data.audio) {
            return;
        }

        console.log(`Audio chunk ${data.index + 1}/${data.total}`, data.language);
        enqueueAudio(data.audio);
    }

    function handleDone(data) {
        console.log("Voice response completed:", data);
        responseStreamDone = true;
        setLoading(false);

        if (audioQueue.length === 0 && !isPlaying) {
            updateAudioStatus("Audio playback complete");
            maybeStartListening();
        }
    }

    function handleError(data) {
        console.error("Voice API error:", data);
        updateStatus("Speech unavailable");
        updateAudioStatus(data.message || "Speech generation failed");
        responseStreamDone = true;
        setLoading(false);

        if (audioQueue.length === 0 && !isPlaying) {
            maybeStartListening();
        }
    }

    async function readSSEStream(response) {
        if (!response.body) {
            throw new Error("Streaming response body is unavailable");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let buffer = "";

        try {
            while (true) {
                const { value, done } = await reader.read();
                if (done) {
                    break;
                }

                buffer += decoder.decode(value, { stream: true });
                const events = buffer.split(/\r?\n\r?\n/);
                buffer = events.pop() || "";

                for (const eventBlock of events) {
                    if (eventBlock.trim()) {
                        handleSSEEvent(eventBlock);
                    }
                }
            }

            buffer += decoder.decode();
            if (buffer.trim()) {
                handleSSEEvent(buffer);
            }
        } finally {
            reader.releaseLock();
        }
    }

    // -----------------------------------------
    // SEND MESSAGE TO THE EXISTING GCM VOICE API
    // -----------------------------------------
    async function sendMessage(message, options = {}) {
        const showUserMessage = options.showUserMessage !== false;

        if (showUserMessage) addMessage(message, "user");
        lastUserUtterance = String(message || "").trim();
        if (voiceSessionActive) resetInactivityMonitor();

        responseStreamDone = false;
        processingMessage = true;
        stopRecognition();
        updateStatus("Assistant is processing...");
        updateAudioStatus("Assistant is processing...");
        notifyParent("processing");
        setLoading(true);

        const requestBody = {
            message: message,
            conversation_id: conversationId,
            visitor_session_token: visitorSessionToken
        };

        // console.log("user message is:", message);

        const requestController = new AbortController();
        activeVoiceRequestController = requestController;

        try {
            const response = await fetch(VOICE_API_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "text/event-stream"
                },
                credentials: "same-origin",
                signal: requestController.signal,
                body: JSON.stringify(requestBody)
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`HTTP ${response.status}: ${errorText}`);
            }

            await readSSEStream(response);

            // Protect against an API stream ending without a done event.
            if (!responseStreamDone) {
                responseStreamDone = true;
                setLoading(false);
            }
        } catch (error) {
            if (error.name !== "AbortError") {
                console.error("Chat request failed:", error);
                responseStreamDone = true;
                setLoading(false);
                updateStatus("Connection error");
                addMessage(
                    "Sorry, something went wrong. Please try again.",
                    "assistant"
                );
                notifyParent("error", "The voice request failed");
            }
        } finally {
            if (activeVoiceRequestController === requestController) {
                activeVoiceRequestController = null;
            }
            processingMessage = false;
            if (voiceSessionActive) {
                maybeStartListening();
            } else {
                messageInput.focus();
            }
        }
    }

    // -----------------------------------------
    // DIRECT TTS FOR THE OPENING GREETING
    // This bypasses chatbot JSON/LLM processing entirely.
    // -----------------------------------------
    async function speakDirectTTS(text, purpose) {
        responseStreamDone = false;
        processingMessage = true;
        stopRecognition();

        const isGreeting = purpose === "greeting";
        const isInactivity = purpose === "inactivity";
        updateStatus(isGreeting ? "Preparing welcome greeting..." : "Preparing assistant response...");
        updateAudioStatus(isGreeting
            ? "Sending greeting directly to GCM TTS..."
            : (isInactivity ? "Speaking a contextual reminder..." : "Speaking greeting response..."));
        notifyParent(isGreeting ? "starting" : "speaking");
        setLoading(true);

        const requestController = new AbortController();
        activeVoiceRequestController = requestController;

        try {
            const response = await fetch(TTS_API_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "text/event-stream"
                },
                credentials: "same-origin",
                signal: requestController.signal,
                body: JSON.stringify({ text: text })
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`TTS HTTP ${response.status}: ${errorText}`);
            }

            await readSSEStream(response);
            if (!responseStreamDone) {
                responseStreamDone = true;
                setLoading(false);
            }
        } catch (error) {
            if (error.name !== "AbortError") {
                console.error("Direct TTS failed:", error);
                responseStreamDone = true;
                setLoading(false);
                updateStatus(isGreeting ? "Greeting speech unavailable" : "Reminder speech unavailable");
                updateAudioStatus("Unable to generate speech.");
                notifyParent("error", "Direct TTS request failed");
            }
        } finally {
            if (activeVoiceRequestController === requestController) {
                activeVoiceRequestController = null;
            }
            processingMessage = false;
            if (voiceSessionActive && responseStreamDone &&
                !isPlaying && audioQueue.length === 0 && !voiceSessionPaused) {
                maybeStartListening();
            }
        }
    }

    async function speakGreeting(greetingText) {
        return speakDirectTTS(greetingText, "greeting");
    }

    async function speakInactivityReminder() {
        if (!voiceSessionActive || voiceSessionPaused) return;
        const reminderText = buildInactivityReminderText();
        addMessage(reminderText, "assistant");
        await speakDirectTTS(reminderText, "inactivity");
    }

    // -----------------------------------------
    // START / STOP VOICE SESSION
    // -----------------------------------------
    async function startVoiceSession() {
        if (voiceSessionActive) {
            return;
        }

        voiceSessionActive = true;
        voiceSessionPaused = false;
        isPaused = false;
        processingMessage = true;
        restartRecognitionAfterResponse = true;

        if (!initializeRecognition()) {
            voiceSessionActive = false;
            return;
        }

        updateStatus("Starting assistant...");
        updateAudioStatus("Preparing your welcome greeting...");

        if (!greetingStarted) {
            greetingStarted = true;
            // Build greeting text locally, then call the direct TTS endpoint.
            // The greeting does not go through /api/v1/chat or /api/v1/chat/voice.
            const greetingText = buildGreetingText();
            console.info("BizWorldUSA direct TTS greeting:", greetingText);
            await speakGreeting(greetingText);
        } else {
            processingMessage = false;
            responseStreamDone = true;
            startRecognition();
        }
    }

    function pauseVoiceSession() {
        if (!voiceSessionActive || voiceSessionPaused) return;

        clearInactivityTimer();
        voiceSessionPaused = true;
        isPaused = true;
        stopRecognition();

        if (isPlaying && !audioPlayer.paused) audioPlayer.pause();

        updateAudioButton();
        updateStatus("Voice session paused");
        updateAudioStatus('Say "resume" to continue or "stop" to end.');
        notifyParent("paused");

        if (pausedRecognitionRetryTimer !== null) {
            window.clearTimeout(pausedRecognitionRetryTimer);
        }
        pausedRecognitionRetryTimer = window.setTimeout(() => {
            pausedRecognitionRetryTimer = null;
            if (voiceSessionActive && voiceSessionPaused && !recognitionRunning) {
                startRecognition(true);
            }
        }, 300);
    }

    async function resumeVoiceSession() {
        if (!voiceSessionActive || !voiceSessionPaused) return;

        voiceSessionPaused = false;
        isPaused = false;
        clearInactivityTimer();
        inactivityReminderIndex = 0;
        if (pausedRecognitionRetryTimer !== null) {
            window.clearTimeout(pausedRecognitionRetryTimer);
            pausedRecognitionRetryTimer = null;
        }
        stopRecognition();
        updateAudioButton();

        if (currentAudioUrl && audioPlayer.paused) {
            try {
                await audioPlayer.play();
                isPlaying = true;
                updateAudioStatus("Assistant is speaking...");
                notifyParent("speaking");
                return;
            } catch (error) {
                console.warn("Unable to resume assistant audio:", error);
                isPaused = true;
                voiceSessionPaused = true;
                updateAudioButton();
                notifyParent("paused");
                return;
            }
        }

        if (audioQueue.length > 0) {
            playNextAudio();
        } else if (responseStreamDone && !processingMessage) {
            maybeStartListening();
        } else {
            updateStatus("Resuming conversation...");
            notifyParent("processing");
        }
    }

    function stopVoiceSession() {
        voiceSessionActive = false;
        voiceSessionPaused = false;
        processingMessage = false;
        isPaused = false;
        clearInactivityTimer();
        inactivityReminderIndex = 0;
        if (pausedRecognitionRetryTimer !== null) {
            window.clearTimeout(pausedRecognitionRetryTimer);
            pausedRecognitionRetryTimer = null;
        }
        stopRecognition();

        if (activeVoiceRequestController) {
            activeVoiceRequestController.abort();
            activeVoiceRequestController = null;
        }

        audioPlayer.pause();
        audioPlayer.removeAttribute("src");
        audioPlayer.load();
        isPlaying = false;

        if (currentAudioUrl) {
            URL.revokeObjectURL(currentAudioUrl);
            currentAudioUrl = null;
        }
        audioQueue.forEach((url) => URL.revokeObjectURL(url));
        audioQueue = [];
        responseStreamDone = true;

        updateAudioButton();
        notifyParent("idle");
        updateStatus("Voice session stopped");
        updateAudioStatus("Voice assistant is not listening");
    }

    // Tell the BizWorldUSA demo page that the embedded voice engine is ready.
    // The parent waits for this signal before sending BIZWORLD_START_VOICE,
    // preventing the start message from being lost during iframe loading.
    if (window.parent !== window) {
        window.parent.postMessage(
            { type: "BIZWORLD_CHAT_READY" },
            window.location.origin
        );
    }

    // The BizWorldUSA parent page sends this after the visitor clicks Yes
    // and grants microphone permission.
    window.addEventListener("message", (event) => {
        if (event.origin !== window.location.origin ||
            event.source !== window.parent ||
            !event.data || typeof event.data !== "object") {
            return;
        }

        if (event.data.type === "BIZWORLD_PARENT_READY_PING") {
            window.parent.postMessage(
                { type: "BIZWORLD_CHAT_READY" },
                window.location.origin
            );
        } else if (event.data.type === "BIZWORLD_START_VOICE") {
            startVoiceSession();
        } else if (event.data.type === "BIZWORLD_PAUSE_VOICE") {
            pauseVoiceSession();
        } else if (event.data.type === "BIZWORLD_RESUME_VOICE") {
            resumeVoiceSession();
        } else if (event.data.type === "BIZWORLD_STOP_VOICE") {
            stopVoiceSession();
        }
    });

    // -----------------------------------------
    // FORM SUBMISSION
    // -----------------------------------------
    chatForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const message = messageInput.value.trim();

        if (!message) {
            return;
        }

        messageInput.value = "";
        const greetingReply = getGreetingResponse(message);
        if (greetingReply) {
            addMessage(message, "user");
            addMessage(greetingReply, "assistant");
            lastUserUtterance = message;
            lastAssistantResponse = greetingReply;
            if (voiceSessionActive) {
                resetInactivityMonitor();
                restartRecognitionAfterResponse = true;
                await speakDirectTTS(greetingReply, "greeting_response");
            }
            return;
        }
        if (voiceSessionActive) resetInactivityMonitor();
        restartRecognitionAfterResponse = voiceSessionActive;
        await sendMessage(message);
    });

    // -----------------------------------------
    // INITIAL STATE
    // -----------------------------------------
    updateStatus("Ready");
    updateAudioStatus("Audio ready");
    updateAudioButton();
});
