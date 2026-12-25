(function () {
  var Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  var top = document.getElementById("shell-top");
  if (!Recognition || !top) return;

  var ROUTES = [
    ["/home", ["home page", "welcome page"]],
    ["/dashboard", ["dashboard", "ڈیش بورڈ", "डैशबोर्ड"]],
    ["/upload", ["upload", "اپ لوڈ", "اپلوڈ", "अपलोड"]],
    ["/forecast-page", ["forecast", "prediction", "فورکاسٹ", "پیشگوئی", "फोरकास्ट"]],
    ["/reports-page", ["report", "رپورٹ", "रिपोर्ट"]],
    ["/activity-page", ["activity", "ایکٹیویٹی"]],
    ["/profile-page", ["profile", "account", "پروفائل", "प्रोफाइल"]]
  ];
  var HELP = "Try: dashboard, forecast, upload, reports, read my insight, read alerts, refresh insight, or log out.";
  var MIC = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0"/><line x1="12" y1="18" x2="12" y2="22"/></svg>';

  var wrap = document.createElement("div");
  wrap.className = "voice";
  wrap.innerHTML =
    '<button type="button" class="voice-btn" aria-label="Speak a command">' + MIC + "</button>" +
    '<select class="voice-lang" aria-label="Voice language"><option value="en-US">EN</option><option value="ur-PK">UR</option></select>' +
    '<span class="voice-status" aria-live="polite"></span>';
  top.appendChild(wrap);
  var btn = wrap.querySelector(".voice-btn");
  var lang = wrap.querySelector(".voice-lang");
  var status = wrap.querySelector(".voice-status");

  function show(text) { status.textContent = text; }
  function has(text, words) {
    return words.some(function (w) { return text.indexOf(w) !== -1; });
  }
  function say(text) {
    show(text.length > 120 ? text.slice(0, 117) + "..." : text);
    if (!("speechSynthesis" in window) || !text) return;
    window.speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US";
    window.speechSynthesis.speak(u);
  }

  function handle(raw) {
    var said = raw.toLowerCase();
    show('Heard: "' + raw + '"');
    if (has(said, ["stop", "be quiet", "خاموش"])) {
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
      return;
    }
    if (has(said, ["log out", "logout", "sign out", "لاگ آؤٹ"])) {
      fetch("/auth/logout", { method: "POST" }).then(function () { window.location.href = "/"; });
      return;
    }
    if (has(said, ["refresh"]) && has(said, ["insight", "advice"])) {
      var button = document.getElementById("insight-refresh");
      if (button) { button.click(); say("Refreshing your insight."); } else { say("Open the dashboard first."); }
      return;
    }
    if (has(said, ["read"]) && has(said, ["insight", "advice"])) {
      var box = document.getElementById("insight-text");
      say(box ? box.textContent : "Open the dashboard first.");
      return;
    }
    if (has(said, ["read"]) && has(said, ["alert"])) {
      var items = document.querySelectorAll("#alert-list li");
      if (!items.length) { say("Open the dashboard first."); return; }
      say(Array.prototype.map.call(items, function (li) { return li.textContent; }).join(" "));
      return;
    }
    for (var i = 0; i < ROUTES.length; i++) {
      if (has(said, ROUTES[i][1])) {
        if (window.location.pathname !== ROUTES[i][0]) window.location.href = ROUTES[i][0];
        return;
      }
    }
    show("Sorry, I did not understand. " + HELP);
  }

  var rec = new Recognition();
  rec.continuous = false;
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  var listening = false;

  btn.addEventListener("click", function () {
    if (listening) { rec.stop(); return; }
    rec.lang = lang.value;
    try { rec.start(); } catch (error) {}
  });
  rec.onstart = function () { listening = true; btn.classList.add("on"); show("Listening..."); };
  rec.onend = function () { listening = false; btn.classList.remove("on"); };
  rec.onresult = function (event) { handle(event.results[0][0].transcript); };
  rec.onerror = function (event) {
    if (event.error === "not-allowed") show("The microphone is blocked. Allow it in the address bar.");
    else if (event.error === "no-speech") show("I did not hear anything.");
    else show("Voice error: " + event.error);
  };
})();
