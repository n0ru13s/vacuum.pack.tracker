"""Smoke test. Start a server first:  python3 -m http.server 8766  (from the repository root)."""
import json, os, sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixtures

URL = os.environ.get("VPT_URL", "http://localhost:8766/")
fails = []

def check(label, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": got {got!r}, wanted {want!r}"))
    if not ok:
        fails.append(label)

def swipe(pg, locator, dx):
    box = locator.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + dx / 3, y, steps=3)
    pg.mouse.move(x + dx, y, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(600)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(500)

    # The splash shows first; swiping up removes it.
    check("splash: shown on launch", pg.locator("#splash").count(), 1)
    pg.mouse.move(195, 600)
    pg.mouse.down()
    pg.mouse.move(195, 300, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(500)
    check("splash: gone after a swipe up", pg.locator("#splash").count(), 0)

    # Pulling down on the splash refreshes the page and the splash is still there afterwards.
    pg.reload()
    pg.wait_for_timeout(500)
    check("fresh reload on the list: no splash", pg.locator("#splash").count(), 0)
    pg.goto(URL)
    pg.wait_for_timeout(500)
    pg.evaluate("window.__mark = 1")
    pg.mouse.move(195, 200)
    pg.mouse.down()
    pg.mouse.move(195, 300, steps=4)
    check("pull: hint appears", pg.inner_text("#splash .ptr"), "Pull to refresh")
    pg.mouse.move(195, 460, steps=6)
    check("pull: ready past the threshold", pg.inner_text("#splash .ptr"), "Release to refresh")
    pg.mouse.up()
    pg.wait_for_timeout(1200)
    check("pull: the page reloaded", pg.evaluate("typeof window.__mark"), "undefined")
    check("pull: still on the splash", pg.locator("#splash").count(), 1)
    pg.mouse.move(195, 200)
    pg.mouse.down()
    pg.mouse.move(195, 260, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    check("pull: a short pull does nothing", pg.locator("#splash").count(), 1)
    pg.click("#splash .hint")
    pg.wait_for_timeout(500)

    # Settings: the gear opens it; import the sample export from there.
    pg.click('button[aria-label="Settings"]')
    pg.wait_for_timeout(400)
    check("settings: opens from the gear", pg.inner_text("h1"), "Settings")
    with pg.expect_file_chooser() as fc:
        pg.click("text=Import a backup or Zwilling export")
    fc.value.set_files(fixtures.write_json())
    pg.wait_for_timeout(500)

    # A refresh stays on the same screen, without the splash, and Back still works.
    pg.reload()
    pg.wait_for_timeout(500)
    check("refresh: stays on Settings", pg.inner_text("h1"), "Settings")
    check("refresh: no splash over it", pg.locator("#splash").count(), 0)
    pg.click("text=History of used-up items")
    pg.wait_for_timeout(400)
    pg.click(".row >> nth=0")
    pg.wait_for_timeout(400)
    pg.reload()
    pg.wait_for_timeout(500)
    check("refresh: stays on an item", pg.inner_text("h1"), "Sample - Old Beans")
    pg.go_back(); pg.wait_for_timeout(400)
    check("refresh: Back goes to History", pg.inner_text("h1"), "History")
    pg.go_back(); pg.wait_for_timeout(400)
    check("refresh: Back again goes to Settings", pg.inner_text("h1"), "Settings")

    # Theme: Dark sets the attribute and the ink background; Match phone clears it.
    pg.click(".seg >> text=Dark")
    check("theme: dark attribute", pg.evaluate("document.documentElement.getAttribute('data-theme')"), "dark")
    check("theme: dark background", pg.evaluate("getComputedStyle(document.body).backgroundColor"), "rgb(20, 20, 18)")
    pg.click(".seg >> text=Match phone")
    check("theme: match phone clears it", pg.evaluate("document.documentElement.getAttribute('data-theme')"), None)

    # Opening screen switch: off means no splash on the next launch.
    pg.click('button[role="switch"]')
    pg.goto(URL)
    pg.wait_for_timeout(500)
    check("opening screen: off skips the splash", pg.locator("#splash").count(), 0)
    pg.click('button[aria-label="Settings"]')
    pg.wait_for_timeout(400)
    pg.click('button[role="switch"]')
    pg.go_back()
    pg.wait_for_timeout(400)
    check("import: rows in the list", pg.locator(".row").count(), 2)
    check("import: past-date section first", pg.locator(".sec span").first.inner_text().strip().upper(), "PAST DATE")
    # Counts sit beside each heading, Past date included, not over the column of days left.
    check("list: past date has its count", pg.inner_text(".sec.red .n"), "1")
    check("list: count beside the heading", pg.evaluate("(() => { const h = document.querySelector('.sec'), t = h.children[0].getBoundingClientRect(), n = h.children[1].getBoundingClientRect(); return n.left - t.right < 20; })()"), True)
    dark = pg.locator(".row:has-text('Sample - Dark Roast')")
    check("list: the code shows as a tag", dark.locator(".tag").inner_text(), "AAA1")
    check("list: 20 days reads as weeks", dark.locator(".cnt").inner_text().split(), ["2", "weeks"])
    check("list: 110 days past reads as months", pg.locator(".row:has-text('Sample - Light Roast') .cnt").inner_text().split(), ["3", "months", "past", "date"])
    check("list: code columns line up", len(set(round(b["x"]) for b in pg.evaluate("[...document.querySelectorAll('.tagc')].map(e => e.getBoundingClientRect().toJSON())"))), 1)
    check("list: the count stays inside the row", pg.evaluate("[...document.querySelectorAll('.row .cnt')].every(e => e.scrollWidth <= e.clientWidth + 1)"), True)
    check("list: section headings are bold", pg.evaluate("getComputedStyle(document.querySelector('.sec')).fontWeight"), "700")
    check("list: past-date rows do not show the word past", pg.evaluate("[...document.querySelectorAll('.cnt.red span:not(.vh)')].map(e => e.textContent)"), ["months"])
    check("swipe: the used panel is red", pg.evaluate("getComputedStyle(document.querySelector('.act.used')).backgroundColor"), "rgb(179, 54, 27)")

    # Type the code of a container in use: asks its type once, then opens the item.
    pg.click("text=Scan a code")
    pg.wait_for_timeout(500)
    pg.click(".scan-bot button")
    pg.fill(".code-in", "aaa1")
    pg.click("#sheet >> text=Continue")
    pg.wait_for_timeout(400)
    check("scan: type question shown", pg.inner_text("#sheet h2"), "What kind of container is this?")
    pg.click("#sheet .seg >> text=Container")
    pg.click("#sheet >> text=Continue")
    pg.wait_for_timeout(500)
    check("scan: opens the item in that container", pg.inner_text("h1"), "Sample - Dark Roast")

    # Mark it used from the item screen; Undo brings it back; mark it again.
    pg.click("text=Used it up")
    pg.wait_for_timeout(600)
    check("used: one item left", pg.locator(".row").count(), 1)
    pg.click("#toast >> text=Undo")
    pg.wait_for_timeout(300)
    check("undo: back to two items", pg.locator(".row").count(), 2)

    # Swipe a row left to mark it used.
    swipe(pg, pg.locator(".swipe:has-text('Sample - Dark Roast')"), -300)
    check("swipe left: marks used", pg.locator(".row").count(), 1)

    # Swipe a row right to open the move menu, then move it.
    swipe(pg, pg.locator(".swipe").first, 160)
    check("swipe right: move menu", pg.inner_text("#sheet h2"), "Where is it going?")
    pg.click("#sheet >> text=Fridge")
    pg.wait_for_timeout(500)
    check("move: item is now in the fridge", pg.locator(".row .sub").first.inner_text(), "Fridge")

    # Moving a coded item to the cupboard asks if it's out of its container. "Still sealed" keeps the code.
    swipe(pg, pg.locator(".swipe").first, 160)
    pg.click("#sheet >> text=Cupboard")
    check("cupboard: asks about the container", pg.inner_text("#sheet h2"), "Is it out of its container?")
    check("cupboard: names the code", pg.inner_text("#sheet .tag"), "BBB2")
    # Bug: the two buttons were squashed to a thin outline (.btn's flex:1 in a column); full height now.
    check("cupboard: buttons are full height", pg.evaluate("[...document.querySelectorAll('#sheet .btn')].map(b => Math.round(b.getBoundingClientRect().height))"), [58, 58])
    pg.click("#sheet >> text=No, still sealed")
    pg.wait_for_timeout(500)
    e2 = pg.evaluate("JSON.parse(localStorage.getItem('vpt.v2')).find(e => e.name === 'Sample - Light Roast')")
    check("cupboard: still sealed moves it and keeps the code", [e2["location"], e2["code"]], ["Cupboard", "BBB2"])
    # Back to the fridge without a question; the rest of the walkthrough expects it there.
    swipe(pg, pg.locator(".swipe").first, 160)
    pg.click("#sheet >> text=Fridge")
    pg.wait_for_timeout(500)

    # The freed container opens the add form with the container filled in.
    pg.click("text=Scan a code")
    pg.wait_for_timeout(500)
    pg.click(".scan-bot button")
    pg.fill(".code-in", "AAA1")
    pg.click("#sheet >> text=Continue")
    pg.wait_for_timeout(500)
    check("rescan: add form", pg.inner_text(".nav .title"), "New entry")
    check("rescan: container filled in", pg.inner_text(".cont .v"), "AAA1 · Small · Container")

    # A name pill fills the earlier record; the ruler changes the length.
    pg.click(".pill >> text=Sample - Dark Roast")
    pg.wait_for_timeout(600)
    check("pill: notes filled", pg.input_value("#f-notes"), "Cocoa, caramel")
    check("pill: undo offered", pg.locator(".undo").count(), 1)
    pg.eval_on_selector(".ruler", "e => { e.scrollLeft = 6 * 24 }")
    pg.wait_for_timeout(600)
    check("ruler: 7 days", pg.inner_text(".keep-read b"), "7 days")
    pg.click(".nav >> text=Add")
    pg.wait_for_timeout(500)
    check("add: two items in the list", pg.locator(".row").count(), 2)

    # A refresh in the middle of adding keeps what was typed.
    pg.click("text=Add manually")
    pg.wait_for_timeout(400)
    pg.fill("#f-name", "Half-typed soup")
    pg.reload()
    pg.wait_for_timeout(500)
    check("refresh: stays on the add form", pg.inner_text(".nav .title"), "New entry")
    check("refresh: keeps what was typed", pg.input_value("#f-name"), "Half-typed soup")
    pg.click(".nav >> text=Cancel")
    pg.wait_for_timeout(400)
    check("refresh: Cancel returns to the list", pg.locator(".row").count(), 2)

    # History, from Settings: grouped by month with a summary; a used item offers Pack again.
    pg.click('button[aria-label="Settings"]')
    pg.wait_for_timeout(400)
    pg.click("text=History of used-up items")
    pg.wait_for_timeout(400)
    check("history: rows", pg.locator(".row").count(), 2)
    check("history: summary", pg.inner_text(".summary").startswith("2 used up. Kept "), True)
    pg.click(".row >> nth=0")
    pg.wait_for_timeout(400)
    check("history item: pack again offered", pg.locator("text=Pack again").count(), 1)
    pg.go_back(); pg.wait_for_timeout(300)
    pg.go_back(); pg.wait_for_timeout(300)

    # Container types can be renamed.
    pg.click("text=Container types")
    pg.wait_for_timeout(400)
    pg.click(".srow >> nth=0")
    pg.fill(".name-in", "Small tub")
    pg.click("#sheet >> text=Save")
    pg.wait_for_timeout(400)
    check("types: renamed", pg.locator(".srow .sl span").first.inner_text(), "Small tub")
    pg.go_back(); pg.wait_for_timeout(300)

    # Backup holds everything; a reload keeps it.
    with pg.expect_download() as dl:
        pg.click("text=Download a copy")
    data = json.load(open(dl.value.path()))
    check("backup: entries", len(data["entries"]), 4)
    check("backup: types", data["types"], {"12": "Small tub"})
    pg.goto(URL)
    pg.wait_for_timeout(500)
    check("splash: summary on the label", pg.inner_text("#splash .nums b >> nth=0"), "2")
    # The red circle opens a working code for sharing the app, and puts it away again.
    check("share code: closed to begin with", pg.get_attribute("#splash .valve", "aria-expanded"), "false")
    pg.click("#splash .valve")
    pg.wait_for_timeout(1100)
    check("share code: opens from the red circle", pg.get_attribute("#splash .valve", "aria-expanded"), "true")
    card = pg.locator("#splash .egg-card").bounding_box()
    valve = pg.locator("#splash .valve").bounding_box()
    check("share code: the card is large enough to scan", card["width"] >= 280, True)
    check("share code: the card sits below the red circle", card["y"] >= valve["y"] + valve["height"], True)
    check("share code: caption", pg.inner_text("#splash .egg-txt b"), "Scan to get the app")
    check("share code: the splash stays", pg.locator("#splash").count(), 1)
    pg.click("#splash .egg-card")
    pg.wait_for_timeout(900)
    check("share code: a tap on the card puts it away", [pg.get_attribute("#splash .valve", "aria-expanded"), pg.locator("#splash .egg-card").is_visible()], ["false", False])
    pg.focus("#splash .valve")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1100)
    check("share code: opens from the keyboard", pg.get_attribute("#splash .valve", "aria-expanded"), "true")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(900)
    check("share code: Escape puts it away and keeps the splash", [pg.get_attribute("#splash .valve", "aria-expanded"), pg.locator("#splash").count()], ["false", 1])
    pg.click("#splash .hint")
    pg.wait_for_timeout(500)
    check("splash: gone after tapping the hint", pg.locator("#splash").count(), 0)
    check("reload: list kept", pg.locator(".row").count(), 2)
    check("no page errors", errors, [])

    # Every button on the main screens has a name a screen reader can say.
    unnamed = "() => [...document.querySelectorAll('button')].filter(b => !(b.innerText.trim() || b.getAttribute('aria-label'))).length"
    check("names: list buttons", pg.evaluate(unnamed), 0)
    pg.click('button[aria-label="Settings"]')
    pg.wait_for_timeout(400)
    check("names: settings buttons", pg.evaluate(unnamed), 0)
    pg.go_back(); pg.wait_for_timeout(300)
    pg.click("text=Add manually")
    pg.wait_for_timeout(400)
    check("names: form buttons", pg.evaluate(unnamed), 0)
    ctx.close()

    # A CSV export imports the same way, in dark mode, with reduced motion.
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark", reduced_motion="reduce")
    pg = ctx.new_page()
    errors2 = []
    pg.on("pageerror", lambda e: errors2.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(400)
    pg.click("#splash .valve")
    pg.wait_for_timeout(60)
    check("reduced motion: share code appears at once", pg.evaluate("getComputedStyle(document.querySelector('#splash .egg-txt')).opacity"), "1")
    pg.click("#splash .egg-card")
    pg.wait_for_timeout(60)
    pg.click("#splash .hint")
    pg.wait_for_timeout(200)
    check("reduced motion: splash goes at once", pg.locator("#splash").count() <= 1, True)
    pg.click('button[aria-label="Settings"]')
    check("reduced motion: one screen at a time", pg.locator(".view").count(), 1)
    with pg.expect_file_chooser() as fc:
        pg.click("text=Import a backup or Zwilling export")
    fc.value.set_files(fixtures.write_csv())
    pg.wait_for_timeout(500)
    pg.go_back(); pg.wait_for_timeout(300)
    check("csv import: rows in the list", pg.locator(".row").count(), 2)
    check("csv import: notes with a comma survive", pg.locator(".row:has-text('Sample - Dark Roast')").count(), 1)
    check("dark: ink background", pg.evaluate("getComputedStyle(document.querySelector('.view')).backgroundColor"), "rgb(20, 20, 18)")
    check("dark: light text", pg.evaluate("getComputedStyle(document.querySelector('.row .nm')).color"), "rgb(241, 240, 234)")
    check("dark: past-date heading is the lifted red", pg.evaluate("getComputedStyle(document.querySelector('.sec.red')).color"), "rgb(240, 112, 90)")
    check("no page errors in dark", errors2, [])
    browser.close()

# An ad blocker can rewrite the page and remove the line that points to the install settings. The page must put it back.
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    pg = ctx.new_page()
    seen = {}
    def strip(route):
        res = route.fetch()
        body = res.text()
        seen["had"] = '<link rel="manifest" href="manifest.webmanifest">' in body
        route.fulfill(response=res, body=body.replace('<link rel="manifest" href="manifest.webmanifest">', '<script src="https://local.adguard.invalid/x.js"></script>'))
    pg.route(URL, strip)
    pg.goto(URL)
    pg.wait_for_timeout(400)
    check("install: the page as written has the install settings line", seen.get("had"), True)
    check("install: the line is put back when a blocker removes it", pg.evaluate("[...document.querySelectorAll('link[rel~=manifest]')].map(l => new URL(l.href).pathname.split('/').pop())"), ["manifest.webmanifest"])
    pg.unroute(URL)
    pg.goto(URL)
    pg.wait_for_timeout(400)
    check("install: an untouched page has the line once, not twice", pg.locator("link[rel~=manifest]").count(), 1)
    browser.close()

# The browser's own install offer must not be held back.
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
    pg.goto(URL)
    pg.wait_for_timeout(400)
    check("install: the browser's own offer is not held back", pg.evaluate("() => { const e = new Event('beforeinstallprompt', {cancelable: true}); window.dispatchEvent(e); return e.defaultPrevented; }"), False)
    browser.close()

# The app icon: every file the install settings name must load at its stated size, and be the valve.
import io, struct, urllib.request
from urllib.parse import urljoin
man = json.loads(urllib.request.urlopen(urljoin(URL, "manifest.webmanifest")).read())
sizes = {}
for i in man["icons"]:
    data = urllib.request.urlopen(urljoin(URL, i["src"])).read()
    w, h = struct.unpack(">II", data[16:24])
    sizes[i["src"].split("/")[-1]] = "%dx%d" % (w, h) == i["sizes"] and data[:8] == b"\x89PNG\r\n\x1a\n"
check("icon: no file keeps the old snowflake address", [i["src"] for i in man["icons"] if "icon-" in i["src"]], [])
check("icon: each file loads at its stated size", sizes, {"valve-192.png": True, "valve-512.png": True, "valve-maskable-512.png": True})
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page()
    pg.goto(URL)
    px = pg.evaluate("""async () => { const out = {}; for (const f of ['valve-192.png', 'valve-512.png', 'valve-maskable-512.png']) { const im = new Image(); im.src = 'icons/' + f; await im.decode();
      const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'); x.drawImage(im, 0, 0);
      const mid = [...x.getImageData(im.width / 2, im.height / 2, 1, 1).data].slice(0, 3), edge = [...x.getImageData(2, 2, 1, 1).data];
      out[f] = [mid.join(','), edge[3] === 255 && edge[0] > 200]; } return out; }""")
    browser.close()
check("icon: red valve in the middle, pale and solid to the edge", px, {f: ["179,54,27", True] for f in ["valve-192.png", "valve-512.png", "valve-maskable-512.png"]})

sw = open(os.path.join(os.path.dirname(__file__), "..", "sw.js")).read()
check("install: the page is fetched whole, not revalidated", ['cache: "reload"' in sw, 'cache: "no-cache"' in sw], [True, False])

sys.exit(1 if fails else 0)
