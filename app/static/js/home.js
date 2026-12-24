(function () {
  document.documentElement.classList.add("js");
  var items = document.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window)) {
    items.forEach(function (el) { el.classList.add("in"); });
    return;
  }
  var seen = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add("in");
        seen.unobserve(entry.target);
      }
    });
  }, { threshold: 0.15 });
  items.forEach(function (el, i) {
    el.style.transitionDelay = ((i % 4) * 80) + "ms";
    seen.observe(el);
  });
})();

/* hero motion: numbers count up from zero */
(function () {
  var a = document.getElementById("n1");
  var b = document.getElementById("n2");
  if (!a || !b) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var start = Date.now();
  var timer = setInterval(function () {
    var p = Math.min(1, (Date.now() - start) / 1400);
    var e = 1 - Math.pow(1 - p, 3);
    a.textContent = "PKR " + (14.5 * e).toFixed(1) + "M";
    b.textContent = "+" + (8.2 * e).toFixed(1) + "%";
    if (p >= 1) clearInterval(timer);
  }, 30);
})();

/* changing word in the headline */
(function () {
  var rw = document.getElementById("rw");
  if (!rw) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var words = ["sales", "best products", "busiest days", "growth"];
  var i = 0;
  setInterval(function () {
    rw.classList.add("out");
    setTimeout(function () {
      i = (i + 1) % words.length;
      rw.textContent = words[i];
      rw.classList.remove("out");
    }, 300);
  }, 2400);
})();

/* event badge: the next Pakistani event, read from the calendar */
(function () {
  var chip = document.getElementById("event-badge");
  if (!chip) return;
  fetch("/calendar/next")
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (e) {
      if (!e) return;
      var text;
      if (e.ongoing) text = e.name + " is on, " + (e.days === 0 ? "last day today" : e.days + " days left");
      else if (e.days === 0) text = "Today: " + e.name;
      else if (e.days === 1) text = e.name + " tomorrow";
      else text = e.name + " in " + e.days + " days";
      chip.textContent = text;
      if (e.approximate) chip.title = "Islamic dates can move by a day with moon sighting";
      chip.classList.toggle("today", e.days === 0 && !e.ongoing);
      chip.classList.toggle("ongoing", !!e.ongoing);
      chip.hidden = false;
    })
    .catch(function () {});
})();
