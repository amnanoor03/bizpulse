const messageBox = document.getElementById("message");
const content = document.getElementById("content");

function showMessage(text, kind) {
  // textContent (not innerHTML) so server text can never run as HTML
  messageBox.textContent = text;
  messageBox.className = "message " + kind; // kind: "ok" or "error"
}

function pkr(value) {
  return "PKR " + Math.round(value).toLocaleString("en-US");
}

async function getJson(url) {
  const response = await fetch(url);
  if (response.status === 401) {
    window.location.href = "/"; // not logged in, or the 24-hour token expired
    throw new Error("not signed in");
  }
  return response.json();
}

function showCards(f) {
  document.getElementById("f-model").textContent = f.model;
  document.getElementById("f-accuracy").textContent = f.accuracy + "%";
  document.getElementById("f-baseline").textContent =
    "Simple baseline (same as last week): " + f.baseline_accuracy + "%";
  document.getElementById("f-total").textContent = pkr(f.forecast_total);
  document.getElementById("f-peak").textContent =
    new Date(f.peak_day.date + "T00:00:00").toLocaleDateString("en-GB",
      { weekday: "long", day: "numeric", month: "short" }) + " (" + pkr(f.peak_day.revenue) + ")";

  document.getElementById("f-note").textContent = f.baseline_used
    ? "No model beat the simple baseline on your past data, so the baseline is used. " +
      "Accuracy is 100 minus the average error (WMAPE), measured on your own past days."
    : "Accuracy is 100 minus the average error (WMAPE), measured by hiding 30 past days at a time " +
      "and forecasting them. The shaded band is where most past days landed (10th to 90th percentile).";
}

function showChart(f) {
  const config = { responsive: true, displayModeBar: false };
  const hDates = f.history.map((p) => p.date);
  const fDates = f.forecast.map((p) => p.date);

  const lastHistory = f.history[f.history.length - 1];
  const bridge = (values) => [lastHistory.revenue].concat(values); // joins the two lines

  const traces = [
    {
      x: fDates.concat(fDates.slice().reverse()),
      y: f.forecast.map((p) => p.upper).concat(f.forecast.map((p) => p.lower).reverse()),
      fill: "toself",
      fillcolor: "rgba(234, 122, 26, 0.18)",
      line: { color: "transparent" },
      hoverinfo: "skip",
      name: "Likely range",
      type: "scatter",
    },
    {
      x: hDates,
      y: f.history.map((p) => p.revenue),
      type: "scatter",
      mode: "lines",
      line: { color: "#2E75B6" },
      name: "History",
    },
    {
      x: [lastHistory.date].concat(fDates),
      y: bridge(f.forecast.map((p) => p.predicted)),
      type: "scatter",
      mode: "lines",
      line: { color: "#EA7A1A", dash: "dash" },
      name: "Forecast",
    },
  ];

  Plotly.newPlot(
    "chart-forecast",
    traces,
    {
      margin: { t: 10, r: 10, b: 40, l: 70 },
      yaxis: { title: "PKR per day", rangemode: "tozero" },
      legend: { orientation: "h", y: -0.2 },
    },
    config
  );
}

async function init() {
  const me = await getJson("/auth/me");
  document.getElementById("greeting").textContent = "Welcome, " + me.business_name;

  const f = await getJson("/forecast");
  if (!f.has_forecast) {
    content.hidden = true;
    showMessage(f.message, "ok");
    return;
  }
  content.hidden = false; // show before drawing, so Plotly can measure the space
  showCards(f);
  showChart(f);
}

document.getElementById("logout").addEventListener("click", async () => {
  await fetch("/auth/logout", { method: "POST" });
  window.location.href = "/";
});

init().catch((error) => {
  if (error.message !== "not signed in") showMessage("Could not load the forecast.", "error");
});