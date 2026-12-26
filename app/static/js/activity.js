const messageBox = document.getElementById("message");

const EVENT_LABELS = {
  file_uploaded: "File uploaded",
  data_processed: "Data processed",
  processing_failed: "Processing failed",
  report_generated: "Report generated",
  profile_updated: "Profile updated",
  password_changed: "Password changed",
  data_exported: "Data exported",
  data_replaced: "Data replaced",
  reset_requested: "Password reset requested",
  password_reset: "Password reset",
  account_status: "Account status changed",
  insight_refreshed: "Insight refreshed",
};

function showMessage(text, kind) {
  // textContent (not innerHTML) so server text can never run as HTML
  messageBox.textContent = text;
  messageBox.className = "message " + kind; // kind: "ok" or "error"
}

async function getJson(url) {
  const response = await fetch(url);
  if (response.status === 401) {
    window.location.href = "/"; // not logged in, or the 24-hour token expired
    throw new Error("not signed in");
  }
  return response.json();
}

async function loadLog() {
  const entries = await getJson("/activity");
  const body = document.querySelector("#history tbody");
  body.replaceChildren();

  if (entries.length === 0) {
    const row = body.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 3;
    cell.textContent = "No activity yet.";
    return;
  }
  for (const entry of entries) {
    const row = body.insertRow();
    row.insertCell().textContent = entry.created_at.replace("T", " ").slice(0, 16);
    row.insertCell().textContent = EVENT_LABELS[entry.event_type] || entry.event_type;
    row.insertCell().textContent = entry.detail;
  }
}

document.getElementById("logout").addEventListener("click", async () => {
  await fetch("/auth/logout", { method: "POST" });
  window.location.href = "/";
});

async function init() {
  const me = await getJson("/auth/me");
  document.getElementById("greeting").textContent = "Welcome, " + me.business_name;
  await loadLog();
}

init().catch((error) => {
  if (error.message !== "not signed in") showMessage("Could not load the activity log.", "error");
});



