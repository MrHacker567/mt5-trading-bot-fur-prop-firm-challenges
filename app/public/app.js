const $ = (s) => document.querySelector(s);
const view = $("#view");
const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* privater Modus */ } },
};
let appKey = store.get("appKey");
let demo = false, tab = "live", data = null, offline = false, loading = false, lastHtmlKey = "";

const money = (n, sign) => new Intl.NumberFormat("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2, signDisplay: sign ? "exceptZero" : "auto" }).format(n);
const pct = (n) => new Intl.NumberFormat("de-DE", { maximumFractionDigits: 2 }).format(n) + " %";
const when = (t) => new Date(t * 1000).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });

// Baut Elemente ohne innerHTML, damit Texte vom Server nie als Code laufen
function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "style") for (const [a, b] of Object.entries(v)) el.style.setProperty(a, b);
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat().filter((x) => x != null && x !== false));
  return el;
}
function svg(tag, props, ...kids) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(props)) el.setAttribute(k, v);
  el.append(...kids);
  return el;
}

let toastTimer;
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").classList.add("on");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("on"), 3000);
}
function ask(title, text, yes) {
  const d = $("#confirm");
  $("#confirm-title").textContent = title;
  $("#confirm-text").textContent = text;
  $("#confirm-yes").textContent = yes;
  d.returnValue = "no";
  d.showModal();
  return new Promise((done) => d.addEventListener("close", () => done(d.returnValue === "yes"), { once: true }));
}

async function api(method, path, body, key = appKey) {
  let res;
  try {
    res = await fetch(path, { method, headers: { "content-type": "application/json", authorization: `Bearer ${key}` }, body: body && JSON.stringify(body), signal: AbortSignal.timeout(10000) });
  } catch {
    throw Object.assign(new Error("Keine Verbindung zum Server."), { status: 0 });
  }
  const out = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(out.error || "Der Server antwortet nicht richtig."), { status: res.status });
  return out;
}

async function refresh() {
  if (demo || !appKey || loading || document.hidden) return;
  loading = true;
  try {
    data = await api("GET", "/api/state");
    offline = false;
  } catch (e) {
    if (e.status === 401) { disconnectLocal(); toast(e.message); } else offline = true;
  }
  loading = false;
  render();
}
function disconnectLocal() {
  appKey = null; data = null; demo = false; tab = "live";
  store.set("appKey", null); store.set("botKey", null);
}
async function send(body, done) {
  if (demo) {
    if (body.action === "risk") data.risk = body.value;
    else data.paused = body.action !== "resume";
    if (body.action === "close") data.charts.forEach((c) => { if (c.position) Object.assign(c, { position: null, status: "In der App geschlossen" }); });
    toast(done + " (Beispiel)");
    return render();
  }
  try {
    await api("POST", "/api/control", body);
    toast(done);
    await refresh();
  } catch (e) { toast(e.message); }
}

// Kontowerte kommen von dem Chart, der sich zuletzt gemeldet hat
const latest = () => data.charts.reduce((a, b) => (!a || b.at > a.at ? b : a), null);

/* ---------- Ansichten ---------- */
function corridor(c) {
  const lo = c.totalFloor - (c.target - c.totalFloor) * 0.08;
  const hi = c.phase === "challenge" ? Math.max(c.target, c.equity) : Math.max(c.equity, c.initial) + (c.initial - lo) * 0.3;
  const pos = (v) => Math.min(100, Math.max(0, ((v - lo) / (hi - lo)) * 100));
  const marks = [
    { v: c.equity, t: "Jetzt", cls: "now" },
    c.phase === "challenge" && { v: c.target, t: "Ziel" },
    { v: c.totalFloor, t: "Gesamtlimit" },
    { v: c.dayFloor, t: "Tageslimit" },
  ].filter(Boolean);
  // Beschriftungen auseinanderschieben, wenn Werte dicht beieinander liegen
  const H = 300, gap = 24;
  const labels = marks.map((m) => ({ ...m, y: H - (pos(m.v) / 100) * H })).sort((a, b) => a.y - b.y);
  let prev = -gap / 2;
  for (const l of labels) { l.ly = Math.max(l.y, prev + gap); prev = l.ly; }
  let next = H + gap / 2;
  for (const l of [...labels].reverse()) { l.ly = Math.min(l.ly, next - gap); next = l.ly; }
  return h("div", { class: "corridor", role: "img", "aria-label": marks.map((m) => `${m.t} ${money(m.v)}`).join(", ") },
    h("div", { class: "lane" },
      h("div", { class: "fill", style: { transform: `scaleY(${pos(c.equity) / 100})` } }),
      h("div", { class: "forbidden", style: { height: pos(c.totalFloor) + "%" } })),
    labels.map((l) => h("div", { class: "mark " + (l.cls || ""), style: { top: l.y + "px", right: "auto", width: "72px" } },
      h("span", { style: { left: "88px", right: "auto", width: "calc(min(100vw, 560px) - 128px)", transform: `translateY(calc(-50% + ${l.ly - l.y}px))` } }, h("b", {}, l.t), money(l.v)))));
}

