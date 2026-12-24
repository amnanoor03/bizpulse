(function () {
  var S = window.BizShell;
  if (!S) return;

  function link(p, extra) {
    var cur = p[0] === S.here;
    return '<a href="' + p[0] + '" class="' + (extra || "") + (cur ? " nav-current" : "") + '"' +
      (cur ? ' aria-current="page"' : "") + ">" + S.icon(p[2]) + (p[1] === "Upload data" ? "Upload" : p[1]) + "</a>";
  }

  var bar = document.createElement("nav");
  bar.className = "bottombar";
  bar.setAttribute("aria-label", "Main menu (phone)");
  var moreIsCurrent = S.pages.slice(4).some(function (p) { return p[0] === S.here; });
  bar.innerHTML =
    S.pages.slice(0, 4).map(function (p) { return link(p, "tab-link"); }).join("") +
    '<button type="button" id="more-btn" class="' + (moreIsCurrent ? "nav-current" : "") +
    '" aria-expanded="false" aria-controls="more-sheet">' + S.icon("more") + "More</button>";

  var sheet = document.createElement("div");
  sheet.className = "more-sheet";
  sheet.id = "more-sheet";
  sheet.hidden = true;
  sheet.innerHTML =
    S.pages.slice(4).map(function (p) { return link(p, "sheet-link"); }).join("") +
    '<button type="button" id="sheet-out">' + S.icon("logout") + "Log out</button>";

  document.body.appendChild(bar);
  document.body.appendChild(sheet);

  var more = document.getElementById("more-btn");
  function closeSheet() {
    sheet.hidden = true;
    more.setAttribute("aria-expanded", "false");
  }
  more.addEventListener("click", function (event) {
    event.stopPropagation();
    var opening = sheet.hidden;
    sheet.hidden = !opening;
    more.setAttribute("aria-expanded", String(opening));
  });
  document.addEventListener("click", closeSheet);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") closeSheet();
  });
  document.getElementById("sheet-out").addEventListener("click", async function () {
    try { await fetch("/auth/logout", { method: "POST" }); } catch (error) {}
    window.location.href = "/";
  });
})();

/* Home page link in the More menu */
(function () {
  var S = window.BizShell;
  var out = document.getElementById("sheet-out");
  if (!S || !S.homeIcon || !out) return;
  var link = document.createElement("a");
  link.href = "/home";
  link.className = "sheet-link";
  link.innerHTML = S.homeIcon + "Home page";
  out.parentNode.insertBefore(link, out);
})();
