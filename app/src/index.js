// Vermittelt zwischen Handy-App und MT5-Bot. MT5-Zugangsdaten werden nie uebertragen.
const SLOT_SEC = 900; // ein Equity-Punkt pro 15 Minuten
const RISKS = [0.25, 0.5, 1];
const NUMBERS = ["equity", "balance", "initial", "dayFloor", "myDayFloor", "totalFloor", "myTotalFloor",
  "target", "trades", "losses", "maxTrades", "dayNet", "risk"];
const POSITION = ["lots", "entry", "sl", "tp", "profit"];

const now = () => Math.floor(Date.now() / 1000);
const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const fail = (status, error) => json({ error }, status);

async function sha256(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
function newKey(prefix) {
  const raw = crypto.getRandomValues(new Uint8Array(20));
  return prefix + [...raw].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function readJson(request, limit = 8192) {
  const text = await request.text();
  if (text.length > limit) return null;
  try {
    const value = JSON.parse(text);
    return value && typeof value === "object" ? value : null;
  } catch {
    return null;
  }
}

async function pair(request, env) {
  if (!env.SETUP_CODE) return fail(503, "Auf dem Server fehlt das Secret SETUP_CODE.");
  const body = await readJson(request);
  if ((await sha256(String(body?.setupCode ?? ""))) !== (await sha256(env.SETUP_CODE)))
    return fail(403, "Der Einrichtungscode stimmt nicht.");
  const appKey = newKey("app_");
  const botKey = newKey("bot_");
  await env.DB.prepare("INSERT INTO bots (app_hash, bot_hash, created_at, risk) VALUES (?, ?, ?, 1)")
    .bind(await sha256(appKey), await sha256(botKey), now()).run();
  return json({ appKey, botKey });
}

// Nur bekannte Felder mit gueltigen Zahlen uebernehmen
function cleanSnapshot(b) {
  const out = { live: b.live === true, phase: b.phase === "funded" ? "funded" : "challenge",
    status: String(b.status ?? "").slice(0, 200), account: String(b.account ?? "").slice(-4) };
  for (const k of NUMBERS) {
    if (typeof b[k] !== "number" || !Number.isFinite(b[k])) return null;
    out[k] = b[k];
  }
  out.position = null;
  if (b.position) {
    out.position = { side: b.position.side === "sell" ? "sell" : "buy" };
    for (const k of POSITION) {
      if (typeof b.position[k] !== "number" || !Number.isFinite(b.position[k])) return null;
      out.position[k] = b.position[k];
    }
  }
  return out;
}

async function fromBot(request, env) {
  const bot = await env.DB.prepare("SELECT * FROM bots WHERE bot_hash = ?")
    .bind(await sha256(request.headers.get("x-bot-key") ?? "")).first();
  if (!bot) return new Response("DENIED", { status: 401 });
  const body = await readJson(request);
  const symbol = String(body?.symbol ?? "").slice(0, 32);
  const snap = body && cleanSnapshot(body);
  if (!snap || !symbol) return new Response("BAD", { status: 400 });

  const t = now();
  const sql = [
    env.DB.prepare("INSERT INTO charts VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET at = excluded.at, data = excluded.data")
      .bind(bot.id, symbol, t, JSON.stringify(snap)),
    env.DB.prepare("INSERT OR IGNORE INTO equity VALUES (?, ?, ?)").bind(bot.id, Math.floor(t / SLOT_SEC), snap.equity),
  ];
  const events = Array.isArray(body.events) ? body.events.slice(0, 10) : [];
  for (const text of events)
    sql.push(env.DB.prepare("INSERT INTO events (bot_id, at, symbol, text) VALUES (?, ?, ?, ?)")
      .bind(bot.id, t, symbol, String(text).slice(0, 300)));
  if (events.length)
    sql.push(env.DB.prepare("DELETE FROM events WHERE bot_id = ?1 AND id NOT IN (SELECT id FROM events WHERE bot_id = ?1 ORDER BY id DESC LIMIT 200)")
      .bind(bot.id));
  await env.DB.batch(sql);
  // Einfaches Textformat, damit der Bot kein JSON lesen muss:
  // OK;pausiert;Schliess-Nummer;Alter in Sekunden;Risiko in Tausendstel Prozent
  const age = bot.close_id ? t - bot.close_at : 999999;
  return new Response(["OK", bot.paused, bot.close_id, age, Math.round(bot.risk * 1000)].join(";"));
}

async function appBot(request, env) {
  const key = (request.headers.get("authorization") ?? "").replace(/^Bearer /, "");
  return env.DB.prepare("SELECT * FROM bots WHERE app_hash = ?").bind(await sha256(key)).first();
}

async function state(bot, env) {
  const [charts, equity, events] = await env.DB.batch([
    env.DB.prepare("SELECT symbol, at, data FROM charts WHERE bot_id = ? ORDER BY symbol DESC").bind(bot.id),
    env.DB.prepare("SELECT slot, equity FROM equity WHERE bot_id = ? ORDER BY slot DESC LIMIT 2900").bind(bot.id),
    env.DB.prepare("SELECT id, at, symbol, text FROM events WHERE bot_id = ? ORDER BY id DESC LIMIT 60").bind(bot.id),
  ]);
  return json({
    now: now(), paused: !!bot.paused, risk: bot.risk,
    charts: charts.results.map((c) => ({ symbol: c.symbol, at: c.at, ...JSON.parse(c.data) })),
    equity: equity.results.reverse().map((e) => [e.slot * SLOT_SEC, e.equity]),
    events: events.results,
  });
}

async function control(request, bot, env) {
  const body = await readJson(request);
  const set = (sql, ...args) => env.DB.prepare(`UPDATE bots SET ${sql} WHERE id = ?`).bind(...args, bot.id).run();
  if (body?.action === "pause") await set("paused = 1");
  else if (body?.action === "resume") await set("paused = 0");
  // Schliessen pausiert auch, sonst koennte der Bot gleich wieder einsteigen
  else if (body?.action === "close") await set("close_id = close_id + 1, close_at = ?, paused = 1", now());
  else if (body?.action === "risk" && RISKS.includes(body.value)) await set("risk = ?", body.value);
  else return fail(400, "Unbekannter Befehl.");
  return json({ ok: true });
}

export default {
  async fetch(request, env) {
    const route = `${request.method} ${new URL(request.url).pathname}`;
    try {
      if (route === "POST /api/pair") return await pair(request, env);
      if (route === "POST /api/bot") return await fromBot(request, env);
      if (route === "GET /api/state" || route === "POST /api/control" || route === "DELETE /api/connection") {
        const bot = await appBot(request, env);
        if (!bot) return fail(401, "Diese Verbindung gibt es nicht mehr.");
        if (route === "GET /api/state") return await state(bot, env);
        if (route === "POST /api/control") return await control(request, bot, env);
        await env.DB.batch(["charts", "equity", "events"].map((t) => env.DB.prepare(`DELETE FROM ${t} WHERE bot_id = ?`).bind(bot.id))
          .concat(env.DB.prepare("DELETE FROM bots WHERE id = ?").bind(bot.id)));
        return json({ ok: true });
      }
      return fail(404, "Nicht gefunden.");
    } catch (err) {
      console.error(err);
      return fail(500, "Serverfehler. Bitte gleich noch einmal versuchen.");
    }
  },
};
