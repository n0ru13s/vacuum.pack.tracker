"""Alerts in the app: the wording, the screens, what is sent to the service, and a real nudge reaching the offline worker.
The service and the phone's push system are stand-ins. Start a server first:  python3 -m http.server 8766"""
import datetime, json, os, sys
from playwright.sync_api import sync_playwright

URL = os.environ.get("VPT_URL", "http://localhost:8766/")
ORIGIN = URL.rstrip("/")
SVC = "https://alerts.test"
fails = []

def check(label, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": got {got!r}, wanted {want!r}"))
    if not ok:
        fails.append(label)

def d(offset):
    return (datetime.date.today() + datetime.timedelta(days=offset)).isoformat()

def item(n, name, loc, code, use_by, status="active"):
    return {"id": "t%d" % n, "name": name, "amount": "", "notes": "private note", "location": loc, "packed": d(-30), "useBy": use_by,
            "photo": "", "code": code, "size": "m", "tp": "12", "qr": "", "status": status, "usedOn": "", "modified": d(0), "source": "test"}

ITEMS = [item(1, "Smoked salmon", "Fridge", "", d(0)), item(2, "Cheddar", "Fridge", "CPMN", d(2)), item(3, "Pork shoulder", "Freezer", "7T2M", d(90)),
         item(4, "Old beans", "Cupboard", "18BW", d(-150)), item(5, "Eaten already", "Fridge", "ZZZ9", d(1), "used")]

# ---- the wording ----
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page()
    pg.goto(URL + "?test=1")
    def compose(entries, prefs, day, dow):
        return pg.evaluate("([e,p,d,w]) => VPTAlerts.compose(e,p,d,w).map(n => [n.tag, n.title, n.body])", [entries, prefs, day, dow])
    day = "2026-12-03"  # a Thursday
    def e(name, loc, code, use_by, status="active"):
        return {"name": name, "location": loc, "code": code, "useBy": use_by, "status": status}
    P = {"lead": 3, "upcoming": True, "past": True}
    # Titles say how many and when; names go one per line in the body, never in the title.
    check("wording: one thing coming up", compose([e("Detour - Bottle Neck", "Cupboard", "4I8X", "2026-12-06")], P, day, 4),
          [["vpt-coming", "1 thing to use by Sunday", "Detour - Bottle Neck"]])
    check("wording: due tomorrow", compose([e("Cheddar", "Fridge", "CPMN", "2026-12-04")], P, day, 4)[0][1], "1 thing to use by tomorrow")
    check("wording: on the day", compose([e("Smoked salmon", "Fridge", "", "2026-12-03")], P, day, 4),
          [["vpt-coming", "1 thing to use today", "Smoked salmon"]])
    same = [e("Detour - Bottle Neck", "Cupboard", "", day), e("Detour - Bouncy Castle", "Cupboard", "", day), e("Detour - Punch Buggy", "Cupboard", "", day)]
    check("wording: several due the same day do not single one out", compose(same, P, day, 4),
          [["vpt-coming", "3 things to use today", "Detour - Bottle Neck\nDetour - Bouncy Castle\nDetour - Punch Buggy"]])
    three = [e("Detour - Bottle Neck", "Cupboard", "4I8X", "2026-12-06"), e("Cheddar", "Fridge", "CPMN", "2026-12-07"), e("Smoked salmon", "Fridge", "", "2026-12-08")]
    check("wording: different days count the soonest, the rest in one line", compose(three, {"lead": 7, "upcoming": True, "past": True}, day, 4),
          [["vpt-coming", "1 thing to use by Sunday", "Detour - Bottle Neck\n2 more by Tuesday"]])
    mixed = [e("Detour - Bottle Neck", "Cupboard", "", day), e("Cheddar", "Fridge", "", day), e("Smoked salmon", "Fridge", "", "2026-12-06")]
    check("wording: two today and one later", compose(mixed, P, day, 4)[0][1:], ["2 things to use today", "Cheddar\nDetour - Bottle Neck\n1 more by Sunday"])
    check("wording: a week out shows the date, not the same weekday", compose([e("Rice", "Cupboard", "", "2026-12-10")], {"lead": 7, "upcoming": True, "past": True}, day, 4)[0][1], "1 thing to use by Dec 10")
    longname = "Grandma's slow-cooked beef and barley soup with extra carrots, second batch from the big pot"
    check("wording: a long name stays whole and out of the title", compose([e(longname, "Freezer", "", day)], P, day, 4)[0][1:], ["1 thing to use today", longname])
    seven = [e("A%d" % i, "Fridge", "", day) for i in range(7)]
    check("wording: at most five names, the rest counted", compose(seven, P, day, 4)[0][1:], ["7 things to use today", "A0\nA1\nA2\nA3\nA4\n2 more"])
    old = [e("Balzac's Blend", "Cupboard", "18BW", "2026-06-25")]
    check("wording: past date on a Monday", compose(old, P, "2026-11-30", 1), [["vpt-past", "1 thing is past date", "Balzac's Blend"]])
    check("wording: several past date", compose(old + [e("Frozen peas", "Freezer", "", "2026-10-01")], P, "2026-11-30", 1)[0][1:], ["2 things are past date", "Balzac's Blend\nFrozen peas"])
    check("wording: past date on other days gives the fallback", compose(old, P, day, 4), [["vpt-check", "Check your vacuum packed items", "Something may be due. Open the app to see."]])
    check("wording: both kinds on a Monday", [n[0] for n in compose(old + [e("Cheddar", "Fridge", "", "2026-11-30")], P, "2026-11-30", 1)], ["vpt-coming", "vpt-past"])
    check("wording: coming up switched off", compose(three, {"lead": 7, "upcoming": False, "past": True}, day, 4)[0][0], "vpt-check")
    check("wording: used-up items are left out", compose([e("Gone", "Fridge", "", "2026-12-03", "used")], P, day, 4)[0][0], "vpt-check")
    check("dates: only sealed items, no repeats, in order", pg.evaluate("e => VPTAlerts.dates(e)", ITEMS + [item(6, "Twin", "Fridge", "", d(0))]), sorted({d(0), d(2), d(90), d(-150)}))
    check("alerts: not offered until the service has an address", pg.evaluate("window.__vpt.alertPrefs().on") or False, False)
    check("alerts: the app points at the live service", __import__("re").search(r'var ALERTS_URL="([^"]*)"', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "index.html")).read()).group(1), "https://vacuum-pack-alerts.norules.workers.dev")
    browser.close()

