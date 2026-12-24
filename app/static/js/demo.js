(function () {
  document.querySelectorAll("[data-demo-start]").forEach(function (button) {
    var original = button.textContent;
    button.addEventListener("click", async function () {
      button.disabled = true;
      button.textContent = "Preparing your demo...";
      try {
        var response = await fetch("/demo/start", { method: "POST" });
        if (response.ok) {
          window.location.href = "/dashboard";
          return;
        }
        var data = await response.json().catch(function () { return {}; });
        throw new Error(typeof data.detail === "string" ? data.detail : "The demo is not available right now");
      } catch (error) {
        button.textContent = error.message;
        setTimeout(function () {
          button.textContent = original;
          button.disabled = false;
        }, 4000);
      }
    });
  });
})();