function status(c) {
  if (offline) return ["bad", "App offline"];
  if (!c) return ["soft", "Wartet auf den Bot"];
  if (data.now - c.at > 60) return ["bad", "Bot offline"];
  if (data.paused) return ["bad", "Pausiert"];
  return c.live ? ["good", "Handelt"] : ["soft", "Nur Signale"];
}

function liveView() {
  if (!data) return [h("h1", {}, offline ? "Keine Verbindung" : "Lädt"), offline ? h("p", { class: "note" }, "Der Server ist nicht erreichbar. Die App versucht es weiter.") : [h("div", { class: "skel" }), h("div", { class: "skel tall" })]].flat();
  const c = latest();
  const [cls, text] = status(c);
  const top = h("div", { class: "top" }, h("span", { class: "state " + cls }, h("i"), text),
    c && h("span", { class: "soft" }, `Konto …${c.account} · ${c.phase === "funded" ? "Funded" : "Challenge"}`));
  if (!c) return [top, h("h1", { style: { "margin-top": "24px" } }, "Der Bot hat sich noch nicht gemeldet"),
    h("p", { class: "soft", style: { "margin-top": "12px" } }, "Trage den Bot-Schlüssel in MT5 ein. Sobald der Bot läuft, erscheint hier dein Konto."),
    h("button", { class: "btn main wide", style: { "margin-top": "24px" }, onclick: () => go("setup") }, "Bot-Schlüssel anzeigen")];
  const stale = data.now - c.at > 60;
  return [top,
    stale && h("p", { class: "note" }, `Letzte Meldung: ${when(c.at)}. Prüfe, ob MT5 auf deinem PC oder VPS läuft. Stop Loss und Take Profit liegen beim Broker und gelten weiter.`),
    h("h1", { class: "label soft" }, "Equity"), h("p", { class: "equity" }, money(c.equity)),
    h("p", { class: "day" }, h("span", { class: c.dayNet > 0 ? "good" : c.dayNet < 0 ? "bad" : "" }, money(c.dayNet, true)), h("span", { class: "soft" }, " heute realisiert")),
    corridor(c),
    h("div", { class: "row", style: { "margin-top": "28px" } },
      data.paused
        ? h("button", { class: "btn main", id: "resume", onclick: () => send({ action: "resume" }, "Bot läuft weiter") }, "Fortsetzen")
        : h("button", { class: "btn main", id: "pause", onclick: () => send({ action: "pause" }, "Keine neuen Trades") }, "Pausieren"),
      data.charts.some((x) => x.position) && h("button", { class: "btn danger", id: "close", onclick: async () => {
        if (await ask("Position schließen?", "Der Bot schließt seine offene Position zum aktuellen Kurs und pausiert danach.", "Schließen")) send({ action: "close" }, "Schließen angefordert");
      } }, "Position schließen")),
    h("section", {}, data.charts.map((x) => h("div", { class: "chart" },
      h("div", { class: "chart-head" }, h("h2", {}, x.symbol), h("span", { class: "soft" }, x.position ? (x.position.side === "buy" ? "Long " : "Short ") + money(x.position.lots) + " Lots" : "Keine Position")),
      h("dl", {},
        x.position && [["Gewinn", money(x.position.profit, true)], ["Einstieg", money(x.position.entry)], ["Stop Loss", money(x.position.sl)], ["Take Profit", x.position.tp ? money(x.position.tp) : "keiner"]].map(([a, b]) => h("div", {}, h("dt", {}, a), h("dd", {}, b))),
        h("div", {}, h("dt", {}, "Status"), h("dd", {}, x.status || "Bereit")))))),
    h("section", {}, h("h2", {}, "Heute"), h("dl", {},
      h("div", {}, h("dt", {}, "Trades"), h("dd", {}, `${c.trades} von ${c.maxTrades}`)),
      h("div", {}, h("dt", {}, "Verluste"), h("dd", {}, String(c.losses))))),
    h("section", {}, h("h2", {}, "Höchstes Risiko pro Trade"),
      h("div", { class: "seg", role: "group", "aria-label": "Risiko pro Trade" }, [0.25, 0.5, 1].map((r) =>
        h("button", { id: "risk" + r * 1000, "aria-pressed": String(data.risk === r), onclick: () => send({ action: "risk", value: r }, `Risiko: ${pct(r)}`) }, pct(r)))),
      h("p", { class: "soft", style: { "margin-top": "10px", "font-size": "15px" } }, `Aktiv im Bot: ${pct(c.risk)}. Mehr als in MT5 eingestellt geht nicht.`)),
  ];
}

