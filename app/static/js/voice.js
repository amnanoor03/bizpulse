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
  var HELP = "You can ask about your revenue, best product, growth, alerts, insight, forecast accuracy, expected revenue, your uploaded file, or how to earn more, or say a page name. To switch me off, tap the red microphone button.";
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
      quietUntil = Date.now() + 500;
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
    var parts = text.split(/(?<=[.!?])\s+/).filter(Boolean); if (!parts.length) parts = [text];
    var n = 0; clearTimeout(window.bpWd); window.bpWd = setTimeout(function () { if (id === current) { speaking = false; quietUntil = Date.now() + 300; } }, Math.min(30000, 2500 + text.length * 80));
    speaking = true;
    function next() {
      if (id !== current) return;
      if (n >= parts.length) { speaking = false; quietUntil = Date.now() + 500; return; }
      var u = new SpeechSynthesisUtterance(parts[n++].trim());
      u.lang = "en-US";
      var fired = false; var go = function () { if (fired) return; fired = true; clearTimeout(u.tm); next(); }; u.tm = setTimeout(go, 1500 + parts[n - 1].length * 70); u.onend = go;
      u.onerror = go;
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
    if (has(said, ["accuracy", "accurate", "how good is the forecast"])) {
      getJson("/forecast").then(function (f) {
        if (!f.has_forecast) { say(f.message); return; }
        say("Your forecast was " + f.accuracy + " percent accurate in testing." + (f.baseline_accuracy === null ? "" : " The simple baseline scored " + f.baseline_accuracy + " percent."));
      }).catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); });
      return;
    }
    if (has(said, ["expected revenue", "next month", "next 30", "will i earn", "will i make"]) || has(said, ["forecast revenue", "forecast total", "what is the forecast", "what is my forecast"])) {
      getJson("/forecast").then(function (f) {
        if (!f.has_forecast) { say(f.message); return; }
        var day = new Date(f.peak_day.date).toLocaleDateString("en-GB", { day: "numeric", month: "long" });
        say("Expected revenue for the next 30 days is " + pkr(f.forecast_total) + ". The busiest day should be " + day + ", at about " + pkr(f.peak_day.revenue) + ".");
      }).catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); });
      return;
    }
    if (has(said, ["which file", "what file", "what did i upload", "uploaded file", "last file", "my files", "what we uploaded"])) {
      getJson("/uploads").then(function (u) {
        if (!u.length) { say("You have not uploaded any file yet."); return; }
        say("Your latest file is " + u[0].file_name.replace(/_/g, " ") + ", uploaded on " + u[0].uploaded_at.slice(0, 10) + ". You have " + u.length + (u.length === 1 ? " upload" : " uploads") + " in total.");
      }).catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); });
      return;
    }
    if (has(said, ["more profit", "more sales", "earn more", "increase sales", "improve sales", "recover", "less profit", "lost money", "loss", "what can i do", "what should i do", "how can i grow"])) {
      Promise.all([getJson("/dashboard/kpis"), getJson("/dashboard/alerts")]).then(function (r) {
        var k = r[0], a = r[1];
        if (!k.has_data) { say("Upload your sales file first, then I can advise you."); return; }
        var best = k.top_product.name;
        var extra = a.alerts.length ? " I also found " + a.alerts.length + " unusual sales days, so please check the alerts." : "";
        var tip;
        if (k.growth_rate === null) { tip = "I need at least two full months of data to judge your trend. Keep " + best + " well stocked, it is your best seller."; }
        else if (k.growth_rate < 0) { tip = "Your revenue fell " + Math.abs(k.growth_rate) + " percent in the latest full month. To recover, run an offer on your slowest weekdays, keep " + best + " well stocked because it is your best seller, and invite regular customers back."; }
        else { tip = "Your revenue grew " + k.growth_rate + " percent in the latest full month. Keep " + best + " well stocked, and try a small offer on your slowest weekday to grow further."; }
        say(tip + extra + " This advice comes from your own numbers and simple rules.");
      }).catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); });
      return;
    }
    if (has(said, ["refresh"]) && has(said, ["insight", "advice", "inside", "in sight", "business"])) {
      var button = document.getElementById("insight-refresh");
      if (button) { button.click(); say("Refreshing your insight."); } else { say("Open the dashboard first."); }
      return;
    }
    if (has(said, ["full insight", "full advice", "read all", "say more", "more detail"])) { getJson("/insights/latest").then(function (i) { if (!i.has_insight) { say(i.message); return; } return getJson("/dashboard/kpis").then(function (k) { var sp = []; if (k.growth_rate === null) { sp.push("There is not enough data for a monthly trend yet."); } else { sp.push("Your revenue " + (k.growth_rate >= 0 ? "grew " : "fell ") + Math.abs(k.growth_rate) + " percent in the latest full month."); } if (k.top_product) { sp.push("Your best seller is " + k.top_product.name + "."); } sp.push(k.growth_rate !== null && k.growth_rate < 0 ? "To recover, run an offer on your slowest weekdays and invite regular customers back." : "Keep it well stocked and try a small offer on your slowest weekday."); if (has(said, ["full insight", "full advice", "read all", "say more", "more detail"])) { say(i.text); return; } sp.push("Say full insight to hear everything."); say(sp.join(" ")); }); }).catch(function (error) { if (error.message !== "auth") say("Sorry, I could not get that."); }); return; } if (has(said, ["insight", "advice", "inside", "in sight", "business"])) {
      getJson("/insights/latest")
        .then(function (i) { if (!i.has_insight) { say(i.message); return; } return getJson("/dashboard/kpis").then(function (k) { var sp = []; if (k.growth_rate === null) { sp.push("There is not enough data for a monthly trend yet."); } else { sp.push("Your revenue " + (k.growth_rate >= 0 ? "grew " : "fell ") + Math.abs(k.growth_rate) + " percent in the latest full month."); } if (k.top_product) { sp.push("Your best seller is " + k.top_product.name + "."); } sp.push(k.growth_rate !== null && k.growth_rate < 0 ? "To recover, run an offer on your slowest weekdays and invite regular customers back." : "Keep it well stocked and try a small offer on your slowest weekday."); if (has(said, ["full insight", "full advice", "read all", "say more", "more detail"])) { say(i.text); return; } sp.push("Say full insight to hear everything."); say(sp.join(" ")); }); })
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
        var pn = ROUTES[i][1][0].replace(" page", ""); if (window.location.pathname === ROUTES[i][0]) { say("You are already on the " + pn + " page."); } else { say("Opening the " + pn + " page."); (function (to) { setTimeout(function () { window.location.href = to; }, 2400); })(ROUTES[i][0]); }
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
  var interimTimer = null;
  var actedText = "";
  var actedAt = 0;
  function isRouteLike(low) { return false;
    var s = low.trim();
    if (!s || s.split(" ").length > 3) return false;
    for (var k = 0; k < ROUTES.length; k++) { if (has(s, ROUTES[k][1])) return true; }
    return false;
  }
  function queueInterim(h) {
    clearTimeout(interimTimer);
    interimTimer = setTimeout(function () {
      if (speaking || Date.now() < quietUntil) return;
      actedText = h.toLowerCase().trim();
      actedAt = Date.now();
      handle(h);
    }, 1100);
  }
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
      } else if (!event.results[i].isFinal) { if (isRouteLike(low)) { queueInterim(heard); } } else if (event.results[i].isFinal) {
        clearTimeout(interimTimer); if (actedText && Date.now() - actedAt < 3000 && (low.indexOf(actedText) !== -1 || actedText.indexOf(low.trim()) !== -1)) { actedText = ""; } else { handle(heard); }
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

  var stuckTicks = 0;
  setInterval(function () {
    if (speaking && "speechSynthesis" in window && !window.speechSynthesis.speaking && !window.speechSynthesis.pending) {
      stuckTicks++;
      if (stuckTicks >= 2) { speaking = false; quietUntil = Date.now() + 300; stuckTicks = 0; }
    } else { stuckTicks = 0; }
    if (handsFree && !recognizing) startListening();
  }, 1000);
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
