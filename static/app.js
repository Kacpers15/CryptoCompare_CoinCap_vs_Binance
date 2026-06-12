const API = "";
let token = localStorage.getItem("token") || null;
let authMode = "login";
let lastResult = null;
let chart = null;

const $ = (id) => document.getElementById(id);

function headers(json = true) {
  const h = {};
  if (json) h["Content-Type"] = "application/json";
  if (token) h["Authorization"] = `Bearer ${token}`;
  return h;
}

function setMsg(el, text, ok = false) {
  el.textContent = text || "";
  el.className = "msg " + (text ? (ok ? "ok" : "error") : "");
}

// ---------- AUTH ----------
document.querySelectorAll(".tab").forEach((t) =>
  t.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    authMode = t.dataset.tab;
    $("auth-submit").textContent = authMode === "login" ? "Zaloguj" : "Zarejestruj";
    setMsg($("auth-msg"), "");
  })
);

$("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const username = $("username").value.trim();
  const password = $("password").value;

  try {
    if (authMode === "register") {
      const r = await fetch(`${API}/auth/register`, {
        method: "POST",
        headers: headers(),
        body: JSON.stringify({ username, password }),
      });
      if (!r.ok) throw new Error((await r.json()).detail || "Blad rejestracji");
      setMsg($("auth-msg"), "Konto utworzone. Mozesz sie zalogowac.", true);
      return;
    }
    
    const form = new URLSearchParams({ username, password });
    const r = await fetch(`${API}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
    });
    if (!r.ok) throw new Error((await r.json()).detail || "Blad logowania");
    const data = await r.json();
    token = data.access_token;
    localStorage.setItem("token", token);
    await onLoggedIn();
  } catch (err) {
    setMsg($("auth-msg"), err.message);
  }
});

$("logout").addEventListener("click", () => {
  token = null;
  localStorage.removeItem("token");
  $("app-section").classList.add("hidden");
  $("auth-section").classList.remove("hidden");
  $("user-bar").classList.add("hidden");
});

async function onLoggedIn() {
  const r = await fetch(`${API}/auth/me`, { headers: headers() });
  if (!r.ok) {
    token = null;
    localStorage.removeItem("token");
    return;
  }
  const me = await r.json();
  $("who").textContent = me.username;
  $("user-bar").classList.remove("hidden");
  $("auth-section").classList.add("hidden");
  $("app-section").classList.remove("hidden");
  await loadAssets();
  await loadEvents();
  await loadIsolationLevels();
  await loadSaved();
}

// ---------- DICTIONARIES ----------
let assetsMap = {};

async function loadAssets() {
  const r = await fetch(`${API}/assets`);
  const assets = await r.json();
  assetsMap = Object.fromEntries(assets.map((a) => [a.id, a.symbol]));
  $("asset").innerHTML = assets
    .map((a) => `<option value="${a.id}"${a.id === "bitcoin" ? " selected" : ""}>${a.name}</option>`)
    .join("");
}

async function loadEvents() {
  const r = await fetch(`${API}/events`);
  const events = await r.json();
  $("event").innerHTML = events
    .map((e) => `<option value="${e.id}">${e.label}</option>`)
    .join("");
}

async function loadIsolationLevels() {
  const r = await fetch(`${API}/isolation-levels`);
  const levels = await r.json();
  $("isolation").innerHTML = levels
    .map((l) => `<option value="${l}"${l === "READ COMMITTED" ? " selected" : ""}>${l}</option>`)
    .join("");
}

// ---------- MODE SWITCH ----------
document.querySelectorAll('input[name="mode"]').forEach((radio) =>
  radio.addEventListener("change", () => {
    const mode = document.querySelector('input[name="mode"]:checked').value;
    $("event-mode").classList.toggle("hidden", mode !== "event");
    $("range-mode").classList.toggle("hidden", mode !== "range");
  })
);

// ---------- COMPARE ----------
$("run").addEventListener("click", async () => {
  setMsg($("compare-msg"), "Pobieranie i porownywanie danych...", true);
  const mode = document.querySelector('input[name="mode"]:checked').value;
  const asset = $("asset").value;
  const body = {
    asset,
    symbol: assetsMap[asset] || "BTCUSDT",
    interval: $("interval").value,
  };
  if (mode === "event") {
    body.event_id = $("event").value;
    body.window_days = parseInt($("window").value, 10);
  } else {
    body.start_date = $("start").value || null;
    body.end_date = $("end").value || null;
  }

  try {
    const r = await fetch(`${API}/compare`, {
      method: "POST",
      headers: headers(),
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error((await r.json()).detail || "Blad porownania");
    lastResult = await r.json();
    renderResult(lastResult);
    setMsg($("compare-msg"), "");
  } catch (err) {
    setMsg($("compare-msg"), err.message);
    $("results").classList.add("hidden");
  }
});

function statCard(k, v) {
  return `<div class="stat"><div class="k">${k}</div><div class="v">${v}</div></div>`;
}

function fmt(n) {
  if (n === null || n === undefined) return "—";
  return Number(n).toLocaleString("pl-PL", { maximumFractionDigits: 4 });
}

function formatDate(ts) {
  if (!ts) return "";
  const datePart = String(ts).split(" ")[0];
  const [y, m, d] = datePart.split("-");
  if (!y || !m || !d) return ts;
  return `${d}.${m}.${y}`;
}

function renderResult(res) {
  $("results").classList.remove("hidden");
  $("result-title").textContent =
    `${res.asset} / ${res.symbol} • ${formatDate(res.start_date)} → ${formatDate(res.end_date)}` +
    (res.event_label ? ` • ${res.event_label}` : "");

  const s = res.stats;
  const withDate = (value, dateKey, suffix = "") => {
    const date = s[dateKey];
    if (value === null || value === undefined) return "—";
    const text = fmt(value) + suffix;
    return date
      ? `${text} <span class="stat-date">(${formatDate(date)})</span>`
      : text;
  };

  $("stats").innerHTML = [
    statCard("Punktow czasowych", s.points),
    statCard("Identyczna cena", s.matched_points),
    statCard("Zgodnosc cen", s.match_rate_pct !== null ? fmt(s.match_rate_pct) + "%" : "—"),
    statCard("Sr. roznica", fmt(s.avg_abs_diff)),
    statCard("Sr. roznica %", s.avg_pct_diff !== null ? fmt(s.avg_pct_diff) + "%" : "—"),
    statCard("Min. roznica", withDate(s.min_abs_diff, "min_abs_diff_date")),
    statCard("Maks. roznica", withDate(s.max_abs_diff, "max_abs_diff_date")),
    statCard("Maks. roznica %", withDate(s.max_pct_diff, "max_pct_diff_date", "%")),
    statCard("CoinCap sr.", fmt(s.coincap_avg)),
    statCard("Binance sr.", fmt(s.binance_avg)),
  ].join("");

  const tbody = $("table").querySelector("tbody");
  tbody.innerHTML = res.series
    .map(
      (p) =>
        `<tr><td>${formatDate(p.timestamp)}</td><td>${fmt(p.coincap_price)}</td><td>${fmt(
          p.binance_price
        )}</td><td>${fmt(p.abs_diff)}</td><td>${p.pct_diff !== null ? fmt(p.pct_diff) + "%" : "—"}</td></tr>`
    )
    .join("");
  $("row-count").textContent = res.series.length;

  drawChart(res);
}

function drawChart(res) {
  const labels = res.series.map((p) => formatDate(p.timestamp));
  const cc = res.series.map((p) => p.coincap_price);
  const bn = res.series.map((p) => p.binance_price);
  if (chart) chart.destroy();
  chart = new Chart($("chart"), {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "CoinCap", data: cc, borderColor: "#6c8cff", tension: 0.25, pointRadius: 0 },
        { label: "Binance", data: bn, borderColor: "#21d4a8", tension: 0.25, pointRadius: 0 },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: "#e8ecf6" } } },
      scales: {
        x: {
          ticks: {
            color: "#9aa3c0",
            maxTicksLimit: 7,
            maxRotation: 0,
            minRotation: 0,
            autoSkip: true,
          },
          grid: { color: "#2c3454" },
        },
        y: { ticks: { color: "#9aa3c0" }, grid: { color: "#2c3454" } },
      },
    },
  });
}

// ---------- EXPORT ----------
async function downloadExport(kind) {
  const r = await fetch(`${API}/export/${kind}`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify(lastResult),
  });
  if (!r.ok) {
    setMsg($("export-msg"), "Blad eksportu");
    return;
  }
  const blob = await r.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `comparison.${kind}`;
  a.click();
  URL.revokeObjectURL(url);
  setMsg($("export-msg"), `Pobrano plik comparison.${kind}`, true);
}

$("export-json").addEventListener("click", () => downloadExport("json"));
$("export-xml").addEventListener("click", () => downloadExport("xml"));

$("save-db").addEventListener("click", async () => {
  try {
    const r = await fetch(`${API}/save`, {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({
        result: lastResult,
        isolation_level: $("isolation").value,
      }),
    });
    if (!r.ok) {
      let detail = "Blad zapisu";
      try {
        const err = await r.json();
        detail = err.detail || detail;
      } catch {
        detail = (await r.text()).slice(0, 120) || detail;
      }
      throw new Error(detail);
    }
    const saved = await r.json();
    setMsg($("export-msg"), `Zapisano w bazie (id=${saved.id}, izolacja: ${saved.isolation_level})`, true);
    await loadSaved();
  } catch (err) {
    setMsg($("export-msg"), err.message);
  }
});

// ---------- SAVED ----------
async function loadSaved() {
  const r = await fetch(`${API}/comparisons`, { headers: headers() });
  if (!r.ok) return;
  const items = await r.json();
  $("saved-list").innerHTML = items.length
    ? items
        .map(
          (i) =>
            `<li><span>#${i.id} ${i.asset}/${i.symbol} (${i.interval}) • ${i.start_date}→${i.end_date}${
              i.event_label ? " • " + i.event_label : ""
            }</span><span class="badge">${i.isolation_level}</span></li>`
        )
        .join("")
    : "<li>Brak zapisanych porownan.</li>";
}

$("refresh-saved").addEventListener("click", loadSaved);

// ---------- INIT ----------
if (token) {
  onLoggedIn();
}