# ---- the screens and what is sent ----
calls = []
state = {"key": 200}
def service(route):
    r = route.request
    path = r.url[len(SVC):]
    body = None
    try:
        body = json.loads(r.post_data) if r.post_data else None
    except Exception:
        body = r.post_data
    calls.append([r.method, path.split("/")[1], body])
    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, PUT, POST, DELETE, OPTIONS", "Access-Control-Allow-Headers": "Content-Type"}
    if r.method == "OPTIONS":
        return route.fulfill(status=204, headers=cors)
    if path == "/key":
        return route.fulfill(status=state["key"], headers=cors, content_type="application/json", body=json.dumps({"key": "B" + "A" * 86}))
    if path.endswith("/test"):
        return route.fulfill(status=200, headers=cors, content_type="application/json", body='{"sent":true}')
    route.fulfill(status=200, headers=cors, content_type="application/json", body='{"saved":true}')

INIT = """
localStorage.setItem('vpt.splash', '0');
if (!localStorage.getItem('vpt.v2')) localStorage.setItem('vpt.v2', %s);
localStorage.setItem('vpt.alertsUrl', %s ? '%s' : 'none');
// A stand-in for the phone's push system. Like the real one, it keeps its address across reloads.
window.__vptPush = { get sub() { return sessionStorage.getItem('fakeSub') ? { endpoint: sessionStorage.getItem('fakeSub'), unsubscribe() { sessionStorage.removeItem('fakeSub'); window.__unsub = true; return Promise.resolve(true); } } : null; },
  set sub(v) { if (v) sessionStorage.setItem('fakeSub', v.endpoint); else sessionStorage.removeItem('fakeSub'); },
  get() { return this.sub; }, subscribe(key) { window.__key = key; this.sub = { endpoint: 'https://fcm.googleapis.com/fcm/send/test-phone' }; return Promise.resolve(this.sub); } };
"""

