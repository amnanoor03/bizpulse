const messageBox = document.getElementById("message");
const resultBox = document.getElementById("result");
const fileInput = document.getElementById("file");
const uploadButton = document.getElementById("upload");
const MAX_BYTES = 10 * 1024 * 1024; // the server checks again; this is only a quick hint

function showMessage(text, kind) {
  // textContent (not innerHTML) so server text can never run as HTML
  messageBox.textContent = text;
  messageBox.className = "message " + kind; // kind: "ok" or "error"
}

function errorText(data) {
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join(" ");
  return "Something went wrong. Please try again.";
}

async function getJson(url) {
  const response = await fetch(url);
  if (response.status === 401) {
    window.location.href = "/"; // not logged in, or the 24-hour token expired
    throw new Error("not signed in");
  }
  return response.json();
}

async function pollStatus(uploadId) {
  // Ask the server once a second until the file is processed (SRS USE-4)
  for (let attempt = 0; attempt < 60; attempt++) {
    const body = await getJson("/uploads/" + uploadId + "/status");
    if (body.status === "completed" || body.status === "failed") return body;
    showMessage("Processing your file... (" + body.status + ")", "ok");
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  return null;
}

function showResult(body) {
  const etl = body.etl || {};
  const list = document.getElementById("result-list");
  list.replaceChildren();

  if (body.status === "failed") {
    showMessage("Processing failed: " + (etl.error_message || "unknown error") +
      " Your original file was kept.", "error");
    resultBox.hidden = true;
    return;
  }

  if (etl.rows_loaded === 0) {
    showMessage("Done, but no new rows were added. These rows may already be in your data.", "ok");
  } else {
    showMessage("Done. " + etl.rows_loaded + " rows were added to your data.", "ok");
  }

  const items = [
    ["Rows read", etl.rows_read],
    ["Rows added", etl.rows_loaded],
    ["Duplicates removed", etl.duplicates_removed],
    ["Rows dropped (empty or invalid)", etl.rows_dropped],
    ["Totals that did not match quantity x price (kept, flagged)", etl.revenue_mismatches],
    ["Time (seconds)", etl.duration_s],
  ];
  const matched = body.column_mapping || {};
  for (const field of Object.keys(matched)) {
    items.push(["Matched column for " + field, matched[field]]);
  }
  for (const [label, value] of items) {
    const li = document.createElement("li");
    li.textContent = label + ": " + value;
    list.appendChild(li);
  }
  resultBox.hidden = false;
}

async function loadHistory() {
  const uploads = await getJson("/uploads");
  const body = document.querySelector("#history tbody");
  body.replaceChildren();

  if (uploads.length === 0) {
    const row = body.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 3;
    cell.textContent = "No uploads yet.";
    return;
  }
  for (const u of uploads) {
    const row = body.insertRow();
    row.insertCell().textContent = u.file_name;
    const statusCell = row.insertCell();
    statusCell.textContent = u.status;
    statusCell.className = "status-" + u.status;
    row.insertCell().textContent = u.uploaded_at.replace("T", " ").slice(0, 16);
  }
}

uploadButton.addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) {
    showMessage("Please choose a file first.", "error");
    return;
  }
  const name = file.name.toLowerCase();
  if (!name.endsWith(".csv") && !name.endsWith(".xlsx")) {
    showMessage("Only .csv and .xlsx files are accepted.", "error");
    return;
  }
  if (file.size > MAX_BYTES) {
    showMessage("The file is larger than 10 MB.", "error");
    return;
  }

  if (document.getElementById("replace").checked &&
      !window.confirm("This will delete your current sales data, forecast and insight, and replace them with this file. Continue?")) {
    return;
  }
  uploadButton.disabled = true;
  resultBox.hidden = true;
  showMessage("Uploading...", "ok");
  try {
    const form = new FormData();
    form.append("file", file);
    form.append("dayfirst", document.getElementById("dayfirst").checked ? "true" : "false");
    form.append("replace", document.getElementById("replace").checked ? "true" : "false");
    const response = await fetch("/uploads", { method: "POST", body: form });
    if (response.status === 401) {
      window.location.href = "/";
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      showMessage(errorText(data), "error");
      return;
    }

    const result = await pollStatus(data.upload_id);
    if (result === null) {
      showMessage("Still processing. Check the list below in a moment.", "ok");
    } else {
      showResult(result);
    }
    await loadHistory();
  } catch (error) {
    if (error.message !== "not signed in") {
      showMessage("Could not upload the file. Please try again.", "error");
    }
  } finally {
    uploadButton.disabled = false;
  }
});

document.getElementById("logout").addEventListener("click", async () => {
  await fetch("/auth/logout", { method: "POST" });
  window.location.href = "/";
});

async function init() {
  const me = await getJson("/auth/me");
  document.getElementById("greeting").textContent = "Welcome, " + me.business_name;
  await loadHistory();
}

init().catch(() => {});

