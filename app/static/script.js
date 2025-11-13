const API_BASE = window.location.origin + "/api/v1";

const uploadForm = document.getElementById("uploadForm");
const evaluateForm = document.getElementById("evaluateForm");
const uploadResult = document.getElementById("uploadResult");
const statusBox = document.getElementById("statusBox");
const statusText = document.getElementById("statusText");
const resultBox = document.getElementById("resultBox");

const uploadBtn = document.getElementById("uploadBtn");
const cvInput = document.getElementById("cv");
const reportInput = document.getElementById("report");
const cvDropZone = document.getElementById("cvDropZone");
const reportDropZone = document.getElementById("reportDropZone");
const cvFilename = document.getElementById("cvFilename");
const reportFilename = document.getElementById("reportFilename");
const cvSelectBtn = document.getElementById("cvSelectBtn");
const reportSelectBtn = document.getElementById("reportSelectBtn");
const evaluateBtnEl = document.getElementById("evaluateBtn");

let cv_id = null;
let report_id = null;
let job_id = null;
let isUploading = false;

async function uploadFiles() {
  if (isUploading) return;
  if (!cvInput.files[0] || !reportInput.files[0]) return;

  try {
    toggleSpinner("uploadSpinner", true);
    isUploading = true;
    uploadBtn.disabled = true;
    uploadBtn.classList.add("opacity-60", "cursor-not-allowed");

    const uploadText = document.getElementById("uploadBtnText");
    if (uploadText) uploadText.textContent = "Uploading...";
    uploadBtn.setAttribute("aria-busy", "true");

    uploadResult.classList.remove("hidden");
    uploadResult.textContent = "Uploading...";

    const formData = new FormData();
    formData.append("cv", cvInput.files[0]);
    formData.append("report", reportInput.files[0]);

    const res = await fetch(`${API_BASE}/upload`, {
      method: "POST",
      body: formData,
    });
    const data = await res.json();

    if (data.cv_id && data.report_id) {
      cv_id = data.cv_id;
      report_id = data.report_id;
      uploadResult.textContent = `Uploaded successfully!`;
      evaluateForm.classList.remove("hidden");

      if (evaluateBtnEl) {
        evaluateBtnEl.disabled = false;
        evaluateBtnEl.classList.remove("opacity-60", "cursor-not-allowed");
      }

      if (cvInput.files[0]) {
        cvDropZone.classList.remove(
          "border-blue-300",
          "border-blue-500",
          "shadow-sm"
        );
        cvDropZone.classList.add(
          "border-green-500",
          "bg-blue-50",
          "text-green-800"
        );
        cvFilename.textContent = `${cvInput.files[0].name} — Uploaded ✓`;
      }
      if (reportInput.files[0]) {
        reportDropZone.classList.remove(
          "border-blue-300",
          "border-blue-500",
          "shadow-sm"
        );
        reportDropZone.classList.add(
          "border-green-500",
          "bg-blue-50",
          "text-green-800"
        );
        reportFilename.textContent = `${reportInput.files[0].name} — Uploaded ✓`;
      }
    } else {
      uploadResult.textContent = "Upload failed.";
    }
  } catch (err) {
    uploadResult.textContent = `Upload error: ${err.message}`;
  } finally {
    isUploading = false;
    uploadBtn.disabled = false;
    uploadBtn.classList.remove("opacity-60", "cursor-not-allowed");
    toggleSpinner("uploadSpinner", false);
    const uploadText = document.getElementById("uploadBtnText");
    if (uploadText) uploadText.textContent = "Upload Files";
    uploadBtn.setAttribute("aria-busy", "false");
  }
}

uploadForm.addEventListener("submit", (e) => {
  e.preventDefault();
  uploadFiles();
});

evaluateForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const jobTitle = document.getElementById("jobTitle").value;
  statusBox.classList.remove("hidden");
  statusText.textContent = "Evaluating... please wait";

  toggleSpinner("evaluateSpinner", true);

  if (evaluateBtnEl) {
    evaluateBtnEl.disabled = true;
    evaluateBtnEl.classList.add("opacity-60", "cursor-not-allowed");
    evaluateBtnEl.setAttribute("aria-busy", "true");
    const evalText = document.getElementById("evaluateBtnText");
    if (evalText) evalText.textContent = "Evaluating...";
  }

  uploadBtn.disabled = true;
  uploadBtn.classList.add("opacity-60", "cursor-not-allowed");
  cvInput.disabled = true;
  reportInput.disabled = true;
  cvDropZone.classList.add("opacity-60", "pointer-events-none");
  reportDropZone.classList.add("opacity-60", "pointer-events-none");

  const res = await fetch(`${API_BASE}/evaluate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job_title: jobTitle, cv_id, report_id }),
  });
  const data = await res.json();

  if (data.id) {
    job_id = data.id;
    checkStatus();
  } else {
    statusText.textContent = "Failed to start evaluation.";

    if (evaluateBtnEl) {
      evaluateBtnEl.disabled = false;
      evaluateBtnEl.classList.remove("opacity-60", "cursor-not-allowed");
      evaluateBtnEl.setAttribute("aria-busy", "false");
      const evalText = document.getElementById("evaluateBtnText");
      if (evalText) evalText.textContent = "Start Evaluation";
    }
    uploadBtn.disabled = false;
    uploadBtn.classList.remove("opacity-60", "cursor-not-allowed");
    cvInput.disabled = false;
    reportInput.disabled = false;
    cvDropZone.classList.remove("opacity-60", "pointer-events-none");
    reportDropZone.classList.remove("opacity-60", "pointer-events-none");
    toggleSpinner("evaluateSpinner", false);
  }
});

async function checkStatus() {
  const res = await fetch(`${API_BASE}/result/${job_id}`);
  const data = await res.json();

  if (data.status === "queued" || data.status === "processing") {
    statusText.textContent = `Status: ${data.status}...`;
    setTimeout(checkStatus, 4000);
  } else if (data.status === "completed") {
    statusText.textContent = "Evaluation completed!";

    if (evaluateBtnEl) {
      evaluateBtnEl.disabled = false;
      evaluateBtnEl.classList.remove("opacity-60", "cursor-not-allowed");
      evaluateBtnEl.setAttribute("aria-busy", "false");
      const evalText = document.getElementById("evaluateBtnText");
      if (evalText) evalText.textContent = "Start Evaluation";
    }

    uploadBtn.disabled = false;
    uploadBtn.classList.remove("opacity-60", "cursor-not-allowed");
    cvInput.disabled = false;
    reportInput.disabled = false;
    cvDropZone.classList.remove("opacity-60", "pointer-events-none");
    reportDropZone.classList.remove("opacity-60", "pointer-events-none");
    showResult(data.result);
    toggleSpinner("evaluateSpinner", false);
  } else if (data.status === "failed") {
    statusText.textContent = "Evaluation failed.";
    if (data.error_message) {
      const short =
        data.error_message.length > 1000
          ? data.error_message.slice(0, 1000) + "... (truncated)"
          : data.error_message;
      const errEl = document.createElement("pre");
      errEl.className = "mt-2 text-sm text-red-700 bg-red-50 p-2 rounded";
      errEl.textContent = short;

      const existing = document.getElementById("jobError");
      if (existing) existing.replaceWith(errEl);
      else {
        errEl.id = "jobError";
        statusBox.appendChild(errEl);
      }
    }
    if (evaluateBtnEl) {
      evaluateBtnEl.disabled = false;
      evaluateBtnEl.classList.remove("opacity-60", "cursor-not-allowed");
    }

    uploadBtn.disabled = false;
    uploadBtn.classList.remove("opacity-60", "cursor-not-allowed");
    cvInput.disabled = false;
    reportInput.disabled = false;
    cvDropZone.classList.remove("opacity-60", "pointer-events-none");
    reportDropZone.classList.remove("opacity-60", "pointer-events-none");
    toggleSpinner("evaluateSpinner", false);
  }
}

function toggleSpinner(spinnerId, show) {
  const sp = document.getElementById(spinnerId);
  if (!sp) return;
  if (show) {
    sp.classList.remove("opacity-0");
    sp.classList.add("opacity-100");
  } else {
    sp.classList.remove("opacity-100");
    sp.classList.add("opacity-0");
  }
}

function showResult(result) {
  resultBox.classList.remove("hidden");
  document.getElementById("cvMatch").textContent = result.cv_match_rate;
  document.getElementById("cvFeedback").textContent = result.cv_feedback;
  document.getElementById("projectScore").textContent = result.project_score;
  document.getElementById("projectFeedback").textContent =
    result.project_feedback;
  document.getElementById("overallSummary").textContent =
    result.overall_summary;
}

function handleFileSelect(fileInput, file, filenameEl, dropZone) {
  const dataTransfer = new DataTransfer();
  dataTransfer.items.add(file);
  fileInput.files = dataTransfer.files;
  filenameEl.textContent = file.name;

  if (dropZone) {
    dropZone.classList.remove(
      "border-green-500",
      "bg-blue-50",
      "text-green-800"
    );

    dropZone.classList.remove("border-blue-300");
    dropZone.classList.add(
      "border-blue-500",
      "bg-white",
      "text-blue-700",
      "shadow-sm"
    );
  }
}

function setupDropZone(dropZone, inputEl, filenameEl, selectBtn) {
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("bg-gray-100");
  });
  dropZone.addEventListener("dragleave", (e) => {
    e.preventDefault();
    dropZone.classList.remove("bg-gray-100");
  });
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("bg-gray-100");
    const file = e.dataTransfer.files[0];
    if (file) handleFileSelect(inputEl, file, filenameEl, dropZone);
  });

  inputEl.addEventListener("change", (e) => {
    const f = inputEl.files[0];
    if (f) {
      handleFileSelect(inputEl, f, filenameEl, dropZone);
    }
  });
}

setupDropZone(cvDropZone, cvInput, cvFilename, cvSelectBtn);
setupDropZone(reportDropZone, reportInput, reportFilename, reportSelectBtn);
