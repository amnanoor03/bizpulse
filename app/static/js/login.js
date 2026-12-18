const messageBox = document.getElementById("message");
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const tabLogin = document.getElementById("tab-login");
const tabRegister = document.getElementById("tab-register");

function showMessage(text, isError) {
  // textContent (not innerHTML) so server text can never run as HTML
  messageBox.textContent = text;
  messageBox.className = "message " + (isError ? "error" : "ok");
}

function errorText(data) {
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join(" ");
  return "Something went wrong. Please try again.";
}

function showTab(which) {
  const isLogin = which === "login";
  loginForm.hidden = !isLogin;
  registerForm.hidden = isLogin;
  tabLogin.classList.toggle("active", isLogin);
  tabRegister.classList.toggle("active", !isLogin);
  messageBox.className = "message";
}

tabLogin.addEventListener("click", () => showTab("login"));
tabRegister.addEventListener("click", () => showTab("register"));

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  return { ok: response.ok, data };
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const { ok, data } = await postJson("/auth/login", {
    email: document.getElementById("login-email").value,
    password: document.getElementById("login-password").value,
  });
  if (ok) {
    // The dashboard page is added in the next step
    showMessage("Login successful. Welcome, " + data.business_name + ".", false);
  } else {
    showMessage(errorText(data), true);
  }
});

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const password = document.getElementById("reg-password").value;
  if (password !== document.getElementById("reg-confirm").value) {
    showMessage("The two passwords do not match.", true);
    return;
  }
  const { ok, data } = await postJson("/auth/register", {
    business_name: document.getElementById("reg-business").value,
    email: document.getElementById("reg-email").value,
    password: password,
  });
  if (ok) {
    showTab("login");
    showMessage("Registration successful. You can log in now.", false);
  } else {
    showMessage(errorText(data), true);
  }
});