with sync_playwright() as p:
    browser = p.chromium.launch()

    # Without a service address, Settings does not offer alerts.
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script(INIT % (json.dumps(json.dumps(ITEMS)), "false", SVC))
    pg = ctx.new_page()
    pg.goto(URL + "?test=1")
    pg.click("[aria-label='Settings']")
    pg.wait_for_timeout(350)
    check("settings: no Alerts row until the service is connected", pg.locator(".srow:has-text('Alerts')").count(), 0)
    ctx.close()

    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script(INIT % (json.dumps(json.dumps(ITEMS)), "true", SVC))
    ctx.route(SVC + "/**", service)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL + "?test=1")
    pg.click("[aria-label='Settings']")
    pg.wait_for_timeout(350)
    row = pg.locator("button.srow:has-text('A notification before things go past date')")
    check("settings: Alerts row says Off", row.locator(".sr").inner_text().strip(), "Off")
    row.click()
    pg.wait_for_timeout(350)
    check("alerts: explains what leaves the phone", pg.locator(".card b").inner_text().upper(), "WHAT LEAVES THIS PHONE")

    # The service is down: say so, and stay off.
    state["key"] = 500
    pg.click("button:has-text('Turn on alerts')")
    pg.wait_for_timeout(400)
    check("alerts: a service failure is explained", pg.locator(".err").inner_text(), "Could not reach the alerts service. Check your connection and try again.")
    check("alerts: and they stay off", pg.evaluate("window.__vpt.alertPrefs().on"), False)
    state["key"] = 200
    calls.clear()

    pg.click("button:has-text('Turn on alerts')")
    pg.wait_for_timeout(600)
    check("alerts: on", [pg.evaluate("window.__vpt.alertPrefs().on"), pg.locator("[role=switch][aria-label='Alerts']").get_attribute("aria-checked")], [True, "true"])
    check("alerts: the service's key was used to subscribe", pg.evaluate("window.__key"), "B" + "A" * 86)
    puts = [c for c in calls if c[0] == "PUT"]
    check("sent: one sign-up", len(puts), 1)
    body = puts[0][2]
    check("sent: exactly these fields", sorted(body.keys()), ["dates", "endpoint", "lead", "past", "slot", "tz", "upcoming"])
    check("sent: the dates of sealed items only", body["dates"], sorted({d(0), d(2), d(90), d(-150)}))
    check("sent: default settings", [body["lead"], body["slot"], body["upcoming"], body["past"], body["endpoint"]], [3, "am", True, True, "https://fcm.googleapis.com/fcm/send/test-phone"])
    raw = json.dumps(calls)
    check("privacy: no name, note, place, or code is sent", [w for w in ["salmon", "Cheddar", "Pork", "beans", "private note", "Fridge", "CPMN", "18BW"] if w in raw], [])
    check("sent: the phone's id is long and random-looking", len(pg.evaluate("window.__vpt.alertPrefs().id")), 48)

    # The copy for the offline worker stays on the phone, with names.
    mirror = pg.evaluate("caches.open('vpt-data').then(c => c.match('alerts-data')).then(r => r.json())")
    check("phone copy: holds the sealed items by name", sorted(e["name"] for e in mirror["entries"]), ["Cheddar", "Old beans", "Pork shoulder", "Smoked salmon"])
    check("phone copy: holds no notes", "private note" in json.dumps(mirror), False)

    # Changing a setting sends it on.
    calls.clear()
    pg.click(".seg button:has-text('1 week')")
    pg.click(".seg button:has-text('Evening')")
    pg.click("[role=switch][aria-label='Past date']")
    pg.wait_for_timeout(500)
    last = [c for c in calls if c[0] == "PUT"][-1][2]
    check("settings: changes reach the service", [last["lead"], last["slot"], last["past"], last["upcoming"]], [7, "pm", False, True])
    check("settings: and the phone copy", pg.evaluate("caches.open('vpt-data').then(c => c.match('alerts-data')).then(r => r.json()).then(d => d.prefs)"), {"lead": 7, "upcoming": True, "past": False})
    check("settings: no Next alert row", pg.locator("text=Next alert").count(), 0)

    # Marking something used updates the dates.
    calls.clear()
    pg.go_back()
    pg.go_back()
    pg.wait_for_timeout(350)
    box = pg.locator(".swipe:has-text('Smoked salmon')").bounding_box()
    pg.mouse.move(box["x"] + 300, box["y"] + 30); pg.mouse.down(); pg.mouse.move(box["x"] + 200, box["y"] + 30, steps=4); pg.mouse.move(box["x"] + 20, box["y"] + 30, steps=8); pg.mouse.up()
    pg.wait_for_timeout(700)
    last = [c for c in calls if c[0] == "PUT"][-1][2]
    check("list: using something up removes its date", d(0) in last["dates"], False)

    # A test alert.
    pg.click("[aria-label='Settings']")
    pg.wait_for_timeout(350)
    on_row = pg.locator("button.srow", has=pg.locator(".sl > span", has_text="Alerts"))
    check("settings: Alerts row says On", on_row.locator(".sr").inner_text().strip(), "On")
    check("settings: Alerts row says when, as chosen above", on_row.locator("small").inner_text(), "Evenings, 1 week ahead")
    on_row.click()
    pg.wait_for_timeout(350)
    calls.clear()
    pg.click("button.srow:has-text('Send a test alert')")
    pg.wait_for_timeout(500)
    check("test alert: asked for", [c[:2] for c in calls if c[0] == "POST"], [["POST", "phone"]])
    check("test alert: the phone copy is told to expect it", pg.evaluate("caches.open('vpt-data').then(c => c.match('alerts-data')).then(r => r.json()).then(d => d.testUntil > Date.now())"), True)
    check("test alert: confirmation", pg.locator("#toast").inner_text().strip(), "Test alert sent. It should arrive in a few seconds.")

    # The phone loses its notification address, as after an app update. Opening the app signs it up again, without asking.
    calls.clear()
    pg.evaluate("window.__vptPush.sub = null; window.__key = null")
    pg.reload()
    pg.wait_for_timeout(900)
    puts = [c for c in calls if c[0] == "PUT"]
    check("recovery: a lost address is replaced on opening", [pg.evaluate("window.__key"), len(puts) >= 1, puts[-1][2]["endpoint"] if puts else None], ["B" + "A" * 86, True, "https://fcm.googleapis.com/fcm/send/test-phone"])
    calls.clear()
    pg.reload()
    pg.wait_for_timeout(900)
    check("recovery: with an address, opening re-sends without subscribing again", [[c[1] for c in calls if c[0] == "GET"], len([c for c in calls if c[0] == "PUT"]) >= 1], [[], True])
    check("recovery: a refresh stays on the Alerts screen", pg.locator("h1").first.inner_text(), "Alerts")

    # Turning off removes everything.
    calls.clear()
    pid = pg.evaluate("window.__vpt.alertPrefs().id")
    pg.click("[role=switch][aria-label='Alerts']")
    pg.wait_for_timeout(600)
    check("off: the service is told to forget this phone", [c[:2] for c in calls if c[0] == "DELETE"], [["DELETE", "phone"]])
    check("off: settings, subscription, and phone copy are cleared", [pg.evaluate("window.__vpt.alertPrefs().on"), pg.evaluate("window.__vpt.alertPrefs().id"), pg.evaluate("window.__unsub"), pg.evaluate("caches.has('vpt-data')")], [False, "", True, False])
    check("off: back to the explanation", pg.locator("button:has-text('Turn on alerts')").count(), 1)
    check("no page errors", errors, [])
    ctx.close()
    browser.close()

