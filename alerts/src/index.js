// Vacuum Pack Tracker alerts service.
//
// What it holds for each phone: its use-by dates, the address its notifications go to,
// its time zone, and its alert settings. Never names, photos, or notes.
//
// What it does: once an hour it looks for phones whose morning or evening it is, and if
// one has something due it sends that phone a nudge with nothing in it. The phone writes
// the notification's wording itself.

const PUSH_HOSTS = [/^fcm\.googleapis\.com$/, /(^|\.)push\.services\.mozilla\.com$/, /(^|\.)notify\.windows\.com$/, /(^|\.)push\.apple\.com$/];
const MAX_BODY = 60000, MAX_DATES = 3000, MAX_PER_RUN = 22;
export const SLOT_HOUR = { am: 8, pm: 18 };
const LEADS = [0, 3, 7];
const ID = /^[A-Za-z0-9_-]{22,64}$/, DATE = /^\d{4}-\d{2}-\d{2}$/;

export function b64u(buf) {
  const b = buf instanceof ArrayBuffer ? new Uint8Array(buf) : buf;
  let s = "";
  for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
const enc = (s) => new TextEncoder().encode(s);

// The date, hour, and weekday (0 is Sunday) in a time zone at a moment.
// Formatters are slow to make, and a free run has 10 ms of computing time, so each zone's is made once and kept.
const FMT = new Map();
function fmt(tz) {
  if (!FMT.has(tz)) FMT.set(tz, new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23", weekday: "short" }));
  return FMT.get(tz);
}
export function localParts(tz, now) {
  const f = fmt(tz);
  const p = {};
  for (const x of f.formatToParts(now)) p[x.type] = x.value;
  return { date: `${p.year}-${p.month}-${p.day}`, hour: Number(p.hour) % 24, weekday: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(p.weekday) };
}
export function dayDiff(a, b) {
  const u = (s) => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10));
  return Math.round((u(a) - u(b)) / 86400000);
}
// Whether a phone should be nudged today. Coming up: when something enters the lead time, and
// again on its day. Past date: on Mondays, while anything is past its date.
export function shouldAlert(rec, today, weekday) {
  let coming = false, past = false;
  for (const d of rec.dates) {
    const n = dayDiff(d, today);
    if (n < 0) past = true;
    else if (n === 0 || n === rec.lead) coming = true;
  }
  return (rec.upcoming && coming) || (rec.past && past && weekday === 1);
}
export function validTz(tz) {
  try { return typeof tz === "string" && tz.length < 64 && !!fmt(tz); } catch (e) { return false; }
}
// Checks what a phone sent and keeps only what the service needs.
export function clean(b) {
  if (!b || typeof b !== "object") return null;
  let url;
  try { url = new URL(b.endpoint); } catch (e) { return null; }
  if (url.protocol !== "https:" || !PUSH_HOSTS.some((r) => r.test(url.hostname)) || b.endpoint.length > 1000) return null;
  if (!Array.isArray(b.dates) || b.dates.length > MAX_DATES || !b.dates.every((d) => typeof d === "string" && DATE.test(d))) return null;
  if (!LEADS.includes(b.lead) || !(b.slot in SLOT_HOUR) || !validTz(b.tz)) return null;
  return { endpoint: b.endpoint, dates: Array.from(new Set(b.dates)).sort(), lead: b.lead, slot: b.slot, tz: b.tz, upcoming: b.upcoming !== false, past: b.past !== false };
}

// The service makes its own signing key the first time it is needed and keeps it in storage.
async function signer(env) {
  let saved = await env.STORE.get("vapid", "json");
  if (!saved) {
    const pair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    saved = { jwk: await crypto.subtle.exportKey("jwk", pair.privateKey), pub: b64u(await crypto.subtle.exportKey("raw", pair.publicKey)) };
    await env.STORE.put("vapid", JSON.stringify(saved));
  }
  const key = await crypto.subtle.importKey("jwk", saved.jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  return { key, pub: saved.pub };
}
// Sends an empty nudge to one phone. Returns the push service's status code.
export async function nudge(env, endpoint, sg) {
  const head = b64u(enc(JSON.stringify({ typ: "JWT", alg: "ES256" })));
  const body = b64u(enc(JSON.stringify({ aud: new URL(endpoint).origin, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: env.CONTACT })));
  const sig = b64u(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, sg.key, enc(head + "." + body)));
  const res = await (env.FETCH || fetch)(endpoint, { method: "POST", headers: { TTL: "86400", Urgency: "normal", "Content-Length": "0", Authorization: `vapid t=${head}.${body}.${sig}, k=${sg.pub}` } });
  return res.status;
}

