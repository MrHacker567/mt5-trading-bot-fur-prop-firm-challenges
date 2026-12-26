// Startet den Worker lokal und prueft Server und Bot zusammen: npm test
import { spawn, spawnSync, execSync } from "node:child_process";
import { mkdtempSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const dir = mkdtempSync(join(tmpdir(), "propguard-")), port = 8799, url = `http://127.0.0.1:${port}`;
execSync(`npx wrangler d1 migrations apply propguard --local --persist-to ${dir}`, { stdio: "pipe" });
const server = spawn("npx", ["wrangler", "dev", "--port", port, "--persist-to", dir, "--var", "SETUP_CODE:geheim"], { stdio: "pipe", detached: true });
let bad = 0;
const ck = (ok, name) => { console.log(ok ? "OK  " : "FAIL", name); if (!ok) bad++; };
const call = async (method, path, body, headers = {}) => {
  const r = await fetch(url + path, { method, headers, body: body && JSON.stringify(body) });
  const text = await r.text();
  try { return { s: r.status, b: JSON.parse(text) }; } catch { return { s: r.status, b: text }; }
};
try {
  for (let i = 0; ; i++) { try { await fetch(url); break; } catch { if (i > 60) throw new Error("Server startet nicht"); await new Promise((r) => setTimeout(r, 500)); } }
  ck((await call("POST", "/api/pair", { setupCode: "falsch" })).s === 403, "falscher Einrichtungscode abgelehnt");
  const { b: k } = await call("POST", "/api/pair", { setupCode: "geheim" });
  const app = { authorization: `Bearer ${k.appKey}` };
  ck((await call("GET", "/api/state")).s === 401, "ohne Schluessel kein Zugriff");
  ck((await call("GET", "/api/state", null, { authorization: `Bearer ${k.botKey}` })).s === 401, "Bot-Schluessel kann die App nicht steuern");
  ck((await call("POST", "/api/bot", {}, { "x-bot-key": k.appKey })).s === 401, "App-Schluessel ist kein Bot-Schluessel");
  ck((await call("POST", "/api/bot", { symbol: "X", equity: "viel" }, { "x-bot-key": k.botKey })).s === 400, "kaputte Daten abgelehnt");
  ck((await call("POST", "/api/control", { action: "risk", value: 5 }, app)).s === 400, "5 % Risiko abgelehnt");
  ck((await call("GET", "/", null)).s === 200, "App wird ausgeliefert");
  if (existsSync("../tests/build/harness")) {
    const out = spawnSync("./build/harness", ["data/btc/m5.csv", "check", "0.0003", "2", "0", "1", "0.5"], { cwd: "../tests", env: { ...process.env, APP_URL: url, APP_KEY: k.appKey, BOT_KEY: k.botKey } }).stdout.toString();
    out.split("\n").filter((l) => /^(OK|FAIL)/.test(l)).forEach((l) => ck(l.startsWith("OK"), "Bot-Code, " + l.slice(5)));
    const { b: st } = await call("GET", "/api/state", null, app);
    ck(st.charts[0]?.position?.side === "sell" && st.charts[0].equity > 0, "App sieht Konto und Short-Position");
    ck(st.events[0]?.text === 'Test "Anfuehrung" \\ Ende', "Sonderzeichen kommen richtig an");
  } else console.log("UEBERSPRUNGEN: Bot-Test, erst tests/run.sh ausfuehren");
  const other = (await call("POST", "/api/pair", { setupCode: "geheim" })).b;
  ck((await call("GET", "/api/state", null, { authorization: `Bearer ${other.appKey}` })).b.charts.length === 0, "zweite Verbindung sieht fremdes Konto nicht");
  await call("DELETE", "/api/connection", null, app);
  ck((await call("GET", "/api/state", null, app)).s === 401, "Trennen loescht den Zugang");
} finally { process.kill(-server.pid); }
process.exit(bad ? 1 : 0);
