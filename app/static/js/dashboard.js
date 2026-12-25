const messageBox = document.getElementById("message");
const content = document.getElementById("content");

function showMessage(text, isError) {
  // textContent (not innerHTML) so server text can never run as HTML
  messageBox.textContent = text;
  messageBox.className = "message " + (isError ? "error" : "ok");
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

function currentQuery() {
  const params = new URLSearchParams();
  const start = document.getElementById("start").value;
  const end = document.getElementById("end").value;
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  const text = params.toString();
  return text ? "?" + text : "";
}

function showKpis(k) {
  document.getElementById("kpi-total").textContent = pkr(k.total_revenue);
  document.getElementById("kpi-top").textContent =
    k.top_product.name + " (" + k.top_product.units_sold.toLocaleString("en-US") + " units)";
  document.getElementById("kpi-avg").textContent = pkr(k.avg_order_value);

  const growth = document.getElementById("kpi-growth");
  if (k.growth_rate === null) {
    growth.textContent = "Not enough data";
    growth.className = "";
  } else {
    growth.textContent = (k.growth_rate > 0 ? "+" : "") + k.growth_rate + "%";
    growth.className = k.growth_rate >= 0 ? "positive" : "negative";
  }
}

function showCharts(c) {
  const config = { responsive: true, displayModeBar: false };

  Plotly.newPlot(
    "chart-trend",
    [{
      x: c.monthly_revenue.map((m) => m.month),
      y: c.monthly_revenue.map((m) => m.revenue),
      type: "scatter",
      mode: "lines+markers",
      line: { color: "#0F766E" },
    }],
    { margin: { t: 10, r: 10, b: 40, l: 70 }, yaxis: { title: "PKR" } },
    config
  );

  const products = [...c.product_performance].reverse(); // best product on top
  Plotly.newPlot(
    "chart-products",
    [{
      x: products.map((p) => p.revenue),
      y: products.map((p) => p.product),
      type: "bar",
      orientation: "h",
      marker: { color: "#0F766E" },
    }],
    { margin: { t: 10, r: 10, b: 40, l: 20 }, xaxis: { title: "PKR" }, yaxis: { automargin: true } },
    config
  );

  Plotly.newPlot(
    "chart-heatmap",
    [{
      z: c.heatmap.values,
      x: c.heatmap.months,
      y: c.heatmap.weekdays,
      type: "heatmap",
      colorscale: [[0, "#CCFBF1"], [1, "#0F766E"]],
      reversescale: true,
    }],
    { margin: { t: 10, r: 10, b: 40, l: 60 }, yaxis: { autorange: "reversed" } },
    config
  );
}

async function loadInsight() {
  const text = document.getElementById("insight-text");
  const meta = document.getElementById("insight-meta");
  const insight = await getJson("/insights/latest");
  if (!insight.has_insight) {
    text.textContent = insight.message;
    meta.textContent = "";
    return;
  }
  text.textContent = insight.text; // textContent, never innerHTML
  meta.textContent =
    "Written by rules (" + insight.model_used + "), " +
    insight.generated_at.replace("T", " ").slice(0, 16) + " UTC.";
}

async function loadAlerts() {
  const panel = document.getElementById("alerts");
  const list = document.getElementById("alert-list");
  const data = await getJson("/dashboard/alerts");
  list.replaceChildren();
  const items = data.alerts || [];
  if (items.length === 0) {
    const li = document.createElement("li");
    li.className = "alert-ok";
    li.textContent = "No unusual sales days found in the last 30 days of your data.";
    list.appendChild(li);
  }
  for (const a of items) {
    const li = document.createElement("li");
    li.className = "alert-" + a.kind;
    li.textContent = a.text; // textContent, never innerHTML
    list.appendChild(li);
  }
  panel.hidden = false;
}
async function load() {
  messageBox.className = "message";
  const query = currentQuery();
  const [kpis, charts] = await Promise.all([
    getJson("/dashboard/kpis" + query),
    getJson("/dashboard/charts" + query),
  ]);

  if (!kpis.has_data) {
    content.hidden = true;
    showMessage("No sales data for this period yet. Upload a sales file to see your dashboard.", false);
    return;
  }
  content.hidden = false; // show before drawing, so Plotly can measure the space
  showKpis(kpis);
  showCharts(charts);
  loadInsight().catch(() => {});
  loadAlerts().catch(() => {});
}

async function init() {
  const me = await getJson("/auth/me");
  document.getElementById("greeting").textContent = "Welcome, " + me.business_name;
  await load();
}

document.getElementById("apply").addEventListener("click", () => {
  load().catch(() => showMessage("Could not load the dashboard.", true));
});
document.getElementById("clear").addEventListener("click", () => {
  document.getElementById("start").value = "";
  document.getElementById("end").value = "";
  load().catch(() => showMessage("Could not load the dashboard.", true));
});
document.getElementById("logout").addEventListener("click", async () => {
  await fetch("/auth/logout", { method: "POST" });
  window.location.href = "/";
});

document.getElementById("insight-refresh").addEventListener("click", async () => {
  const button = document.getElementById("insight-refresh");
  button.disabled = true;
  document.getElementById("insight-text").textContent = "Updating (a few seconds)...";
  try {
    const response = await fetch("/insights/refresh", { method: "POST" });
    if (response.status === 429) {
      const data = await response.json().catch(() => ({}));
      await loadInsight();
      document.getElementById("insight-meta").textContent = data.detail || "You can refresh the insight 3 times a day.";
      return;
    }
    await loadInsight();
  } catch (error) {
    document.getElementById("insight-text").textContent = "Could not update the insight.";
  } finally {
    button.disabled = false;
  }
});

init().catch((error) => {
  if (error.message !== "not signed in") showMessage("Could not load the dashboard.", true);
});

