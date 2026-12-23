const messageBox = document.getElementById("message");

function showMessage(text, kind) {
  // textContent (not innerHTML) so server text can never run as HTML
  messageBox.textContent = text;
  messageBox.className = "message " + kind; // kind: "ok" or "error"
}

async function sendJson(url, method, body) {
  const response = await fetch(url, {
    method: method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (response.status === 401) {
    window.location.href = "/";
    throw new Error("not signed in");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    let detail = data.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join(". ");
    throw new Error(detail || "Something went wrong");
  }
  return data;
}

async function loadMe() {
  const response = await fetch("/account/me");
  if (response.status === 401) {
    window.location.href = "/";
    throw new Error("not signed in");
  }
  const me = await response.json();
  document.getElementById("greeting").textContent = "Welcome, " + me.business_name;
  document.getElementById("email").textContent = me.email;
  document.getElementById("business_name").value = me.business_name;
}

document.getElementById("name-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const name = document.getElementById("business_name").value;
    const data = await sendJson("/account/profile", "PUT", { business_name: name });
    document.getElementById("greeting").textContent = "Welcome, " + data.business_name;
    showMessage("Business name saved.", "ok");
  } catch (error) {
    if (error.message !== "not signed in") showMessage(error.message, "error");
  }
});

document.getElementById("password-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await sendJson("/account/password", "POST", {
      current_password: document.getElementById("current_password").value,
      new_password: document.getElementById("new_password").value,
    });
    event.target.reset();
    showMessage("Password changed.", "ok");
  } catch (error) {
    if (error.message !== "not signed in") showMessage(error.message, "error");
  }
});

document.getElementById("delete-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!window.confirm("Delete your account and all your data? This cannot be undone.")) return;
  try {
    await sendJson("/account/delete", "POST", {
      password: document.getElementById("delete_password").value,
    });
    window.location.href = "/";
  } catch (error) {
    if (error.message !== "not signed in") showMessage(error.message, "error");
  }
});

document.getElementById("logout").addEventListener("click", async () => {
  await fetch("/auth/logout", { method: "POST" });
  window.location.href = "/";
});

loadMe().catch((error) => {
  if (error.message !== "not signed in") showMessage("Could not load your profile.", "error");
});
