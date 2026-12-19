const messageBox = document.getElementById("message");
const generateButton = document.getElementById("generate");

function showMessage(text, kind) {
  // textContent (not innerHTML) so server text can never run as HTML
  messageBox.textContent = text;
  messageBox.className = "message " + kind; // kind: "ok" or "error"
}

function errorText(data) {
  if (typeof data.detail === "string") return data.detail;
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

async function loadHistory() {
  const reports = await getJson("/reports");
  const body = document.querySelector("#history tbody");
  body.replaceChildren();

  if (reports.length === 0) {
    const row = body.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 3;
    cell.textContent = "No reports yet.";
    return;
  }
  for (const report of reports) {
    const row = body.insertRow();
    row.insertCell().textContent = report.generated_at.replace("T", " ").slice(0, 16);
    row.insertCell().textContent = String(report.download_count);
    const link = document.createElement("a");
    link.href = "/reports/" + report.report_id + "/download";
    link.textContent = "Download PDF";
    row.insertCell().appendChild(link);
  }
}

generateButton.addEventListener("click", async () => {
  generateButton.disabled = true;
  showMessage("Creating your report (a few seconds)...", "ok");
  try {
    const response = await fetch("/reports", { method: "POST" });
    if (response.status === 401) {
      window.location.href = "/";
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      showMessage(errorText(data), "error");
      return;
    }
    showMessage("Your report is ready. Use Download PDF in the list below.", "ok");
    await loadHistory();
  } catch (error) {
    showMessage("Could not create the report. Please try again.", "error");
  } finally {
    generateButton.disabled = false;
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