# ---- a real nudge reaching the offline worker ----
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chromium")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, permissions=["notifications"])
    pg = ctx.new_page()
    pg.goto(URL + "?test=1")
    pg.evaluate("navigator.serviceWorker.ready.then(() => 1)")
    pg.wait_for_timeout(500)
    cdp = ctx.new_cdp_session(pg)
    regs = []
    cdp.on("ServiceWorker.workerRegistrationUpdated", lambda ev: regs.extend(ev["registrations"]))
    cdp.send("ServiceWorker.enable")
    pg.wait_for_timeout(500)
    def put(data):
        pg.evaluate("d => caches.open('vpt-data').then(c => c.put('alerts-data', new Response(JSON.stringify(d))))", data)
    def nudge():
        pg.evaluate("navigator.serviceWorker.ready.then(r => r.getNotifications()).then(ns => ns.forEach(n => n.close()))")
        cdp.send("ServiceWorker.deliverPushMessage", {"origin": ORIGIN, "registrationId": regs[0]["registrationId"], "data": ""})
        pg.wait_for_timeout(900)
        return pg.evaluate("navigator.serviceWorker.ready.then(r => r.getNotifications()).then(ns => ns.map(n => [n.title, n.body, n.icon || '']))")
    prefs = {"lead": 3, "upcoming": True, "past": True}
    put({"entries": [{"name": "Smoked salmon", "location": "Fridge", "code": "", "useBy": d(0), "status": "active"}], "prefs": prefs, "testUntil": 0})
    check("nudge: the offline worker writes the alert from the phone copy, with one icon only", nudge(), [["1 thing to use today", "Smoked salmon", ""]])
    put({"entries": [], "prefs": prefs, "testUntil": 4102444800000})
    check("nudge: a test alert", nudge(), [["Test alert", "Alerts are working on this phone.", ""]])
    check("nudge: the test is used up", pg.evaluate("caches.open('vpt-data').then(c => c.match('alerts-data')).then(r => r.json()).then(d => d.testUntil)"), 0)
    check("nudge: with nothing to say it still shows something", nudge(), [["Check your vacuum packed items", "Something may be due. Open the app to see.", ""]])
    pg.evaluate("caches.delete('vpt-data')")
    check("nudge: with no phone copy at all it still shows something", nudge()[0][0], "Check your vacuum packed items")
    browser.close()

sys.exit(1 if fails else 0)
