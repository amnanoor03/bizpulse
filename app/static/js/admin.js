const messageBox = document.getElementById("message");

function showMessage(text, kind) {
  messageBox.textContent = text;
  messageBox.className = "message " + kind;
}

async function getJson(url) {
  const response = await fetch(url);
  if (response.status === 401) {
    window.location.href = "/";
    throw new Error("not signed in");
  }
  if (response.status === 403) {
    window.location.href = "/dashboard";
    throw new Error("not admin");
  }
  return response.json();
}

function when(value) {
  return value ? value.replace("T", " ").slice(0, 16) : "never";
}

const LABELS = [
  ["users", "Accounts"],
  ["active_users", "Active accounts"],
  ["demo_accounts", "Demo accounts now"],
  ["uploads", "Uploads"],
  ["failed_uploads", "Failed uploads"],
  ["sales_rows", "Sales rows stored (count only)"],
  ["events_7d", "Log events, last 7 days"],
  ["signups_7d", "New accounts, last 7 days"],
];

async function loadOverview() {
  const data = await getJson("/admin/overview");
  const box = document.getElementById("cards");
  box.replaceChildren();
  for (const [key, label] of LABELS) {
    const card = document.createElement("div");
    card.className = "kpi";
    const small = document.createElement("span");
    small.className = "kpi-label";
    small.textContent = label;
    const big = document.createElement("strong");
    big.textContent = Number(data[key]).toLocaleString("en-US");
    card.append(small, big);
    box.appendChild(card);
  }
}

async function changeStatus(user) {
  if (user.is_active && !window.confirm("Deactivate " + user.email + "? They will be logged out.")) return;
  const response = await fetch("/admin/users/" + user.user_id + "/active", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ active: !user.is_active }),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    showMessage(data.detail || "Could not change the account.", "error");
    return;
  }
  showMessage("Account updated.", "ok");
  await refresh();
}

async function loadUsers() {
  const users = await getJson("/admin/users");
  const body = document.querySelector("#users tbody");
  body.replaceChildren();
  for (const u of users) {
    const row = body.insertRow();
    row.insertCell().textContent = u.email;
    row.insertCell().textContent = u.business_name;
    row.insertCell().textContent = u.role;
    row.insertCell().textContent = u.is_active ? "Active" : "Deactivated";
    row.insertCell().textContent = when(u.created_at);
    row.insertCell().textContent = when(u.last_login);
    row.insertCell().textContent = u.uploads + " (" + u.failed_uploads + ")";
    row.insertCell().textContent = u.sales_rows.toLocaleString("en-US");
    const action = row.insertCell();
    if (u.role !== "admin") {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "secondary small";
      button.textContent = u.is_active ? "Deactivate" : "Reactivate";
      button.addEventListener("click", () => changeStatus(u));
      action.appendChild(button);
    }
  }
}

async function loadFailures() {
  const items = await getJson("/admin/failures");
  const body = document.querySelector("#failures tbody");
  body.replaceChildren();
  if (items.length === 0) {
    const row = body.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 3;
    cell.textContent = "No failed uploads.";
    return;
  }
  for (const f of items) {
    const row = body.insertRow();
    row.insertCell().textContent = when(f.uploaded_at);
    row.insertCell().textContent = f.email;
    row.insertCell().textContent = f.file_name;
  }
}

async function refresh() {
  await Promise.all([loadOverview(), loadUsers(), loadFailures()]);
}

async function init() {
  const me = await getJson("/auth/me");
  document.getElementById("greeting").textContent = "Welcome, " + me.business_name;
  await refresh();
}

init().catch((error) => {
  if (error.message !== "not signed in" && error.message !== "not admin") {
    showMessage("Could not load the admin panel.", "error");
  }
});
