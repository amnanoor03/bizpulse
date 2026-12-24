(function () {
  var here = window.location.pathname;
  document.querySelectorAll("a.nav-link").forEach(function (link) {
    if (link.getAttribute("href") === here) {
      link.classList.add("nav-current");
      link.setAttribute("aria-current", "page");
    }
  });
})();
