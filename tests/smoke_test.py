"""Smoke test. Start a server first:  python3 -m http.server 8766  (from the repository root)."""
import json, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = os.environ.get("VPT_URL", "http://localhost:8766/")
fails = []

def check(label, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": got {got!r}, wanted {want!r}"))
    if not ok:
        fails.append(label)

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

    # Import the sample export.
    pg.click('button[aria-label^="Menu"]')
    with pg.expect_file_chooser() as fc:
        pg.click("text=Import a backup or Zwilling export")
    fc.value.set_files(os.path.join(HERE, "sample-export.json"))
    pg.wait_for_timeout(500)
    check("import: rows in the list", pg.locator(".row").count(), 2)
    check("import: past-date section first", pg.locator(".sec").first.inner_text().strip().upper(), "PAST DATE")

    # Type the code of a container in use: asks its type once, then opens the item.
    pg.click("text=Scan a code")
    pg.wait_for_timeout(500)
    pg.click(".scan-bot button")
    pg.fill(".code-in", "aaa1")
    pg.click("#sheet >> text=Continue")
    pg.wait_for_timeout(300)
    check("scan: type question shown", pg.inner_text("#sheet h2"), "What kind of container is this?")
    pg.click("#sheet .seg >> text=Container")
    pg.click("#sheet >> text=Continue")
    pg.wait_for_timeout(300)
    check("scan: opens the item in that container", pg.inner_text("h1"), "Sample - Dark Roast")

    # Mark it used, then the same code opens the add form with the container filled in.
    pg.click("text=Used it up")
    pg.wait_for_timeout(300)
    check("used: one item left", pg.locator(".row").count(), 1)
    pg.click("text=Scan a code")
    pg.wait_for_timeout(500)
    pg.click(".scan-bot button")
    pg.fill(".code-in", "AAA1")
    pg.click("#sheet >> text=Continue")
    pg.wait_for_timeout(400)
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
    pg.wait_for_timeout(300)
    check("add: two items in the list", pg.locator(".row").count(), 2)

    # Backup holds everything; a reload keeps it.
    pg.click('button[aria-label^="Menu"]')
    with pg.expect_download() as dl:
        pg.click("text=Download a backup")
    data = json.load(open(dl.value.path()))
    check("backup: entries", len(data["entries"]), 4)
    check("backup: types", data["types"], {"12": "Container"})
    pg.reload()
    pg.wait_for_timeout(500)
    check("splash: summary on the label", pg.inner_text("#splash .nums").split(), ["2", "sealed", "1", "past", "date"])
    pg.click("#splash .hint")
    pg.wait_for_timeout(500)
    check("splash: gone after tapping the hint", pg.locator("#splash").count(), 0)
    check("reload: list kept", pg.locator(".row").count(), 2)
    check("no page errors", errors, [])
    browser.close()

sys.exit(1 if fails else 0)
