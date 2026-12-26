const messageBox = document.getElementById("message");
const form = document.getElementById("reset-form");
const token = new URLSearchParams(window.location.search).get("token");

function showMessage(text, isError) {
  messageBox.textContent = text;
  messageBox.className = "message " + (isError ? "error" : "ok");
}

function errorText(data) {
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join(" ");
  return "Something went wrong. Please try again.";
}

if (!token) {
  form.hidden = true;
  showMessage("This reset link is incomplete. Please ask for a new one.", true);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const password = document.getElementById("new_password").value;
  if (password !== document.getElementById("confirm_password").value) {
    showMessage("The two passwords do not match.", true);
    return;
  }
  try {
    const response = await fetch("/auth/reset", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: token, new_password: password }),
    });
    const data = await response.json().catch(() => ({}));
    if (response.ok) {
      form.hidden = true;
      showMessage(data.message, false);
      document.getElementById("to-login").hidden = false;
    } else {
      showMessage(errorText(data), true);
    }
  } catch (error) {
    showMessage("Could not reach the server. Please try again.", true);
  }
});
