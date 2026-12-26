const messageBox = document.getElementById("message");
const form = document.getElementById("forgot-form");

function showMessage(text, isError) {
  messageBox.textContent = text;
  messageBox.className = "message " + (isError ? "error" : "ok");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    const response = await fetch("/auth/forgot", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: document.getElementById("email").value }),
    });
    const data = await response.json().catch(() => ({}));
    if (response.ok) {
      showMessage(data.message, false);
    } else {
      showMessage("Please enter a valid email address.", true);
      button.disabled = false;
    }
  } catch (error) {
    showMessage("Could not send the request. Please try again.", true);
    button.disabled = false;
  }
});