function logView() {
  const e = data?.equity ?? [];
  let curve = h("p", { class: "soft", style: { "margin-top": "12px" } }, "Die Kurve startet, sobald der Bot eine Weile läuft.");
  if (e.length > 1) {
    const v = e.map((x) => x[1]), lo = Math.min(...v), hi = Math.max(...v), span = hi - lo || 1, t0 = e[0][0], tw = e.at(-1)[0] - t0 || 1;
    const d = e.map(([t, y], i) => `${i ? "L" : "M"}${(((t - t0) / tw) * 100).toFixed(2)} ${(100 - ((y - lo) / span) * 100).toFixed(2)}`).join("");
    curve = h("div", {}, h("div", { class: "axis" }, h("span", {}, `Höchster Stand ${money(hi)}`)),
      svg("svg", { class: "curve", viewBox: "0 0 100 100", preserveAspectRatio: "none", role: "img", "aria-label": `Equity von ${money(v[0])} bis ${money(v.at(-1))}` },
        svg("line", { x1: 0, x2: 100, y1: 0, y2: 0 }), svg("line", { x1: 0, x2: 100, y1: 100, y2: 100 }), svg("path", { d })),
      h("div", { class: "axis" }, h("span", {}, `Tiefster Stand ${money(lo)}`)),
      h("div", { class: "axis" }, h("span", {}, when(t0)), h("span", {}, when(e.at(-1)[0]))));
  }
  return [h("h1", {}, "Verlauf"), h("section", {}, h("h2", {}, "Equity"), curve),
    h("section", {}, h("h2", {}, "Ereignisse"), data?.events.length
      ? h("ul", { class: "log" }, data.events.map((x) => h("li", {}, h("time", { datetime: new Date(x.at * 1000).toISOString() }, `${when(x.at)} · ${x.symbol}`), x.text)))
      : h("p", { class: "soft", style: { "margin-top": "12px" } }, "Noch keine Signale oder Trades."))];
}

function setupView() {
  const botKey = store.get("botKey");
  return [h("h1", {}, "Verbindung"),
    demo ? h("p", { class: "note" }, "Du siehst Beispieldaten. Verbinde deinen Bot, um dein eigenes Konto zu sehen.") : [
      h("section", {}, h("h2", {}, "Bot-Schlüssel"),
        botKey ? [h("code", { class: "key" }, botKey),
          h("button", { class: "btn main wide", onclick: () => navigator.clipboard.writeText(botKey).then(() => toast("Kopiert"), () => toast("Bitte von Hand kopieren")) }, "Schlüssel kopieren")]
          : h("p", { class: "soft" }, "Der Schlüssel ist nur auf dem Gerät gespeichert, mit dem du verbunden hast.")),
      h("section", {}, h("h2", {}, "In MT5 eintragen"), h("ol", {},
        h("li", {}, "Extras, Optionen, Expert Advisors öffnen."),
        h("li", {}, "WebRequest erlauben und diese Adresse hinzufügen: ", h("code", { class: "key" }, location.origin)),
        h("li", {}, "Beim Bot InpAppUrl mit dieser Adresse und InpAppKey mit dem Bot-Schlüssel ausfüllen."),
        h("li", {}, "Das auf dem US100-Chart machen, auf Wunsch auch auf XAUUSD und BTCUSD (dort nur Signale).")),
        h("p", { class: "soft", style: { "margin-top": "12px" } }, "Dein MT5-Passwort gehört nur in MT5, nie in diese App."))],
    h("section", {}, h("button", { class: "btn danger wide", onclick: async () => {
      if (demo) { disconnectLocal(); return render(); }
      if (!(await ask("Verbindung trennen?", "Verlauf und Schlüssel werden gelöscht. Der Bot läuft in MT5 weiter, aber ohne App.", "Trennen"))) return;
      try { await api("DELETE", "/api/connection"); disconnectLocal(); toast("Getrennt"); render(); } catch (e) { toast(e.message); }
    } }, demo ? "Beispiel beenden" : "Verbindung trennen"))].flat();
}

