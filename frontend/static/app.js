const form = document.querySelector("#transform-form");
const pipelineItems = Array.from(document.querySelectorAll(".stage"));
const runState = document.querySelector("#run-state");
const messages = document.querySelector("#messages");
const results = document.querySelector("#results");
let latestRawJson = "";

document.querySelectorAll(".drop-zone input").forEach((input) => {
  input.addEventListener("change", () => updateFileName(input));
});

document.querySelectorAll(".drop-zone").forEach((zone) => {
  zone.addEventListener("dragover", (event) => {
    event.preventDefault();
    zone.classList.add("drag-over");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("drag-over"));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("drag-over");
    const input = zone.querySelector("input");
    if (event.dataTransfer.files.length) {
      input.files = event.dataTransfer.files;
      updateFileName(input);
    }
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  resetResults();
  const formData = new FormData(form);
  const animation = animatePipeline();

  try {
    const response = await fetch("/api/transform", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();
    await animation;
    applyStagePayload(payload.stages || []);
    renderMessages(payload);
    if (payload.ok) {
      renderResults(payload);
      runState.textContent = "Completed";
      runState.className = "status-pill completed";
    } else {
      runState.textContent = "Needs Attention";
      runState.className = "status-pill warning";
    }
  } catch (error) {
    await animation;
    runState.textContent = "Needs Attention";
    runState.className = "status-pill warning";
    messages.hidden = false;
    messages.textContent = "The request could not be completed. Check that the server is running and try again.";
  }
});

document.querySelector("#copy-json").addEventListener("click", async () => {
  await navigator.clipboard.writeText(latestRawJson);
});

document.querySelector("#download-json").addEventListener("click", () => {
  const blob = new Blob([latestRawJson], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "canonical-candidate.json";
  link.click();
  URL.revokeObjectURL(url);
});

function updateFileName(input) {
  const label = document.querySelector(`[data-file-name="${input.name}"]`);
  label.textContent = input.files.length ? input.files[0].name : label.textContent;
}

function resetResults() {
  results.hidden = true;
  messages.hidden = true;
  messages.innerHTML = "";
  runState.textContent = "Running";
  runState.className = "status-pill running";
  pipelineItems.forEach((item) => {
    item.className = "stage waiting";
    item.querySelector("small").textContent = "Waiting";
  });
}

async function animatePipeline() {
  for (const item of pipelineItems) {
    item.className = "stage running";
    item.querySelector("small").textContent = "Running";
    await sleep(160);
    item.className = "stage completed";
    item.querySelector("small").textContent = "Completed";
  }
}

function applyStagePayload(stages) {
  stages.forEach((stage, index) => {
    const item = pipelineItems[index];
    if (!item) return;
    item.className = `stage ${stage.status}`;
    item.querySelector("small").textContent = stage.note || titleCase(stage.status);
  });
}

function renderMessages(payload) {
  const lines = [];
  if (payload.message) lines.push(payload.message);
  (payload.warnings || []).forEach((warning) => lines.push(warning));
  (payload.progress || []).forEach((progress) => lines.push(progress));
  if (!lines.length) return;
  messages.hidden = false;
  messages.innerHTML = lines.map((line) => `<div>${escapeHtml(line)}</div>`).join("");
}

function renderResults(payload) {
  const candidate = payload.candidate;
  results.hidden = false;
  latestRawJson = payload.rawJson;

  setText("#candidate-name", candidate.full_name || "Unknown Candidate");
  setText("#candidate-headline", candidate.headline || "No headline available");
  setText("#candidate-location", candidate.location || "null");
  setText("#candidate-years", candidate.years_experience ?? "null");
  setText("#candidate-confidence", `${payload.confidence.overallPercent}%`);
  setText("#overall-score", `${payload.confidence.overallPercent}%`);
  document.querySelector("#score-ring").style.setProperty("--score", payload.confidence.overallPercent);

  renderConfidence(payload.confidence.fields || []);
  renderContact(candidate);
  renderSkills(candidate.skills || []);
  renderMergeRows(payload.mergeRows || []);
  renderTimeline("#experience-list", candidate.experience || [], "No experience found");
  renderTimeline("#education-list", candidate.education || [], "No education found");
  renderProvenance(payload.provenanceRows || []);
  renderValidation(payload.validation || []);
  renderProjection(payload.projection || {});
  document.querySelector("#raw-json").textContent = payload.rawJson;
}

function renderConfidence(rows) {
  const container = document.querySelector("#field-confidence");
  container.innerHTML = rows
    .map(
      (row) => `
        <div class="confidence-row">
          <span>${escapeHtml(row.field)}</span>
          <div class="bar"><span style="width:${row.percent}%"></span></div>
          <strong>${row.percent}%</strong>
        </div>
      `,
    )
    .join("");
}

function renderContact(candidate) {
  const rows = [
    ["Emails", (candidate.emails || []).join(", ") || "null"],
    ["Phones", (candidate.phones || []).join(", ") || "null"],
    ["Links", (candidate.links || []).join(", ") || "null"],
  ];
  document.querySelector("#contact-list").innerHTML = rows
    .map((row) => `<div class="notice"><strong>${row[0]}</strong><br>${escapeHtml(row[1])}</div>`)
    .join("");
}

function renderSkills(skills) {
  document.querySelector("#skills-list").innerHTML = skills.length
    ? skills.map((skill) => `<span class="badge">${escapeHtml(skill)}</span>`).join("")
    : '<span class="badge">No skills found</span>';
}

function renderMergeRows(rows) {
  document.querySelector("#merge-table").innerHTML = rows
    .map(
      (row) => `
        <tr>
          <td><strong>${escapeHtml(row.field)}</strong></td>
          <td>${escapeHtml(row.recruiter)}</td>
          <td>${escapeHtml(row.resume)}</td>
          <td>${escapeHtml(row.final)}</td>
          <td><span class="method-badge ${badgeClass(row.badge)}">${escapeHtml(row.badge)}</span></td>
        </tr>
      `,
    )
    .join("");
}

function renderTimeline(selector, rows, emptyText) {
  const container = document.querySelector(selector);
  if (!rows.length) {
    container.innerHTML = `<div class="notice">${emptyText}</div>`;
    return;
  }
  container.innerHTML = rows
    .map((row) => {
      const title = row.title || row.degree || row.institution || "Entry";
      const subtitle = row.company || row.institution || row.field || "";
      const dates = [row.start_date, row.end_date || row.graduation_date].filter(Boolean).join(" - ");
      const description = row.description || "";
      return `
        <div class="timeline-item">
          <strong>${escapeHtml(title)}</strong>
          <span class="muted">${escapeHtml(subtitle || dates || "Details unavailable")}</span>
          ${dates && subtitle ? `<p class="muted">${escapeHtml(dates)}</p>` : ""}
          ${description ? `<p>${escapeHtml(description)}</p>` : ""}
        </div>
      `;
    })
    .join("");
}

function renderProvenance(rows) {
  document.querySelector("#provenance-table").innerHTML = rows
    .map(
      (row) => `
        <tr>
          <td>${escapeHtml(row.field)}</td>
          <td>${escapeHtml(row.source)}</td>
          <td><span class="method-badge ${badgeClass(row.method)}">${escapeHtml(row.method)}</span></td>
          <td>${row.confidencePercent}%</td>
        </tr>
      `,
    )
    .join("");
}

function renderValidation(rows) {
  document.querySelector("#validation-list").innerHTML = rows
    .map((row) => `<div class="notice ${row.level}">${escapeHtml(row.message)}</div>`)
    .join("");
}

function renderProjection(projection) {
  const rows = [
    ["Projection Applied", projection.applied ? "Yes" : "No"],
    ["Included Fields", (projection.includedFields || []).join(", ") || "Default schema"],
    ["Renamed Fields", (projection.renamedFields || []).join(", ") || "None"],
    ["Omitted Fields", (projection.omittedFields || []).join(", ") || "None"],
    ["Missing Policy", projection.missingPolicy || "null"],
    ["Confidence Included", projection.includeConfidence ? "Yes" : "No"],
    ["Provenance Included", projection.includeProvenance ? "Yes" : "No"],
  ];
  document.querySelector("#projection-info").innerHTML = rows
    .map((row) => `<div class="notice"><strong>${row[0]}</strong><br>${escapeHtml(row[1])}</div>`)
    .join("");
}

function badgeClass(value) {
  const normalized = String(value).toLowerCase();
  if (normalized.includes("regex")) return "regex";
  if (normalized.includes("normalized")) return "normalized";
  if (normalized.includes("merged")) return "merged";
  return "direct";
}

function setText(selector, value) {
  document.querySelector(selector).textContent = value;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function titleCase(value) {
  return String(value).slice(0, 1).toUpperCase() + String(value).slice(1);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
