(function () {
  var top = document.getElementById("shell-top");
  var main = document.querySelector("main.page");
  if (!top || !main) return;

  var PATHS = {
    dashboard: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
    upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
    forecast: '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
    reports: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    activity: '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
    more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>'
  };

  function icon(name) {
    return '<svg class="ic" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + PATHS[name] + '</svg>';
  }

  var PAGES = [
    ["/dashboard", "Dashboard", "dashboard"],
    ["/upload", "Upload data", "upload"],
    ["/forecast-page", "Forecast", "forecast"],
    ["/reports-page", "Reports", "reports"],
    ["/activity-page", "Activity log", "activity"],
    ["/profile-page", "Profile", "user"]
  ];
  var here = window.location.pathname;

  top.innerHTML =
    '<a href="/dashboard" class="top-logo" aria-label="BizPulse home">' +
    '<svg viewBox="0 0 62 34" width="38" height="22" aria-hidden="true">' +
    '<polyline points="2,22 10,22 15,9 21,29 27,15 32,22 40,12 48,5" fill="none" stroke="#F8FAFC" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>' +
    '<path d="M54 1 L56 6 L61 8 L56 10 L54 15 L52 10 L47 8 L52 6 Z" fill="#F59E0B"/></svg>' +
    '<span class="nm"><b>BizPulse</b><span class="pill">AI insights</span></span></a>' +
    '<span id="greeting"></span>';

  var links = PAGES.map(function (p) {
    var cur = p[0] === here;
    return '<a href="' + p[0] + '" class="side-link' + (cur ? " nav-current" : "") + '"' +
      (cur ? ' aria-current="page"' : "") + ">" + icon(p[2]) + p[1] + "</a>";
  }).join("");

  var side = document.createElement("aside");
  side.className = "sidebar";
  side.innerHTML = '<nav aria-label="Main menu">' + links + "</nav>" +
    '<button type="button" id="logout" class="side-out">' + icon("logout") + "Log out</button>";

  var shell = document.createElement("div");
  shell.className = "shell";
  main.parentNode.insertBefore(shell, main);
  shell.appendChild(side);
  shell.appendChild(main);

  window.BizShell = { icon: icon, pages: PAGES, here: here };
})();

/* Home page link in the sidebar */
(function () {
  var S = window.BizShell;
  var out = document.getElementById("logout");
  if (!S || !out) return;
  S.homeIcon = '<svg class="ic" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>';
  var link = document.createElement("a");
  link.href = "/home";
  link.className = "side-link side-home";
  link.innerHTML = S.homeIcon + "Home page";
  var menu = document.querySelector(".sidebar nav"); menu.insertBefore(link, menu.firstChild);
})();


/* Admin link, only for administrators */
(function () {
  var S = window.BizShell;
  if (!S) return;
  fetch("/account/me")
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (me) {
      if (!me || me.role !== "admin") return;
      var current = S.here === "/admin-page";
      var nav = document.querySelector(".sidebar nav");
      if (nav) {
        var a = document.createElement("a");
        a.href = "/admin-page";
        a.className = "side-link" + (current ? " nav-current" : "");
        a.innerHTML = S.icon("user") + "Admin";
        nav.appendChild(a);
      }
      var out = document.getElementById("sheet-out");
      if (out) {
        var l = document.createElement("a");
        l.href = "/admin-page";
        l.className = "sheet-link";
        l.innerHTML = S.icon("user") + "Admin";
        out.parentNode.insertBefore(l, out);
      }
    })
    .catch(function () {});
})();