function welcomeView() {
  const err = h("p", { class: "error", id: "err", role: "alert" });
  const input = h("input", { id: "code", type: "password", autocomplete: "off", required: true, "aria-describedby": "err" });
  const btn = h("button", { class: "btn main wide" }, "Bot verbinden");
  return [h("h1", { style: { "margin-top": "12vh" } }, "Dein Konto im Blick"),
    h("p", { class: "soft", style: { margin: "12px 0 32px" } }, "Abstand zum Limit sehen, Bot pausieren, Position schließen."),
    h("form", { onsubmit: async (ev) => {
      ev.preventDefault(); err.textContent = ""; btn.disabled = true; btn.textContent = "Verbindet";
      try {
        const k = await api("POST", "/api/pair", { setupCode: input.value }, "");
        appKey = k.appKey; store.set("appKey", k.appKey); store.set("botKey", k.botKey);
        go("setup"); refresh();
      } catch (e) { err.textContent = e.message; btn.disabled = false; btn.textContent = "Bot verbinden"; input.focus(); }
    } }, h("label", { for: "code" }, "Einrichtungscode"), input, err, btn),
    h("button", { class: "btn wide", style: { "margin-top": "12px" }, onclick: startDemo }, "Beispiel ansehen")];
}

function startDemo() {
  const t = Math.floor(Date.now() / 1000);
  const base = { at: t, live: false, phase: "challenge", account: "0000", equity: 5068.4, balance: 5046.1, initial: 5000, dayFloor: 4896.1, myDayFloor: 4996.1, totalFloor: 4768.4, myTotalFloor: 4818.4, target: 5255, trades: 1, losses: 0, maxTrades: 2, dayNet: 0, risk: 0.95 };
  demo = true;
  data = { now: t, paused: false, risk: 1, charts: [
    { symbol: "XAUUSD", ...base, status: "Position offen", position: { side: "buy", lots: 0.02, entry: 3614.2, sl: 3602.9, tp: 3636.8, profit: 22.3 } },
    { symbol: "US100", ...base, status: "Kurs in der Noise Area, kein Trade", position: null }],
    equity: Array.from({ length: 60 }, (_, i) => [t - (60 - i) * 14400, 5000 + i * 1.15 + Math.sin(i / 3) * 21]),
    events: [{ id: 2, at: t - 1500, symbol: "XAUUSD", text: "BUY 0.02 Lots, Entry 3614.20, SL 3602.90, TP 3636.80" }, { id: 1, at: t - 90000, symbol: "XAUUSD", text: "Position geschlossen: +46.10" }] };
  go("live");
}

function go(t) { tab = t; lastHtmlKey = ""; render(); scrollTo(0, 0); }
function render() {
  const on = demo || !!appKey;
  $("#tabs").hidden = !on;
  document.querySelectorAll("#tabs button").forEach((b) => b.dataset.tab === tab ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  // Nur neu zeichnen, wenn sich etwas geaendert hat: Eingaben, Fokus und Auswahl bleiben erhalten
  const key = !on ? "welcome" : tab === "setup" ? "setup" + demo : JSON.stringify([tab, offline, data && { ...data, now: latest() && data.now - latest().at > 60, charts: data.charts.map(({ at, ...c }) => c) }]);
  if (key === lastHtmlKey) return;
  lastHtmlKey = key;
  const focus = document.activeElement?.id, old = view.querySelector(".fill")?.style.transform;
  view.replaceChildren(...(!on ? welcomeView() : { live: liveView, log: logView, setup: setupView }[tab]()).filter(Boolean));
  if (focus && focus !== "view") document.getElementById(focus)?.focus({ preventScroll: true });
  const fill = view.querySelector(".fill");
  if (fill && old && old !== fill.style.transform) { const to = fill.style.transform; fill.style.transform = old; fill.getBoundingClientRect(); fill.style.transform = to; }
}

$("#tabs").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) go(b.dataset.tab); });
document.addEventListener("visibilitychange", refresh);
setInterval(refresh, 5000);
render();
refresh();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
