const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;

function showToast(message, type = "success") {
  const region = document.getElementById("toast-region");
  if (!region) return;
  const toast = document.createElement("div");
  toast.className = `toast${type === "error" ? " is-error" : " is-success"}`;
  toast.textContent = message;
  region.append(toast);
  window.setTimeout(() => toast.remove(), 4200);
}

async function apiRequest(url, options = {}) {
  const headers = new Headers(options.headers || {});
  if (csrfToken) headers.set("X-CSRFToken", csrfToken);
  const response = await fetch(url, { ...options, headers });
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok) {
    const error = new Error(payload?.error || `Request failed (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  if (payload === null) throw new Error("The server returned an unreadable response.");
  return payload;
}

const themeToggle = document.getElementById("theme-toggle");
if (themeToggle) {
  const root = document.documentElement;
  try {
    const storedTheme = localStorage.getItem("mailguard-theme");
    root.dataset.theme = storedTheme === "dark" ? "dark" : "light";
  } catch {
    root.dataset.theme = "light";
  }
  const updateThemeLabel = () => {
    const dark = root.dataset.theme === "dark";
    const label = dark ? "Switch to light theme" : "Switch to dark theme";
    themeToggle.setAttribute("aria-label", label);
    themeToggle.setAttribute("title", label);
  };
  updateThemeLabel();
  themeToggle.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try {
      localStorage.setItem("mailguard-theme", root.dataset.theme);
    } catch {
      showToast("Theme changed for this page. Browser storage is unavailable.", "error");
    }
    updateThemeLabel();
  });
}

const appShell = document.getElementById("app-shell");
const sidebar = document.getElementById("app-sidebar");
const sidebarToggle = document.getElementById("sidebar-toggle");
const sidebarBackdrop = document.getElementById("sidebar-backdrop");
const profileMenu = document.querySelector(".profile-menu");
if (profileMenu) {
  document.addEventListener("click", event => {
    if (profileMenu.open && !profileMenu.contains(event.target)) profileMenu.open = false;
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && profileMenu.open) {
      profileMenu.open = false;
      profileMenu.querySelector("summary")?.focus();
    }
  });
}
if (appShell && sidebar && sidebarToggle) {
  const mobileQuery = window.matchMedia("(max-width: 900px)");
  const closeMobileSidebar = () => {
    sidebar.classList.remove("is-open");
    if (sidebarBackdrop) sidebarBackdrop.hidden = true;
    sidebarToggle.setAttribute("aria-expanded", "false");
    sidebarToggle.setAttribute("aria-label", "Open navigation");
  };
  if (mobileQuery.matches) {
    closeMobileSidebar();
  } else {
    sidebarToggle.setAttribute("aria-expanded", "true");
    sidebarToggle.setAttribute("aria-label", "Collapse navigation");
  }
  sidebarToggle.addEventListener("click", () => {
    if (mobileQuery.matches) {
      const opening = !sidebar.classList.contains("is-open");
      sidebar.classList.toggle("is-open", opening);
      if (sidebarBackdrop) sidebarBackdrop.hidden = !opening;
      sidebarToggle.setAttribute("aria-expanded", String(opening));
      sidebarToggle.setAttribute("aria-label", opening ? "Close navigation" : "Open navigation");
      if (opening) sidebar.querySelector("a")?.focus();
    } else {
      const collapsed = appShell.classList.toggle("sidebar-collapsed");
      sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
      sidebarToggle.setAttribute("aria-label", collapsed ? "Expand navigation" : "Collapse navigation");
    }
  });
  sidebarBackdrop?.addEventListener("click", () => {
    closeMobileSidebar();
    sidebarToggle.focus();
  });
  sidebar.querySelectorAll("a").forEach(link => link.addEventListener("click", () => {
    if (mobileQuery.matches) closeMobileSidebar();
  }));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && sidebar.classList.contains("is-open")) {
      closeMobileSidebar();
      sidebarToggle.focus();
    }
  });
  mobileQuery.addEventListener("change", event => {
    if (event.matches) {
      closeMobileSidebar();
    } else {
      sidebar.classList.remove("is-open");
      if (sidebarBackdrop) sidebarBackdrop.hidden = true;
      const collapsed = appShell.classList.contains("sidebar-collapsed");
      sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
      sidebarToggle.setAttribute("aria-label", collapsed ? "Expand navigation" : "Collapse navigation");
    }
  });
}

document.querySelectorAll("[data-password-toggle]").forEach(button => {
  const input = document.getElementById(button.dataset.passwordToggle);
  if (!input) return;
  button.addEventListener("click", () => {
    const reveal = input.type === "password";
    input.type = reveal ? "text" : "password";
    button.textContent = reveal ? "Hide" : "Show";
    button.setAttribute("aria-pressed", String(reveal));
  });
});

document.querySelectorAll("[data-loading-form]").forEach(form => {
  form.addEventListener("submit", () => {
    if (!form.checkValidity()) return;
    const button = form.querySelector('button[type="submit"]');
    if (!button) return;
    button.dataset.originalLabel = button.textContent;
    button.disabled = true;
    button.textContent = form.dataset.loadingLabel || "Please wait…";
  });
});

const passwordForm = document.querySelector('form input[name="confirm_password"]')?.form;
if (passwordForm) {
  const newPassword = passwordForm.querySelector('[name="new_password"]');
  const confirmPassword = passwordForm.querySelector('[name="confirm_password"]');
  const validateConfirmation = () => {
    confirmPassword.setCustomValidity(
      confirmPassword.value && newPassword.value !== confirmPassword.value
        ? "The new passwords do not match."
        : "",
    );
  };
  newPassword.addEventListener("input", validateConfirmation);
  confirmPassword.addEventListener("input", validateConfirmation);
}

function updateModelStatus(status, ids) {
  const ready = Boolean(status.model_ready);
  const label = ready ? "Ready" : "Unavailable";
  const statusNode = document.getElementById(ids.status);
  const noteNode = document.getElementById(ids.note);
  const dotNode = document.getElementById(ids.dot);
  if (statusNode) statusNode.textContent = label;
  if (noteNode) noteNode.textContent = ready
    ? (status.active_model || status.model_backend || "A local model") + " is active."
    : (status.model_message || "Prediction service unavailable.");
  if (dotNode) {
    dotNode.classList.toggle("is-ready", ready);
    dotNode.classList.toggle("is-offline", !ready);
    dotNode.classList.remove("status-pending");
  }
  const badge = document.getElementById(ids.badge);
  if (badge) {
    badge.classList.toggle("badge-success", ready);
    badge.classList.toggle("badge-danger", !ready);
  }
}

async function loadModelStatus(ids) {
  try {
    const status = await apiRequest("/api/health");
    updateModelStatus(status, ids);
  } catch (error) {
    updateModelStatus({
      model_ready: false,
      model_message: error.message,
    }, ids);
  }
}

if (document.getElementById("model-status")) {
  loadModelStatus({ status: "model-status", note: "model-status-note", dot: "model-status-dot" });
}
if (document.getElementById("insights-model-status")) {
  loadModelStatus({ status: "insights-model-status", note: "insights-model-note", dot: "insights-model-dot", badge: "insights-model-badge" });
}

const analysisTabs = Array.from(document.querySelectorAll("[data-analysis-tab]"));
const analysisPanels = Array.from(document.querySelectorAll("[data-analysis-panel]"));
function selectAnalysisMode(mode, moveFocus = false) {
  analysisTabs.forEach(tab => {
    const active = tab.dataset.analysisTab === mode;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
    if (active && moveFocus) tab.focus();
  });
  analysisPanels.forEach(panel => {
    panel.hidden = panel.dataset.analysisPanel !== mode;
  });
}
analysisTabs.forEach((tab, index) => {
  tab.addEventListener("click", () => selectAnalysisMode(tab.dataset.analysisTab));
  tab.addEventListener("keydown", event => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    let nextIndex = index;
    if (event.key === "ArrowRight") nextIndex = (index + 1) % analysisTabs.length;
    if (event.key === "ArrowLeft") nextIndex = (index - 1 + analysisTabs.length) % analysisTabs.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = analysisTabs.length - 1;
    selectAnalysisMode(analysisTabs[nextIndex].dataset.analysisTab, true);
  });
});

function updateCharacterCount(input, output) {
  if (input && output) output.textContent = `${input.value.length.toLocaleString()} / 100,000`;
}
[
  ["message-body", "message-count"],
  ["email-body", "email-count"],
].forEach(([inputId, outputId]) => {
  const input = document.getElementById(inputId);
  const output = document.getElementById(outputId);
  if (!input || !output) return;
  input.addEventListener("input", () => updateCharacterCount(input, output));
  input.form?.addEventListener("reset", () => window.setTimeout(() => updateCharacterCount(input, output)));
});

function appendResultSection(container, title, values, emptyLabel, asLinks = false) {
  const section = document.createElement("section");
  section.className = "result-section";
  const heading = document.createElement("h3");
  heading.textContent = title;
  section.append(heading);
  if (!Array.isArray(values) || values.length === 0) {
    const empty = document.createElement("p");
    empty.textContent = emptyLabel;
    section.append(empty);
  } else {
    const list = document.createElement("ul");
    list.className = `result-list${asLinks ? " result-links" : ""}`;
    values.forEach(value => {
      const item = document.createElement("li");
      item.textContent = value;
      list.append(item);
    });
    section.append(list);
  }
  container.append(section);
}

function renderPrediction(container, result, failureStatus = 0) {
  container.replaceChildren();
  const heading = document.createElement("h2");
  heading.textContent = "Analysis result";
  container.append(heading);
  if (result.error || !["SPAM", "HAM"].includes(result.classification)) {
    const error = document.createElement("div");
    error.className = "result-error";
    error.setAttribute("role", "alert");
    error.textContent = failureStatus === 503
      ? `Model unavailable: ${result.error || "The prediction service is not ready."}`
      : (result.error || "The server returned an invalid prediction.");
    container.append(error);
    return;
  }

  const spam = result.classification === "SPAM";
  const banner = document.createElement("div");
  banner.className = `result-banner ${spam ? "is-spam" : "is-ham"}`;
  const summary = document.createElement("div");
  const label = document.createElement("strong");
  label.textContent = spam ? "Spam prediction" : "Ham prediction";
  const description = document.createElement("p");
  description.textContent = spam
    ? "The model identified patterns commonly associated with spam."
    : "The model classified this message as ham; that does not guarantee it is safe.";
  summary.append(label, description);
  const badge = document.createElement("span");
  badge.className = `badge ${spam ? "badge-spam" : "badge-ham"}`;
  badge.textContent = result.classification;
  banner.append(summary, badge);
  container.append(banner);

  const explanation = document.createElement("p");
  explanation.className = "result-explanation";
  explanation.textContent = result.explanation || "No explanation is available for this prediction.";
  container.append(explanation);
  appendResultSection(container, "Influential terms", result.important_words, "No influential terms were identified.");
  appendResultSection(container, "Suspicious patterns", result.suspicious_patterns, "No listed language patterns were detected.");
  appendResultSection(container, "URLs found in the text", result.urls, "No URLs were detected. Links are not visited.");
  if (Array.isArray(result.url_indicators) && result.url_indicators.length) {
    appendResultSection(container, "URL indicators", result.url_indicators, "No URL indicators were detected.");
  }
  if (result.sender_domain) {
    appendResultSection(container, "Sender domain", [result.sender_domain], "Not available.");
  }
  const advisory = document.createElement("p");
  advisory.className = "result-advisory";
  advisory.textContent = "Predictions are advisory. Review the original message and use your own judgment.";
  container.append(advisory);
  const meta = document.createElement("div");
  meta.className = "result-meta";
  const version = document.createElement("span");
  version.textContent = `Model: ${result.model_version || "Not available"}`;
  const timestamp = document.createElement("time");
  timestamp.dateTime = new Date().toISOString();
  timestamp.textContent = new Date(timestamp.dateTime).toLocaleString();
  meta.append(version, timestamp);
  container.append(meta);
}

const resultPanel = document.getElementById("prediction-result");
async function submitAnalysis(form, endpoint, payloadFactory, buttonLabel) {
  const button = form.querySelector('button[type="submit"]');
  const originalLabel = button.textContent;
  button.disabled = true;
  button.textContent = "Analyzing…";
  if (resultPanel) {
    resultPanel.setAttribute("aria-busy", "true");
    const loading = document.createElement("p");
    loading.className = "progress-note";
    loading.textContent = "Analyzing your message…";
    resultPanel.replaceChildren(loading);
  }
  try {
    const options = payloadFactory();
    const result = await apiRequest(endpoint, options);
    if (resultPanel) renderPrediction(resultPanel, result);
  } catch (error) {
    if (resultPanel) renderPrediction(resultPanel, { error: error.message }, error.status || 0);
  } finally {
    button.disabled = false;
    button.textContent = buttonLabel || originalLabel;
    if (resultPanel) resultPanel.removeAttribute("aria-busy");
  }
}

const messageForm = document.getElementById("message-form");
messageForm?.addEventListener("submit", event => {
  event.preventDefault();
  const message = messageForm.elements.message.value.trim();
  submitAnalysis(messageForm, "/api/predict", () => ({
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      save_content: Boolean(messageForm.elements.save_content?.checked),
    }),
  }), "Analyze message");
});

const emailForm = document.getElementById("email-form");
emailForm?.addEventListener("submit", event => {
  event.preventDefault();
  submitAnalysis(emailForm, "/api/predict/email", () => ({
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      sender: emailForm.elements.sender.value.trim(),
      subject: emailForm.elements.subject.value.trim(),
      body: emailForm.elements.body.value.trim(),
      save_content: Boolean(emailForm.elements.save_content?.checked),
    }),
  }), "Analyze email");
});

const emlForm = document.getElementById("eml-form");
if (emlForm) {
  const fileInput = document.getElementById("eml-file");
  const dropZone = document.getElementById("eml-drop-zone");
  const fileSelection = document.getElementById("eml-file-selection");
  const fileName = document.getElementById("eml-file-name");
  const removeFile = document.getElementById("remove-eml-file");
  const setEmlFile = file => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".eml")) {
      showToast("Choose an .eml file.", "error");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      showToast("The .eml file must be 5 MB or smaller.", "error");
      return;
    }
    if (fileInput.files[0] !== file) {
      const transfer = new DataTransfer();
      transfer.items.add(file);
      fileInput.files = transfer.files;
    }
    fileName.textContent = `${file.name} · ${(file.size / 1024).toFixed(1)} KB`;
    fileSelection.hidden = false;
  };
  fileInput.addEventListener("change", () => setEmlFile(fileInput.files[0]));
  removeFile.addEventListener("click", () => {
    fileInput.value = "";
    fileSelection.hidden = true;
    fileName.textContent = "";
  });
  ["dragenter", "dragover"].forEach(eventName => dropZone.addEventListener(eventName, event => {
    event.preventDefault();
    dropZone.classList.add("is-dragging");
  }));
  ["dragleave", "drop"].forEach(eventName => dropZone.addEventListener(eventName, event => {
    event.preventDefault();
    dropZone.classList.remove("is-dragging");
  }));
  dropZone.addEventListener("drop", event => setEmlFile(event.dataTransfer.files[0]));
  emlForm.addEventListener("submit", event => {
    event.preventDefault();
    if (!fileInput.files.length) {
      showToast("Choose an .eml file to analyze.", "error");
      fileInput.focus();
      return;
    }
    submitAnalysis(emlForm, "/api/predict/eml", () => ({
      method: "POST",
      body: new FormData(emlForm),
    }), "Analyze .eml");
  });
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];
    if (quoted) {
      if (character === '"' && text[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (character === '"') {
        quoted = false;
      } else {
        cell += character;
      }
    } else if (character === '"' && cell.length === 0) {
      quoted = true;
    } else if (character === ",") {
      row.push(cell);
      cell = "";
    } else if (character === "\n" || character === "\r") {
      if (character === "\r" && text[index + 1] === "\n") index += 1;
      row.push(cell);
      if (row.some(value => value.trim())) rows.push(row);
      row = [];
      cell = "";
    } else {
      cell += character;
    }
  }
  if (quoted) throw new Error("The CSV contains an unclosed quoted field.");
  row.push(cell);
  if (row.some(value => value.trim())) rows.push(row);
  return rows;
}

const bulkForm = document.getElementById("bulk-form");
if (bulkForm) {
  const fileInput = document.getElementById("bulk-file");
  const previewButton = document.getElementById("preview-bulk");
  const preview = document.getElementById("bulk-preview");
  const columnSelect = document.getElementById("message-column");
  const processButton = document.getElementById("process-bulk");
  const bulkError = document.getElementById("bulk-error");
  const statusNode = document.getElementById("bulk-status");
  const resultError = document.getElementById("bulk-result-error");
  const resultsSection = document.getElementById("bulk-results");
  let parsedRecords = [];
  let lastCsv = "";
  let resultRows = [];
  let currentPage = 1;
  const rowsPerPage = 25;

  const setStep = activeStep => {
    document.querySelectorAll("[data-bulk-step]").forEach(item => {
      const step = Number(item.dataset.bulkStep);
      item.classList.toggle("is-active", step === activeStep);
      item.classList.toggle("is-complete", step < activeStep);
    });
  };
  const showBulkError = message => {
    bulkError.textContent = message;
    bulkError.hidden = false;
  };
  const clearBulkError = () => {
    bulkError.hidden = true;
    bulkError.textContent = "";
  };

  fileInput.addEventListener("change", () => {
    clearBulkError();
    preview.hidden = true;
    previewButton.disabled = !fileInput.files.length;
    resultsSection.hidden = true;
    resultError.hidden = true;
    statusNode.textContent = "";
    resultRows = [];
    lastCsv = "";
    document.getElementById("bulk-summary").replaceChildren();
    resultsSection.querySelectorAll(".bulk-error-list").forEach(item => item.remove());
    setStep(1);
  });

  previewButton.addEventListener("click", async () => {
    clearBulkError();
    const file = fileInput.files[0];
    if (!file) {
      showBulkError("Choose a CSV file first.");
      return;
    }
    if (!file.name.toLowerCase().endsWith(".csv")) {
      showBulkError("Choose a file with a .csv extension.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      showBulkError("The CSV must be 5 MB or smaller.");
      return;
    }
    previewButton.disabled = true;
    previewButton.textContent = "Reading file…";
    try {
      const decoder = new TextDecoder("utf-8", { fatal: true });
      const text = decoder.decode(await file.arrayBuffer()).replace(/^\uFEFF/, "");
      const rows = parseCsv(text);
      if (rows.length < 2) throw new Error("The CSV needs a header row and at least one message row.");
      const headers = rows[0].map(value => value.trim());
      if (headers.some(value => !value)) throw new Error("Every CSV column needs a header.");
      const normalized = headers.map(value => value.toLocaleLowerCase());
      if (new Set(normalized).size !== normalized.length) throw new Error("CSV headers must be unique so a message column can be mapped safely.");
      parsedRecords = rows.slice(1).map(values => headers.map((_, index) => values[index] || ""));
      if (!parsedRecords.some(record => record.some(value => value.trim()))) {
        throw new Error("The CSV contains no message rows.");
      }
      columnSelect.replaceChildren();
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = "Select a column";
      columnSelect.append(placeholder);
      headers.forEach(header => {
        const option = document.createElement("option");
        option.value = header;
        option.textContent = header;
        columnSelect.append(option);
      });
      const messageIndex = normalized.indexOf("message");
      if (messageIndex >= 0) columnSelect.value = headers[messageIndex];
      processButton.disabled = !columnSelect.value;
      const metadata = document.getElementById("bulk-file-meta");
      metadata.textContent = `${file.name} · ${(file.size / 1024).toFixed(1)} KB`;
      document.getElementById("bulk-row-count").textContent = `${parsedRecords.length.toLocaleString()} rows`;

      const previewHead = document.getElementById("bulk-preview-head");
      const previewBody = document.getElementById("bulk-preview-body");
      previewHead.replaceChildren();
      previewBody.replaceChildren();
      const headRow = document.createElement("tr");
      headers.slice(0, 5).forEach(header => {
        const cell = document.createElement("th");
        cell.scope = "col";
        cell.textContent = header;
        headRow.append(cell);
      });
      previewHead.append(headRow);
      parsedRecords.slice(0, 5).forEach(record => {
        const dataRow = document.createElement("tr");
        record.slice(0, 5).forEach(value => {
          const cell = document.createElement("td");
          cell.textContent = value;
          dataRow.append(cell);
        });
        previewBody.append(dataRow);
      });
      preview.hidden = false;
      setStep(2);
      statusNode.textContent = messageIndex >= 0
        ? "The message column was detected. Confirm the preview before processing."
        : "Select the column that contains message text before processing.";
    } catch (error) {
      showBulkError(error instanceof TypeError ? "The CSV must use UTF-8 encoding." : error.message);
    } finally {
      previewButton.disabled = false;
      previewButton.textContent = "Preview CSV";
    }
  });

  columnSelect.addEventListener("change", () => {
    processButton.disabled = !columnSelect.value;
  });
  document.getElementById("clear-bulk").addEventListener("click", () => {
    fileInput.value = "";
    preview.hidden = true;
    parsedRecords = [];
    previewButton.disabled = true;
    processButton.disabled = true;
    statusNode.textContent = "";
    resultsSection.hidden = true;
    resultError.hidden = true;
    resultRows = [];
    lastCsv = "";
    document.getElementById("bulk-summary").replaceChildren();
    resultsSection.querySelectorAll(".bulk-error-list").forEach(item => item.remove());
    setStep(1);
  });

  function renderBulkRows() {
    const query = document.getElementById("bulk-search").value.trim().toLocaleLowerCase();
    const classification = document.getElementById("bulk-filter").value;
    const filteredRows = resultRows.filter(row =>
      (!classification || row.classification === classification)
      && (!query || row.message.toLocaleLowerCase().includes(query)),
    );
    const pageCount = Math.max(1, Math.ceil(filteredRows.length / rowsPerPage));
    currentPage = Math.min(currentPage, pageCount);
    const first = (currentPage - 1) * rowsPerPage;
    const visibleRows = filteredRows.slice(first, first + rowsPerPage);
    const body = document.getElementById("bulk-results-body");
    body.replaceChildren();
    visibleRows.forEach(row => {
      const tableRow = document.createElement("tr");
      const rowNumber = document.createElement("td");
      rowNumber.textContent = row.row;
      const message = document.createElement("td");
      message.className = "cell-message";
      message.textContent = row.message;
      const classificationCell = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = `badge ${row.classification === "SPAM" ? "badge-spam" : "badge-ham"}`;
      badge.textContent = row.classification;
      classificationCell.append(badge);
      const version = document.createElement("td");
      version.textContent = row.model_version;
      tableRow.append(rowNumber, message, classificationCell, version);
      body.append(tableRow);
    });
    if (!visibleRows.length) {
      const row = document.createElement("tr");
      const cell = document.createElement("td");
      cell.colSpan = 4;
      cell.className = "muted";
      cell.textContent = "No matching records.";
      row.append(cell);
      body.append(row);
    }
    document.getElementById("bulk-result-count").textContent =
      `Showing ${visibleRows.length} of ${filteredRows.length.toLocaleString()} matching records.`;
    document.getElementById("bulk-page").textContent = `Page ${currentPage} of ${pageCount}`;
    document.getElementById("bulk-prev").disabled = currentPage <= 1;
    document.getElementById("bulk-next").disabled = currentPage >= pageCount;
  }

  document.getElementById("bulk-search").addEventListener("input", () => {
    currentPage = 1;
    renderBulkRows();
  });
  document.getElementById("bulk-filter").addEventListener("change", () => {
    currentPage = 1;
    renderBulkRows();
  });
  document.getElementById("bulk-prev").addEventListener("click", () => {
    currentPage -= 1;
    renderBulkRows();
  });
  document.getElementById("bulk-next").addEventListener("click", () => {
    currentPage += 1;
    renderBulkRows();
  });
  document.getElementById("download-bulk").addEventListener("click", () => {
    if (!lastCsv) {
      showToast("There is no processed CSV to download.", "error");
      return;
    }
    const url = URL.createObjectURL(new Blob([lastCsv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "mailguard-predictions.csv";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  bulkForm.addEventListener("submit", async event => {
    event.preventDefault();
    clearBulkError();
    resultError.hidden = true;
    if (!fileInput.files.length || !columnSelect.value) {
      showBulkError("Choose a CSV file, preview it, and select the message column before processing.");
      return;
    }
    const submitButton = processButton;
    submitButton.disabled = true;
    submitButton.textContent = "Analyzing…";
    statusNode.textContent = "Processing the selected message column. This may take a moment.";
    resultsSection.querySelectorAll(".bulk-error-list").forEach(item => item.remove());
    try {
      const response = await apiRequest("/api/predict/bulk", {
        method: "POST",
        body: new FormData(bulkForm),
      });
      const summary = response.summary;
      resultRows = Array.isArray(response.results) ? response.results : [];
      lastCsv = response.csv || "";
      const summaryContainer = document.getElementById("bulk-summary");
      summaryContainer.replaceChildren();
      [
        ["Total rows", summary.total_records],
        ["Processed", summary.processed],
        ["Spam", summary.spam],
        ["Ham", summary.ham],
        ["Failed", summary.failed],
      ].forEach(([label, value]) => {
        const card = document.createElement("article");
        card.className = "stat-card";
        const name = document.createElement("span");
        name.className = "stat-label";
        name.textContent = label;
        const amount = document.createElement("strong");
        amount.textContent = Number(value || 0).toLocaleString();
        card.append(name, amount);
        summaryContainer.append(card);
      });
      if (Array.isArray(summary.errors) && summary.errors.length) {
        const errors = document.createElement("ul");
        errors.className = "bulk-error-list";
        summary.errors.slice(0, 20).forEach(item => {
          const error = document.createElement("li");
          error.textContent = `Row ${item.row}: ${item.error}`;
          errors.append(error);
        });
        if (summary.errors.length > 20) {
          const remaining = document.createElement("li");
          remaining.textContent = `${summary.errors.length - 20} additional rows failed.`;
          errors.append(remaining);
        }
        resultsSection.prepend(errors);
      }
      resultsSection.hidden = false;
      setStep(3);
      statusNode.textContent = `Finished: ${summary.processed} processed, ${summary.failed} failed.`;
      currentPage = 1;
      renderBulkRows();
    } catch (error) {
      resultError.textContent = error.message;
      resultError.hidden = false;
      statusNode.textContent = "The CSV could not be processed.";
    } finally {
      submitButton.disabled = !columnSelect.value;
      submitButton.textContent = "Analyze CSV";
    }
  });
}

function setCanvasFallback(canvas, message) {
  const note = document.createElement("p");
  note.className = "field-hint";
  note.textContent = message;
  canvas.replaceWith(note);
}

function chartColors() {
  const style = getComputedStyle(document.documentElement);
  return {
    danger: style.getPropertyValue("--danger").trim(),
    success: style.getPropertyValue("--success").trim(),
    blue: style.getPropertyValue("--blue-600").trim(),
    muted: style.getPropertyValue("--muted").trim(),
    line: style.getPropertyValue("--line").trim(),
  };
}

function animateMetric(id, value, suffix = "") {
  const node = document.getElementById(id);
  if (!node) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    node.textContent = `${value.toLocaleString()}${suffix}`;
    return;
  }
  const duration = 260;
  const start = performance.now();
  const decimalValue = typeof value === "number" ? value : 0;
  const animate = now => {
    const progress = Math.min((now - start) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    node.textContent = `${(decimalValue * eased).toLocaleString(undefined, {
      maximumFractionDigits: suffix ? 1 : 0,
    })}${suffix}`;
    if (progress < 1) requestAnimationFrame(animate);
  };
  requestAnimationFrame(animate);
}

function loadDashboard() {
  const totalNode = document.getElementById("total-stat");
  if (!totalNode) return;
  const dateNode = document.getElementById("dashboard-date");
  if (dateNode) dateNode.textContent = new Date().toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });

  const errorNode = document.getElementById("dashboard-error");
  Promise.all([
    apiRequest("/api/dashboard/summary"),
    apiRequest("/api/dashboard/trends"),
  ]).then(([summary, trendData]) => {
    animateMetric("total-stat", summary.total);
    animateMetric("spam-stat", summary.spam);
    animateMetric("ham-stat", summary.ham);
    animateMetric("spam-percent", summary.spam_percentage, "%");
    const empty = document.getElementById("dashboard-empty");
    const data = document.getElementById("dashboard-data");
    empty.hidden = summary.total !== 0;
    data.hidden = summary.total === 0;
    errorNode.hidden = true;

    const activity = document.getElementById("recent-activity");
    activity.replaceChildren();
    summary.recent.forEach(record => {
      const item = document.createElement("div");
      item.className = "activity-item";
      const time = document.createElement("time");
      time.dateTime = record.created_at;
      time.textContent = new Date(record.created_at).toLocaleString();
      const type = document.createElement("span");
      type.className = "activity-type";
      type.textContent = record.message_type.toUpperCase();
      const badge = document.createElement("span");
      badge.className = `badge ${record.classification === "SPAM" ? "badge-spam" : "badge-ham"}`;
      badge.textContent = record.classification;
      item.append(time, type, badge);
      activity.append(item);
    });
    if (summary.recent.length === 0 && summary.total > 0) {
      activity.textContent = "No recent activity is available.";
    }
    if (summary.total > 0) renderDashboardCharts(summary, trendData);
  }).catch(error => {
    errorNode.textContent = `Dashboard data could not be loaded: ${error.message}`;
    errorNode.hidden = false;
    document.getElementById("dashboard-data").hidden = true;
  });
}

function renderDashboardCharts(summary, trendData) {
  const colors = chartColors();
  const trend = document.getElementById("trend-chart");
  const distribution = document.getElementById("distribution-chart");
  if (!window.Chart) {
    setCanvasFallback(trend, "Daily trend data is available, but the chart library could not be loaded.");
    setCanvasFallback(distribution, `Saved records: ${summary.spam} spam and ${summary.ham} ham. The chart library is unavailable.`);
    return;
  }
  new Chart(distribution, {
    type: "doughnut",
    data: {
      labels: ["Spam", "Ham"],
      datasets: [{
        data: [summary.spam, summary.ham],
        backgroundColor: [colors.danger, colors.success],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "72%",
      animation: { duration: 260, easing: "easeOutQuart" },
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: colors.muted, usePointStyle: true, boxWidth: 8, padding: 14 },
        },
      },
    },
  });

  const trendMap = new Map(trendData.trends.map(item => [item.date, item]));
  const dates = [];
  for (let offset = 29; offset >= 0; offset -= 1) {
    const date = new Date();
    date.setUTCHours(0, 0, 0, 0);
    date.setUTCDate(date.getUTCDate() - offset);
    dates.push(date.toISOString().slice(0, 10));
  }
  new Chart(trend, {
    type: "line",
    data: {
      labels: dates.map(value => new Date(`${value}T00:00:00Z`).toLocaleDateString(undefined, { month: "short", day: "numeric" })),
      datasets: [
        { label: "Spam", data: dates.map(date => trendMap.get(date)?.spam || 0), borderColor: colors.danger, backgroundColor: "transparent", tension: .25, pointRadius: 2 },
        { label: "Ham", data: dates.map(date => trendMap.get(date)?.ham || 0), borderColor: colors.success, backgroundColor: "transparent", tension: .25, pointRadius: 2 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 260, easing: "easeOutQuart" },
      plugins: { legend: { position: "bottom", labels: { color: colors.muted, usePointStyle: true } } },
      scales: {
        x: { grid: { display: false }, ticks: { color: colors.muted, maxTicksLimit: 7 } },
        y: { beginAtZero: true, ticks: { precision: 0, color: colors.muted }, grid: { color: colors.line } },
      },
    },
  });
}
loadDashboard();

document.querySelectorAll(".delete-history").forEach(button => {
  button.addEventListener("click", async () => {
    const row = button.closest("[data-history-id]");
    const recordId = row?.dataset.historyId;
    if (!recordId || !/^\d+$/.test(recordId)) {
      showToast("This history record could not be identified.", "error");
      return;
    }
    if (!window.confirm("Delete this prediction record?")) return;
    button.disabled = true;
    try {
      await apiRequest(`/api/history/${recordId}`, { method: "DELETE" });
      document.querySelectorAll(`[data-history-id="${recordId}"]`).forEach(item => item.remove());
      showToast("Prediction record deleted.");
      if (!document.querySelector("[data-history-id]")) window.location.reload();
    } catch (error) {
      button.disabled = false;
      showToast(error.message, "error");
    }
  });
});

const clearHistory = document.getElementById("clear-history");
clearHistory?.addEventListener("click", async () => {
  if (!window.confirm("Clear all of your prediction history? This cannot be undone.")) return;
  clearHistory.disabled = true;
  try {
    await apiRequest("/api/history", { method: "DELETE" });
    showToast("Prediction history cleared.");
    window.location.reload();
  } catch (error) {
    clearHistory.disabled = false;
    showToast(error.message, "error");
  }
});

function drawInsightsCharts() {
  const chartElements = document.querySelectorAll(".insights-chart canvas");
  if (!chartElements.length) return;
  if (!window.Chart) {
    chartElements.forEach(canvas => setCanvasFallback(canvas, "The chart library could not be loaded. Numeric metrics remain available on this page."));
    return;
  }
  const colors = chartColors();
  const modelCanvas = document.getElementById("model-chart");
  if (modelCanvas) {
    try {
      const comparison = JSON.parse(modelCanvas.dataset.comparison);
      const names = Object.keys(comparison);
      if (!names.length) throw new Error("No model comparison data is available.");
      new Chart(modelCanvas, {
        type: "bar",
        data: {
          labels: names,
          datasets: [
            { label: "Precision", data: names.map(name => comparison[name].precision), backgroundColor: colors.blue },
            { label: "Recall", data: names.map(name => comparison[name].recall), backgroundColor: colors.success },
            { label: "F1 score", data: names.map(name => comparison[name].f1 ?? comparison[name]["f1-score"]), backgroundColor: colors.warning },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, max: 1, ticks: { color: colors.muted }, grid: { color: colors.line } }, x: { ticks: { color: colors.muted }, grid: { display: false } } }, plugins: { legend: { labels: { color: colors.muted } } } },
      });
    } catch (error) {
      setCanvasFallback(modelCanvas, error.message);
    }
  }

  const datasetCanvas = document.getElementById("dataset-chart");
  if (datasetCanvas) {
    try {
      const distribution = JSON.parse(datasetCanvas.dataset.distribution);
      new Chart(datasetCanvas, {
        type: "doughnut",
        data: { labels: Object.keys(distribution), datasets: [{ data: Object.values(distribution), backgroundColor: [colors.success, colors.danger], borderWidth: 0 }] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { color: colors.muted, usePointStyle: true } } } },
      });
    } catch (error) {
      setCanvasFallback(datasetCanvas, `Dataset chart could not be drawn: ${error.message}`);
    }
  }

  const featureCanvas = document.getElementById("feature-chart");
  if (featureCanvas) {
    try {
      const features = JSON.parse(featureCanvas.dataset.features);
      if (!Array.isArray(features) || !features.length) throw new Error("No feature data is available.");
      new Chart(featureCanvas, {
        type: "bar",
        data: { labels: features.map(item => item.feature), datasets: [{ label: "Spam association", data: features.map(item => item.score), backgroundColor: colors.blue }] },
        options: { indexAxis: "y", responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { color: colors.muted }, grid: { color: colors.line } }, y: { ticks: { color: colors.muted }, grid: { display: false } } } },
      });
    } catch (error) {
      setCanvasFallback(featureCanvas, error.message);
    }
  }
}
drawInsightsCharts();