function reply(status, data, origin) {
  const h = { "Content-Type": "application/json", "Cache-Control": "no-store", Vary: "Origin" };
  if (origin) { h["Access-Control-Allow-Origin"] = origin; h["Access-Control-Allow-Methods"] = "GET, PUT, POST, DELETE, OPTIONS"; h["Access-Control-Allow-Headers"] = "Content-Type"; h["Access-Control-Max-Age"] = "86400"; }
  return new Response(data == null ? null : JSON.stringify(data), { status, headers: h });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), origin = request.headers.get("Origin");
    const allowed = String(env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
    if (url.pathname === "/" && request.method === "GET") return reply(200, { service: "vacuum-pack-alerts" }, null);
    // The last two days of hourly runs, as counts only, so a missed alert can be traced without Cloudflare's logs.
    if (url.pathname === "/status" && request.method === "GET") return reply(200, { now: new Date().toISOString(), runs: (await env.STORE.get("runs", "json")) || [] }, null);
    if (!origin || !allowed.includes(origin)) return reply(403, { error: "This address is not allowed to use the service." }, null);
    if (request.method === "OPTIONS") return reply(204, null, origin);

    if (url.pathname === "/key" && request.method === "GET") return reply(200, { key: (await signer(env)).pub }, origin);

    const m = url.pathname.match(/^\/phone\/([^/]+)(\/test)?$/);
    if (!m || !ID.test(m[1])) return reply(404, { error: "Not found." }, origin);
    const key = "p:" + m[1];

    if (m[2]) {
      if (request.method !== "POST") return reply(405, { error: "Not allowed." }, origin);
      const rec = await env.STORE.get(key, "json");
      if (!rec) return reply(404, { error: "This phone is not set up for alerts." }, origin);
      const status = await nudge(env, rec.endpoint, await signer(env));
      if (status === 404 || status === 410) await env.STORE.delete(key);
      return reply(status >= 200 && status < 300 ? 200 : 502, { sent: status >= 200 && status < 300, status }, origin);
    }
    if (request.method === "DELETE") { await env.STORE.delete(key); return reply(200, { removed: true }, origin); }
    // What the service holds for this phone, without the notification address.
    if (request.method === "GET") {
      const rec = await env.STORE.get(key, "json");
      if (!rec) return reply(200, { found: false }, origin);
      return reply(200, { found: true, dates: rec.dates, lead: rec.lead, slot: rec.slot, tz: rec.tz, upcoming: rec.upcoming, past: rec.past, last: rec.last || null }, origin);
    }
    if (request.method === "PUT") {
      const text = await request.text();
      if (text.length > MAX_BODY) return reply(413, { error: "Too much data." }, origin);
      let body;
      try { body = JSON.parse(text); } catch (e) { return reply(400, { error: "That could not be read." }, origin); }
      const rec = clean(body);
      if (!rec) return reply(400, { error: "That could not be read." }, origin);
      const old = await env.STORE.get(key, "json");
      if (old && old.last) rec.last = old.last;
      await env.STORE.put(key, JSON.stringify(rec), { metadata: { tz: rec.tz, slot: rec.slot } });
      return reply(200, { saved: true, dates: rec.dates.length }, origin);
    }
    return reply(405, { error: "Not allowed." }, origin);
  },

  // Hourly. The list carries each phone's time zone and slot, so only phones whose hour it is get read.
  async scheduled(event, env) {
    const now = new Date(event && event.scheduledTime ? event.scheduledTime : Date.now());
    const out = { at: now.toISOString(), phones: 0, checked: 0, sent: 0, statuses: [], skipped: 0 };
    try {
      const due = [];
      let cursor;
      do {
        const page = await env.STORE.list({ prefix: "p:", cursor });
        for (const k of page.keys) {
          out.phones++;
          const md = k.metadata;
          if (!md || !validTz(md.tz)) continue;
          const lp = localParts(md.tz, now);
          if (lp.hour === SLOT_HOUR[md.slot]) due.push({ name: k.name, lp });
        }
        cursor = page.list_complete ? null : page.cursor;
      } while (cursor);
      out.checked = due.length;
      out.skipped = Math.max(0, due.length - MAX_PER_RUN);
      let sg = null;
      for (const d of due.slice(0, MAX_PER_RUN)) {
        const rec = await env.STORE.get(d.name, "json");
        if (!rec || !shouldAlert(rec, d.lp.date, d.lp.weekday)) continue;
        sg = sg || await signer(env);
        const status = await nudge(env, rec.endpoint, sg);
        out.statuses.push(status);
        if (status === 404 || status === 410) await env.STORE.delete(d.name);
        else {
          if (status >= 200 && status < 300) out.sent++;
          rec.last = { at: out.at, status };
          await env.STORE.put(d.name, JSON.stringify(rec), { metadata: { tz: rec.tz, slot: rec.slot } });
        }
      }
    } catch (e) {
      out.error = String(e && e.message || e).slice(0, 200);
    }
    console.log(JSON.stringify(out));
    // Keep the last 48 runs. One write an hour is well inside the free plan.
    try {
      const runs = (await env.STORE.get("runs", "json")) || [];
      runs.unshift(out);
      await env.STORE.put("runs", JSON.stringify(runs.slice(0, 48)));
    } catch (e) {}
    return out;
  },
};
