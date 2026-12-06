"""Checks the app's date, code, and import logic directly. Start a server first, as for the smoke test."""
import os, sys
from playwright.sync_api import sync_playwright

URL = os.environ.get("VPT_URL", "http://localhost:8766/") + "?test=1"
fails = []

def check(label, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": got {got!r}, wanted {want!r}"))
    if not ok:
        fails.append(label)

with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page()
    pg.goto(URL)
    pg.wait_for_timeout(300)
    ev = lambda js: pg.evaluate("() => { const v = window.__vpt; return " + js + "; }")

    # QR codes: both Zwilling link formats, and anything else.
    q = ev('v.parseQR("zwilling://zwillingapp/food-storage/in/?tc=12ML74&s=l&cc=28O2")')
    check("qr: old link", [q["code"], q["size"], q["tp"]], ["28O2", "l", "12"])
    q = ev('v.parseQR("https://cwa.app.link/food-storage?tc=32IC91&s=m&cc=38B9")')
    check("qr: new link", [q["code"], q["size"], q["tp"]], ["38B9", "m", "32"])
    q = ev('v.parseQR("https://cwa.app.link/food-storage?TC=32ic90&S=L&CC=22kv")')
    check("qr: upper and lower case", [q["code"], q["size"], q["tp"]], ["22KV", "l", "32"])
    q = ev('v.parseQR("  some other code  ")')
    check("qr: not a Zwilling code", [q["code"], q["qr"]], ["", "some other code"])

    # Containers as the Zwilling export writes them.
    c = ev('v.splitCont("12 / S / 4I8R")')
    check("container: three parts", [c["tp"], c["size"], c["code"]], ["12", "s", "4I8R"])
    c = ev('v.splitCont("xyz9")')
    check("container: code only", [c["tp"], c["size"], c["code"]], ["", "", "XYZ9"])

    # Keep-for lengths. Index 6 is 7 days, 13 is 2 weeks, 19 is 2 months, 20 is 3 months, 31 is 2 years.
    check("stops: count", ev("v.STOPS.length"), 32)
    check("stops: 7 days", ev('v.addStop("2026-11-28", 6)'), "2026-12-05")
    check("stops: 2 weeks", ev('v.addStop("2026-11-28", 13)'), "2026-12-12")
    check("stops: 3 months", ev('v.addStop("2026-11-28", 20)'), "2027-02-28")
    check("stops: month end is clamped", ev('v.addStop("2026-11-30", 20)'), "2027-02-28")
    check("stops: 31st to a 31-day month", ev('v.addStop("2026-01-31", 19)'), "2026-03-31")
    check("stops: leap day", ev('v.addStop("2027-11-30", 20)'), "2028-02-29")
    check("stops: 2 years", ev('v.addStop("2026-11-28", 31)'), "2028-11-28")
    check("stops: nearest to 88 days is 3 months", ev('v.nearestStop("2026-09-06", "2026-12-03")'), 20)
    check("stops: nearest to 5 days", ev('v.nearestStop("2026-09-06", "2026-09-11")'), 4)
    check("label: off a stop shows days", ev('v.keepLabel("2026-09-06", "2026-12-03")'), "88 days")
    check("label: on a stop shows its name", ev('v.keepLabel("2026-09-06", "2026-12-06")'), "3 months")
    check("label: one day", ev('v.keepLabel("2026-09-06", "2026-09-07")'), "1 day")

    # History figures.
    e = '{packed:"2026-08-15", useBy:"2026-11-13", usedOn:"%s"}'
    check("history: days kept", ev("v.kept(" + e % "2026-10-15" + ")"), 61)
    check("history: early", ev("v.early(" + e % "2026-10-15" + ")"), "4 weeks early")
    check("history: one day late", ev("v.early(" + e % "2026-11-14" + ")"), "1 day late")
    check("history: on the day", ev("v.early(" + e % "2026-11-13" + ")"), "on the day")

    # Lengths of time: the largest unit that fits, rounded down.
    check("time: 1 day", ev("v.dur(1)"), "1 day")
    check("time: 13 days", ev("v.dur(13)"), "13 days")
    check("time: 14 days is 2 weeks", ev("v.dur(14)"), "2 weeks")
    check("time: 60 days is 8 weeks", ev("v.dur(60)"), "8 weeks")
    check("time: 61 days is 2 months", ev("v.dur(61)"), "2 months")
    check("time: 729 days is 23 months", ev("v.dur(729)"), "23 months")
    check("time: 730 days is 2 years", ev("v.dur(730)"), "2 years")
    check("time: past dates use the same units", ev("v.dur(-110)"), "3 months")
    # Past date items follow the places, like the rest of the list, then the date (bug: they were by date only)
    check("past date: cupboard, fridge, freezer, then by date", ev("""[
      {name:'Peas',location:'Freezer',useBy:'2026-01-01'},{name:'Rice',location:'Cupboard',useBy:'2026-03-01'},
      {name:'Cheese',location:'Fridge',useBy:'2026-02-01'},{name:'Oats',location:'Cupboard',useBy:'2026-02-15'},
      {name:'Odd',location:'Garage',useBy:'2025-01-01'},{name:'Lost',location:'',useBy:'2024-01-01'}
    ].sort(v.byPlace).map(function(e){return e.name;}).join(',')"""), "Oats,Rice,Cheese,Peas,Odd,Lost")
    # Counted on the calendar when the dates are known, the same way a use-by date is set (bug: 3 months showed as 2)
    check("time: 3 months set on Dec 5 shows 3 months", ev("v.dur(90,'2026-12-05','2027-03-05')"), "3 months")
    check("time: the day before is still 2 months", ev("v.dur(89,'2026-12-05','2027-03-04')"), "2 months")
    check("time: 3 months set on Nov 30 ends Feb 28 and is 3 months", ev("v.dur(90,'2026-11-30','2027-02-28')"), "3 months")
    check("time: 6 months over the summer", ev("v.dur(184,'2026-06-01','2026-12-02')"), "6 months")
    check("time: past dates on the calendar too", ev("v.dur(-90,'2027-03-05','2026-12-05')"), "3 months")
    check("time: 2 years on the calendar", ev("v.dur(731,'2026-12-05','2028-12-05')"), "2 years")
    check("time: just under 2 months on the calendar still says 2 months", ev("v.dur(61,'2026-12-31','2027-03-02')"), "2 months")
    check("time: every months stop matches its label", ev("[2,3,4,5,6,7,8,9,10,11,12].every(function(m){var k=v.STOPS.findIndex(function(t){return t.u==='m'&&t.n===m;});var u=v.addStop('2026-12-05',k);return v.dur(Math.round((new Date(u)-new Date('2026-12-05'))/864e5),'2026-12-05',u)===m+' months';})"), True)
    # The share code on the opening screen must read as the app's address.
    pg.add_script_tag(path="vendor/jsqr.js")
    read = pg.evaluate("""() => { const m = window.__vpt.eggMatrix(), n = m.length, s = 8, pad = 32, W = n * s + pad * 2;
      const c = document.createElement('canvas'); c.width = c.height = W; const x = c.getContext('2d');
      x.fillStyle = '#fff'; x.fillRect(0, 0, W, W); x.fillStyle = '#000';
      m.forEach((row, j) => row.forEach((v, i) => { if (v) x.fillRect(pad + i * s, pad + j * s, s, s); }));
      const o = jsQR(x.getImageData(0, 0, W, W).data, W, W); return o && o.data; }""")
    check("share code: reads as the app's address", read, "https://n0ru13s.github.io/vacuum.pack.tracker/")
    check("share code: the caption matches", ev("v.EGG_ADDR"), "n0ru13s.github.io/vacuum.pack.tracker")
    check("places: cupboard, fridge, freezer", ev("v.LOCS"), ["Cupboard", "Fridge", "Freezer"])

    # Import: CSV parsing and the Zwilling mapping.
    rows = ev('v.parseCSV("id,name,description\\n1,\\"Detour - A\\",\\"Toffee, fig\\"\\n2,B,\\"She said \\"\\"hi\\"\\"\\"\\r\\n")')
    check("csv: quoted comma", rows[0]["description"], "Toffee, fig")
    check("csv: escaped quote and CRLF", [len(rows), rows[1]["description"]], [2, 'She said "hi"'])
    z = ev('v.fromZw({name:" Detour - A ", description:"Toffee", storage_location:"Freezer", container:"12 / S / 4I8X", entry_date:"2026-09-06", expiration_date:"2026-12-03", last_modified:"2026-09-06 01:20", status:"Active"})')
    check("zwilling: active entry", [z["name"], z["notes"], z["code"], z["size"], z["tp"], z["status"], z["usedOn"]], ["Detour - A", "Toffee", "4I8X", "s", "12", "active", ""])
    z = ev('v.fromZw({name:"X", container:"11 / S / CPMN", entry_date:"2026-05-27", expiration_date:"2026-08-25", last_modified:"2026-08-15 20:03", status:"Archived"})')
    check("zwilling: archived entry", [z["status"], z["usedOn"], z["location"]], ["used", "2026-08-15", "Freezer"])

    # The hook is absent without ?test=1.
    pg.goto(URL.replace("?test=1", ""))
    pg.wait_for_timeout(200)
    check("hook: not present in normal use", pg.evaluate("typeof window.__vpt"), "undefined")
    browser.close()

sys.exit(1 if fails else 0)
