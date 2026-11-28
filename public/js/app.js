const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const questionInput = document.getElementById("question-input");
const sendButton = document.getElementById("send-button");
const starterChips = document.getElementById("starter-chips");
const typingIndicator = document.getElementById("typing-indicator");
const footerContacts = document.getElementById("footer-contacts");
const disclaimerBanner = document.getElementById("disclaimer-banner");
const privacyBanner = document.getElementById("privacy-banner");

let verifiedContacts = { phone: "", email: "", hours: "" };

function appendMessage(roleClass, text) {
  const wrapper = document.createElement("div");
  wrapper.className = `msg ${roleClass}`;
  const body = document.createElement("p");
  body.className = "msg-text";
  body.textContent = text;
  wrapper.appendChild(body);
  chatLog.appendChild(wrapper);
  chatLog.scrollTop = chatLog.scrollHeight;
  return wrapper;
}

function attachFeedbackControls(wrapper, requestId) {
  const row = document.createElement("div");
  row.className = "feedback-row";

  const statusSpan = document.createElement("span");
  statusSpan.className = "msg-meta";

  const buttons = [
    { label: "Helpful", rating: 1, symbol: "Helpful (Yes)" },
    { label: "Not helpful", rating: -1, symbol: "Not helpful (No)" },
  ];

  for (const cfg of buttons) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "thumb-btn";
    btn.setAttribute("aria-label", cfg.label);
    btn.setAttribute("aria-pressed", "false");
    btn.textContent = cfg.symbol;
    btn.addEventListener("click", async () => {
      for (const sibling of row.querySelectorAll("button")) {
        sibling.disabled = true;
        sibling.setAttribute("aria-pressed", "false");
      }
      btn.setAttribute("aria-pressed", "true");
      try {
        const res = await fetch("/api/feedback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ request_id: requestId, rating: cfg.rating }),
        });
        statusSpan.textContent = res.ok ? "Thanks for your feedback." : "Feedback not saved.";
      } catch {
        statusSpan.textContent = "Feedback failed.";
      }
    });
    row.appendChild(btn);
  }
  row.appendChild(statusSpan);
  wrapper.appendChild(row);
}

function renderBotResponse(data) {
  const text =
    data.route === "suggest"
      ? "Did you mean one of these questions?"
      : data.answer || "No answer available.";
  const wrapper = appendMessage("msg-bot", text);

  if (Array.isArray(data.suggestions) && data.suggestions.length > 0) {
    const sugWrap = document.createElement("div");
    sugWrap.className = "chips-grid";
    for (const q of data.suggestions) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "chip-btn";
      chip.textContent = q;
      chip.addEventListener("click", () => submitQuestion(q));
      sugWrap.appendChild(chip);
    }
    wrapper.appendChild(sugWrap);
  }

  const meta = document.createElement("div");
  meta.className = "msg-meta";
  if (Array.isArray(data.sources)) {
    for (const src of data.sources) {
      if (src.url && src.url.startsWith("https://")) {
        const link = document.createElement("a");
        link.href = src.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "Official source";
        meta.appendChild(link);
      }
    }
  }
  if (data.last_verified) {
    const ver = document.createElement("span");
    ver.textContent = `Verified: ${data.last_verified}`;
    meta.appendChild(ver);
  }
  if (meta.childNodes.length > 0) {
    wrapper.appendChild(meta);
  }

  if (data.request_id) {
    attachFeedbackControls(wrapper, data.request_id);
  }
}

function renderError(message, originalQuestion) {
  const contactHint = verifiedContacts.phone
    ? ` Contact office: ${verifiedContacts.phone} / ${verifiedContacts.email}.`
    : "";
  const wrapper = appendMessage("msg-error", `${message}${contactHint}`);
  const retryBtn = document.createElement("button");
  retryBtn.type = "button";
  retryBtn.className = "retry-btn";
  retryBtn.textContent = "Retry";
  retryBtn.addEventListener("click", () => submitQuestion(originalQuestion));
  wrapper.appendChild(retryBtn);
}

async function submitQuestion(rawQuestion) {
  const question = rawQuestion.trim();
  if (!question) {
    return;
  }
  appendMessage("msg-user", question);
  questionInput.value = "";
  sendButton.disabled = true;
  typingIndicator.hidden = false;

  try {
    const resp = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await resp.json();
    if (!resp.ok) {
      const msg = data?.error?.message || "Unable to get an answer.";
      renderError(msg, question);
      return;
    }
    renderBotResponse(data);
  } catch {
    renderError("Network error. Please try again.", question);
  } finally {
    typingIndicator.hidden = true;
    sendButton.disabled = false;
    questionInput.focus();
  }
}

async function init() {
  chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    submitQuestion(questionInput.value);
  });

  try {
    const resp = await fetch("/api/suggestions");
    if (!resp.ok) {
      return;
    }
    const data = await resp.json();
    if (data.disclaimer) {
      disclaimerBanner.textContent = data.disclaimer;
    }
    if (data.privacy_notice) {
      privacyBanner.textContent = data.privacy_notice;
    }
    if (data.contacts) {
      verifiedContacts = data.contacts;
      footerContacts.textContent = `College Office: ${data.contacts.phone} | ${data.contacts.email} | ${data.contacts.hours}`;
    }
    if (Array.isArray(data.questions)) {
      starterChips.replaceChildren();
      for (const q of data.questions) {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "chip-btn";
        chip.textContent = q;
        chip.addEventListener("click", () => submitQuestion(q));
        starterChips.appendChild(chip);
      }
    }
  } catch {
    footerContacts.textContent = "Unable to load starter questions.";
  }
}

init();
