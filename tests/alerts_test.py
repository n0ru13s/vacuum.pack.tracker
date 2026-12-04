"""Alerts service test. Loads alerts/src/index.js in a browser with stand-in storage and a stand-in push service.
Start a server first:  python3 -m http.server 8766  (from the repository root)."""
import os, sys
from playwright.sync_api import sync_playwright

URL = os.environ.get("VPT_URL", "http://localhost:8766/")
fails = []

def check(label, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": got {got!r}, wanted {want!r}"))
    if not ok:
        fails.append(label)

JS = r"""
async () => {
  const m = await import('/alerts/src/index.js');
  const svc = m.default, out = {};
  const store = new Map(), meta = new Map();
  const STORE = {
    get: async (k, t) => store.has(k) ? (t === 'json' ? JSON.parse(store.get(k)) : store.get(k)) : null,
    put: async (k, v, o) => { store.set(k, v); meta.set(k, o && o.metadata); },
    delete: async (k) => { store.delete(k); meta.delete(k); },
    list: async ({ prefix }) => ({ keys: [...store.keys()].filter(k => k.startsWith(prefix)).map(k => ({ name: k, metadata: meta.get(k) })), list_complete: true }),
  };
  const sent = []; let status = 201;
  const env = { STORE, ALLOWED_ORIGINS: 'https://app.example', CONTACT: 'https://app.example/', FETCH: async (u, o) => { sent.push({ u, o }); return new Response(null, { status }); } };
  const call = async (method, path, body, origin) => {
    const h = {}; if (origin !== null) h.Origin = origin || 'https://app.example';
    // A browser will not let a page set Origin on a real Request, so the service is handed a stand-in with the same shape.
    const req = { url: 'https://svc.example' + path, method, headers: { get: (k) => (k in h ? h[k] : null) }, text: async () => (body == null ? '' : JSON.stringify(body)) };
    const r = await svc.fetch(req, env);
    let j = null; try { j = await r.json(); } catch (e) {}
    return { s: r.status, j, cors: r.headers.get('Access-Control-Allow-Origin') };
  };

  // Dates and time zones. 13:00 UTC on Tue 1 Dec 2026 is 8 in the morning in Toronto.
  const T = new Date('2026-12-01T13:00:00Z');
  out.toronto = m.localParts('America/Toronto', T);
  out.tokyo = m.localParts('Asia/Tokyo', T);
  out.diff = [m.dayDiff('2026-12-04', '2026-12-01'), m.dayDiff('2026-11-30', '2026-12-01'), m.dayDiff('2027-01-01', '2026-12-31')];

  // When to nudge.
  const rec = (dates, o) => Object.assign({ dates, lead: 3, upcoming: true, past: true }, o || {});
  out.alert = {
    entersLead: m.shouldAlert(rec(['2026-12-04']), '2026-12-01', 2),
    onTheDay: m.shouldAlert(rec(['2026-12-01']), '2026-12-01', 2),
    insideLeadButNotNew: m.shouldAlert(rec(['2026-12-03']), '2026-12-01', 2),
    farOff: m.shouldAlert(rec(['2027-03-01']), '2026-12-01', 2),
    pastOnMonday: m.shouldAlert(rec(['2026-11-01']), '2026-11-30', 1),
    pastOnTuesday: m.shouldAlert(rec(['2026-11-01']), '2026-12-01', 2),
    comingSwitchedOff: m.shouldAlert(rec(['2026-12-01'], { upcoming: false }), '2026-12-01', 2),
    pastSwitchedOff: m.shouldAlert(rec(['2026-11-01'], { past: false }), '2026-11-30', 1),
    nothing: m.shouldAlert(rec([]), '2026-12-01', 1),
  };

  // What a phone may send.
  const good = { endpoint: 'https://fcm.googleapis.com/fcm/send/abc123', dates: ['2026-12-04', '2026-12-04', '2026-12-20'], lead: 3, slot: 'am', tz: 'America/Toronto', upcoming: true, past: true, name: 'Secret salmon', notes: 'x' };
  out.cleanKeys = Object.keys(m.clean(good)).sort();
  out.cleanDates = m.clean(good).dates;
  out.reject = {
    otherSite: m.clean(Object.assign({}, good, { endpoint: 'https://evil.example/hook' })),
    notHttps: m.clean(Object.assign({}, good, { endpoint: 'http://fcm.googleapis.com/x' })),
    lookalike: m.clean(Object.assign({}, good, { endpoint: 'https://fcm.googleapis.com.evil.example/x' })),
    badDate: m.clean(Object.assign({}, good, { dates: ['tomorrow'] })),
    badLead: m.clean(Object.assign({}, good, { lead: 5 })),
    badSlot: m.clean(Object.assign({}, good, { slot: 'noon' })),
    badZone: m.clean(Object.assign({}, good, { tz: 'Mars/Olympus' })),
    tooMany: m.clean(Object.assign({}, good, { dates: new Array(3001).fill('2026-12-04') })),
  };

  // Who may talk to it.
  out.noOrigin = (await call('GET', '/key', null, null)).s;
  out.wrongOrigin = (await call('GET', '/key', null, 'https://evil.example')).s;
  out.health = (await call('GET', '/', null, null)).s;
  const k1 = await call('GET', '/key'), k2 = await call('GET', '/key');
  out.key = { s: k1.s, len: k1.j.key.length, stable: k1.j.key === k2.j.key, cors: k1.cors };
  out.preflight = (await call('OPTIONS', '/phone/' + 'a'.repeat(22))).s;

  // A phone signs up.
  const A = 'A'.repeat(24), B = 'B'.repeat(24);
  out.badId = (await call('PUT', '/phone/short', good)).s;
  out.put = await call('PUT', '/phone/' + A, good);
  out.putBad = (await call('PUT', '/phone/' + A, Object.assign({}, good, { endpoint: 'https://evil.example/x' }))).s;
  out.storedHasName = store.get('p:' + A).includes('salmon');
  out.meta = meta.get('p:' + A);
  await call('PUT', '/phone/' + B, Object.assign({}, good, { slot: 'pm', endpoint: 'https://fcm.googleapis.com/fcm/send/evening' }));

  // The hourly run: only the morning phone, and only because something enters its lead time.
  out.run = await svc.scheduled({ scheduledTime: T.getTime() }, env);
  out.runLogged = (await call('GET', '/status', null, null)).j.runs[0];
  out.phoneView = (await call('GET', '/phone/' + A)).j;
  out.phoneViewNoOrigin = (await call('GET', '/phone/' + A, null, null)).s;
  out.unknownPhone = (await call('GET', '/phone/' + 'Q'.repeat(24))).j;
  await call('PUT', '/phone/' + A, good);
  out.lastKeptOnUpdate = !!(await call('GET', '/phone/' + A)).j.last;
  out.sentTo = sent.map(s => s.u);
  const auth = sent[0].o.headers.Authorization, jwt = auth.match(/t=([^,]+)/)[1], pub = auth.match(/k=(.+)$/)[1];
  const un = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
  const [h, b, sig] = jwt.split('.');
  const vk = await crypto.subtle.importKey('raw', un(pub), { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify']);
  out.sigOk = await crypto.subtle.verify({ name: 'ECDSA', hash: 'SHA-256' }, vk, un(sig), new TextEncoder().encode(h + '.' + b));
  const claims = JSON.parse(new TextDecoder().decode(un(b)));
  out.claims = { aud: claims.aud, sub: claims.sub, expAhead: claims.exp > Date.now() / 1000 && claims.exp <= Date.now() / 1000 + 24 * 3600 };
  out.pubMatchesKey = pub === k1.j.key;
  out.emptyBody = sent[0].o.body === undefined && sent[0].o.method === 'POST' && sent[0].o.headers.TTL === '86400';

  // An hour later nobody is due; ten hours later it is the evening phone's turn.
  sent.length = 0;
  out.runNextHour = (await svc.scheduled({ scheduledTime: T.getTime() + 3600000 }, env)).sent;
  const badEnv = Object.assign({}, env, { STORE: Object.assign({}, STORE, { list: async () => { throw new Error('storage down'); } }) });
  out.failedRun = await svc.scheduled({ scheduledTime: T.getTime() }, badEnv);
  out.runEvening = (await svc.scheduled({ scheduledTime: T.getTime() + 10 * 3600000 }, env)).sent;
  out.eveningTo = sent.map(s => s.u);

  // A test alert, a phone that has gone away, and turning alerts off.
  sent.length = 0;
  out.test = await call('POST', '/phone/' + A + '/test');
  out.testUnknown = (await call('POST', '/phone/' + 'Z'.repeat(24) + '/test')).s;
  status = 410;
  out.gone = await call('POST', '/phone/' + A + '/test');
  out.goneRemoved = !store.has('p:' + A);
  status = 201;
  out.del = (await call('DELETE', '/phone/' + B)).j;
  out.left = [...store.keys()].filter(k => k !== 'runs').sort();
  out.runsKept = (await call('GET', '/status', null, null)).j.runs.length;
  return out;
}
"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page()
    pg.goto(URL + "?test=1")
    o = pg.evaluate(JS)
    browser.close()

check("zones: Toronto morning", o["toronto"], {"date": "2026-12-01", "hour": 8, "weekday": 2})
check("zones: Tokyo the same moment", o["tokyo"], {"date": "2026-12-01", "hour": 22, "weekday": 2})
check("dates: day differences", o["diff"], [3, -1, 1])
check("when: nudges as something enters the lead time", o["alert"]["entersLead"], True)
check("when: nudges on the day", o["alert"]["onTheDay"], True)
check("when: no repeat on the days between", o["alert"]["insideLeadButNotNew"], False)
check("when: nothing for far-off dates", o["alert"]["farOff"], False)
check("when: past date on a Monday", o["alert"]["pastOnMonday"], True)
check("when: past date on other days stays quiet", o["alert"]["pastOnTuesday"], False)
check("when: coming up switched off", o["alert"]["comingSwitchedOff"], False)
check("when: past date switched off", o["alert"]["pastSwitchedOff"], False)
check("when: nothing stored, nothing sent", o["alert"]["nothing"], False)
check("privacy: only the needed fields are kept", o["cleanKeys"], ["dates", "endpoint", "lead", "past", "slot", "tz", "upcoming"])
check("privacy: a name sent by mistake is not stored", o["storedHasName"], False)
check("dates: duplicates removed", o["cleanDates"], ["2026-12-04", "2026-12-20"])
check("safety: refuses anything but a real push address or sensible values", o["reject"], {k: None for k in ["otherSite", "notHttps", "lookalike", "badDate", "badLead", "badSlot", "badZone", "tooMany"]})
check("access: no origin is refused", o["noOrigin"], 403)
check("access: another site is refused", o["wrongOrigin"], 403)
check("access: the health check answers", o["health"], 200)
check("key: made once and reused", o["key"], {"s": 200, "len": 87, "stable": True, "cors": "https://app.example"})
check("access: the browser's pre-check is answered", o["preflight"], 204)
check("phone: a short id is refused", o["badId"], 404)
check("phone: sign-up is saved", [o["put"]["s"], o["put"]["j"]], [200, {"saved": True, "dates": 2}])
check("phone: a bad update is refused", o["putBad"], 400)
check("phone: zone and slot ride on the list", o["meta"], {"tz": "America/Toronto", "slot": "am"})
check("run: one phone checked, one nudged", [o["run"]["phones"], o["run"]["checked"], o["run"]["sent"], o["run"]["statuses"], o["run"]["skipped"], "error" in o["run"]], [2, 1, 1, [201], 0, False])
check("status: the run is recorded, as counts only", [o["runLogged"]["sent"], "endpoint" in str(o["runLogged"]), "dates" in o["runLogged"]], [1, False, False])
check("phone view: shows what is held, not the notification address", [o["phoneView"]["found"], o["phoneView"]["dates"], o["phoneView"]["last"]["status"], "endpoint" in o["phoneView"]], [True, ["2026-12-04", "2026-12-20"], 201, False])
check("phone view: refused without the app's address", o["phoneViewNoOrigin"], 403)
check("phone view: an unknown phone", o["unknownPhone"], {"found": False})
check("phone: the last nudge survives a settings update", o["lastKeptOnUpdate"], True)
check("run: a failure is caught and recorded", [o["failedRun"]["sent"], o["failedRun"]["error"]], [0, "storage down"])
check("run: it was the morning phone", o["sentTo"], ["https://fcm.googleapis.com/fcm/send/abc123"])
check("nudge: the signature verifies", o["sigOk"], True)
check("nudge: says who it is for and who sent it", o["claims"], {"aud": "https://fcm.googleapis.com", "sub": "https://app.example/", "expAhead": True})
check("nudge: signed with the key the app was given", o["pubMatchesKey"], True)
check("nudge: carries nothing", o["emptyBody"], True)
check("run: an hour later nobody is due", o["runNextHour"], 0)
check("run: the evening phone gets its turn", [o["runEvening"], o["eveningTo"]], [1, ["https://fcm.googleapis.com/fcm/send/evening"]])
check("test alert: sent", [o["test"]["s"], o["test"]["j"]], [200, {"sent": True, "status": 201}])
check("test alert: unknown phone", o["testUnknown"], 404)
check("gone: reported, and the phone is forgotten", [o["gone"]["s"], o["goneRemoved"]], [502, True])
check("off: the record is removed", [o["del"], o["left"]], [{"removed": True}, ["vapid"]])
check("status: every run is kept, up to 48", o["runsKept"], 4)


import re as _re
_conf = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alerts", "wrangler.jsonc")).read()
check("settings: logs are kept", '"observability": { "enabled": true }' in _conf, True)
check("settings: the name matches the Worker on Cloudflare", _re.search(r'"name":\s*"([^"]+)"', _conf).group(1), "vacuum-pack-alerts")
sys.exit(1 if fails else 0)
