(function () {
  var Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  var top = document.getElementById("shell-top");
  if (!Recognition || !top) return;

  var STORE = window.sessionStorage;
  var ROUTES = [
    ["/home", ["home page", "welcome page"]],
    ["/dashboard", ["dashboard", "ڈیش بورڈ", "डैशबोर्ड"]],
    ["/upload", ["upload", "add data", "new file", "اپ لوڈ", "اپلوڈ", "अपलोड"]],
    ["/forecast-page", ["forecast", "predict", "sales outlook", "فورکاسٹ", "پیشگوئی", "फोरकास्ट"]],
    ["/reports-page", ["report", "pdf", "رپورٹ", "रिपोर्ट"]],
    ["/activity-page", ["activity", "ایکٹیویٹی"]],
    ["/profile-page", ["profile", "account", "پروفائل", "प्रोफाइल"]]
  ];
  var HELP = "You can ask about your revenue, best product, growth, alerts or insight, or say a page name. To switch me off, tap the red microphone button.";
  var MIC = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0"/><line x1="12" y1="18" x2="12" y2="22"/></svg>';

  var handsFree = false;
  var speaking = false;
  var recognizing = false;
  var current = 0;
  var quietUntil = 0;
  var lastSpoken = "";
  var lastStopAt = 0;

  var wrap = document.createElement("div");
  wrap.className = "voice";
  wrap.innerHTML =
    '<button type="button" class="voice-btn" aria-label="Turn voice listening on or off" aria-pressed="false">' + MIC + "</button>" +
    '<select class="voice-lang" aria-label="Voice language"><option value="en-US">EN</option><option value="ur-PK">UR</option></select>' +
    '<span class="voice-status" aria-live="polite"></span>';
  top.appendChild(wrap);
  var btn = wrap.querySelector(".voice-btn");
  var lang = wrap.querySelector(".voice-lang");
  var status = wrap.querySelector(".voice-status");
  lang.value = STORE.getItem("bp_voice_lang") || "en-US";

  window.bizStopSpeaking = stopSpeaking;
  var rec = new Recognition();
  rec.continuous = true;
  rec.interimResults = true;
  rec.maxAlternatives = 1;

  function show(text) { status.textContent = text; }
  function has(text, words) {
    return words.some(function (w) { return text.indexOf(w) !== -1; });
  }
  function pkr(value) { return "PKR " + Math.round(value).toLocaleString("en-US"); }
  function getJson(url) {
    return fetch(url).then(function (r) {
      if (r.status === 401) { window.location.href = "/"; throw new Error("auth"); }
      return r.json();
    });
  }

  function startListening() {
    if (!handsFree || recognizing) return;
    rec.lang = lang.value;
    try { rec.start(); } catch (error) {}
  }
  function turnOn() {
    handsFree = true;
    STORE.setItem("bp_voice", "1");
    btn.classList.add("on");
    btn.setAttribute("aria-pressed", "true");
    show("Listening...");
    startListening();
  }
  function turnOff(message) {
    handsFree = false;
    STORE.setItem("bp_voice", "0");
    btn.classList.remove("on");
    btn.setAttribute("aria-pressed", "false");
    try { rec.abort(); } catch (error) {}
    if (message) show(message);
  }

  function stopSpeaking() {
    current++;
    speaking = false;
    quietUntil = Date.now() + 800;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }
  function sayOld(text) {
    show(text.length > 120 ? text.slice(0, 117) + "..." : text);
    if (!("speechSynthesis" in window) || !text) return;
    window.speechSynthesis.cancel();
    var id = ++current;
    lastSpoken = text.toLowerCase();
    var u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US";
    speaking = true;
    var done = function () {
      if (id !== current) return;
      speaking = false;
      quietUntil = Date.now() + 1200;
    };
    u.onend = done;
    u.onerror = done;
    window.speechSynthesis.speak(u);
  }

  function say(text) {
    show(text.length > 120 ? text.slice(0, 117) + "..." : text);
    if (!("speechSynthesis" in window) || !text) return;
    window.speechSynthesis.cancel();
    var id = ++current;
    lastSpoken = text.toLowerCase();
    var parts = text.match(/[^.!?]+[.!?]*/g) || [text];
    var n = 0;
    speaking = true;
    function next() {
      if (id !== current) return;
      if (n >= parts.length) { speaking = false; quietUntil = Date.now() + 1200; return; }
      var u = new SpeechSynthesisUtterance(parts[n++].trim());
      u.lang = "en-US";
      u.onend = next;
      u.onerror = next;
      window.speechSynthesis.speak(u);
    }
    next();
  }
  function isTurnOff(s) {
    return has(s, ["stop listening", "turn off", "turn it off", "microphone off", "mic off", "go to sleep", "switch off"]);
  }
  function isStop(s) {
    return /\b(stop|quiet|silence)\b/.test(s) || s.indexOf("shut up") !== -1 || s.indexOf("خاموش") !== -1;
  }

  function kpiAnswer(kind) {
    getJson("/dashboard/kpis").then(function (k) {
      if (!k.has_data) { say("You have no sales data yet. Upload a file first."); return; }
      if (kind === "total") {
        say("Your total revenue is " + pkr(k.total_revenue) + ".");
      } else if (kind === "top") {
        say("Your best product is " + k.top_product.name + ", with " +
          k.top_product.units_sold.toLocaleString("en-US") + " units sold.");
      } else if (kind === "growth") {
        say(k.growth_rate === null
          ? "There is not enough data to calculate growth yet."
          : "Your revenue " + (k.growth_rate >= 0 ? "grew" : "fell") + " by " +
            Math.abs(k.growth_rate) + " percent in the latest full month.");
      } else {
        say("Your average order value is " + pkr(k.avg_order_value) + ".");
      }
    }).catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); });
  }

  function handle(raw) {
    var said = raw.toLowerCase().trim();
    if (!said) return;
    show('Heard: "' + raw + '"');

    if (isTurnOff(said)) {
      stopSpeaking();
      turnOff("");
      say("Okay, voice is off. Tap the microphone to talk again.");
      return;
    }
    if (isStop(said)) {
      stopSpeaking();
      show("Okay.");
      return;
    }
    // While it is talking (or just after), ignore everything else, so it cannot hear itself
    if (speaking || Date.now() < quietUntil) return;
    if (lastSpoken && said.split(" ").length >= 3 && lastSpoken.indexOf(said) !== -1) return;

    if (has(said, ["log out", "logout", "sign out", "لاگ آؤٹ"])) {
      turnOff("");
      fetch("/auth/logout", { method: "POST" }).then(function () { window.location.href = "/"; });
      return;
    }
    if (has(said, ["refresh"]) && has(said, ["insight", "advice", "inside", "in sight", "business"])) {
      var button = document.getElementById("insight-refresh");
      if (button) { button.click(); say("Refreshing your insight."); } else { say("Open the dashboard first."); }
      return;
    }
    if (has(said, ["insight", "advice", "inside", "in sight", "business"])) {
      getJson("/insights/latest")
        .then(function (i) { say(i.has_insight ? i.text : i.message); })
        .catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); });
      return;
    }
    if (has(said, ["alert"])) {
      getJson("/dashboard/alerts").then(function (d) {
        say(d.alerts.length
          ? d.alerts.map(function (a) { return a.text; }).join(" ")
          : "There are no unusual sales days in the last 30 days.");
      }).catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); });
      return;
    }
    if (has(said, ["revenue", "total sales", "how much", "my sales", "income"])) { kpiAnswer("total"); return; }
    if (has(said, ["best product", "top product", "best selling", "best-selling", "bestselling"])) { kpiAnswer("top"); return; }
    if (has(said, ["growth", "growing"])) { kpiAnswer("growth"); return; }
    if (has(said, ["average order", "average sale"])) { kpiAnswer("avg"); return; }
    if (/\b(hello|hi|hey)\b/.test(said) || has(said, ["salam", "سلام", "ہیلو"])) {
      say("Hi, I am listening.");
      return;
    }
    if (has(said, ["thank", "شکریہ"])) { say("You are welcome."); return; }
    if (has(said, ["help", "what can you do"])) { say(HELP); return; }
    for (var i = 0; i < ROUTES.length; i++) {
      if (has(said, ROUTES[i][1])) {
        show("Opening " + ROUTES[i][1][0]); if (window.location.pathname !== ROUTES[i][0]) window.location.href = ROUTES[i][0];
        return;
      }
    }
    show("Sorry, I did not understand. Say help to hear what I can do.");
  }

  btn.addEventListener("click", function () {
    if (speaking) { stopSpeaking(); show("Okay."); return; }
    if (handsFree) { turnOff("Voice is off."); } else { turnOn(); say("I am listening."); }
  });
  lang.addEventListener("change", function () {
    STORE.setItem("bp_voice_lang", lang.value);
    if (handsFree) { try { rec.abort(); } catch (error) {} }
  });
  rec.onstart = function () { recognizing = true; };
  rec.onend = function () {
    recognizing = false;
    if (handsFree) setTimeout(startListening, 300);
  };
  rec.onresult = function (event) {
    for (var i = event.resultIndex; i < event.results.length; i++) {
      var heard = event.results[i][0].transcript;
      var low = heard.toLowerCase();
      if (isTurnOff(low) || isStop(low)) {
        if (Date.now() - lastStopAt > 1500) { lastStopAt = Date.now(); handle(heard); }
      } else if (event.results[i].isFinal) {
        handle(heard);
      }
    }
  };
  rec.onerror = function (event) {
    if (event.error === "not-allowed" || event.error === "service-not-allowed") {
      turnOff("The microphone is blocked, or needs a tap. Tap the mic to start.");
    } else if (event.error === "network") {
      turnOff("Voice needs an internet connection.");
    } else if (event.error !== "no-speech" && event.error !== "aborted") {
      show("Voice error: " + event.error);
    }
  };

  if (STORE.getItem("bp_voice") === "1") turnOn();
})();





(function () {
  var wrap = document.querySelector(".voice");
  if (!wrap || !("speechSynthesis" in window)) return;
  var stop = document.createElement("button");
  stop.type = "button";
  stop.className = "voice-stop";
  stop.textContent = "Stop";
  stop.hidden = true;
  wrap.appendChild(stop);
  function halt() {
    if (window.bizStopSpeaking) window.bizStopSpeaking();
    else window.speechSynthesis.cancel();
  }
  stop.addEventListener("click", halt);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") halt();
  });
  setInterval(function () { stop.hidden = !window.speechSynthesis.speaking; }, 250);
})();
