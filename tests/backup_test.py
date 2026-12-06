"""The list header (figures, texture, dark mode) and the automatic backup, with a stand-in for the phone's save dialog.
Android's real save dialog, and whether Chrome keeps the permission between visits, can only be tried on the phone."""
import json, os, sys
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

URL = os.environ.get("VPT_URL", "http://localhost:8766/")
fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    if not ok: fails += 1
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else ": got %r, wanted %r" % (got, want)))

def d(n): return (date.today() + timedelta(days=n)).isoformat()
def item(i, name, loc, use_by, code=""):
    return {"id": "b%d" % i, "name": name, "amount": "", "notes": "", "location": loc, "packed": d(-30), "useBy": use_by,
            "photo": "", "code": code, "size": "", "tp": "", "qr": "", "status": "active", "usedOn": "", "modified": "", "source": "test"}

# A stand-in for showSaveFilePicker: a file whose writes are recorded, and whose permission the test can change.
FAKE = """
window.__ab = {writes: [], perm: 'granted', asked: 0, picks: 0};
window.showSaveFilePicker = async (opts) => {
  window.__ab.picks++; window.__ab.suggested = opts && opts.suggestedName;
  return {
    name: 'vacuum-pack-backup.json', kind: 'file',
    queryPermission: async () => window.__ab.perm,
    requestPermission: async () => { window.__ab.asked++; window.__ab.perm = 'granted'; return 'granted'; },
    createWritable: async () => { let parts = []; return {
      write: async (b) => { parts.push(typeof b === 'string' ? b : await b.text()); },
      close: async () => { window.__ab.writes.push(parts.join('')); } }; }
  };
};
"""

def figs(pg):
    return pg.evaluate("[...document.querySelectorAll('.top .fig')].map(f => f.querySelector('b').textContent + ' ' + f.querySelector('span').textContent)")

def seed(pg, entries):
    pg.evaluate("e => { localStorage.clear(); localStorage.setItem('vpt.v2', JSON.stringify(e)); localStorage.setItem('vpt.splash', '0'); }", entries)
    pg.goto(URL); pg.wait_for_selector(".top")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 360, "height": 780})
    ctx.add_init_script(FAKE)
    pg = ctx.new_page()
    pg.goto(URL)

    # Header: the full name, three figures, and the next one due in the list's own units.
    seed(pg, [item(1, "Rice", "Cupboard", d(-3)), item(2, "Cheddar", "Fridge", d(5)), item(3, "Peas", "Freezer", d(40))])
    check("header: full name", pg.inner_text(".top h1"), "Vacuum Pack Tracker")
    check("header: the name fits beside settings on a 360-wide phone", pg.evaluate("(() => { const h = document.querySelector('.top h1'); return h.scrollWidth <= h.clientWidth; })()"), True)
    check("header: items, past date, time to next", figs(pg), ["3 items", "1 past date", "5 days to next"])
    check("header: past date box is red when there is one", pg.evaluate("document.querySelectorAll('.top .fig')[1].classList.contains('red')"), True)
    check("header: the bag texture", pg.evaluate("getComputedStyle(document.querySelector('.top')).backgroundImage.includes('repeating-linear-gradient')"), True)
    seed(pg, [item(1, "Peas", "Freezer", d(40))])
    check("header: a month out reads in weeks", figs(pg)[2], "5 weeks to next")
    check("header: no past date, not red", pg.evaluate("document.querySelectorAll('.top .fig')[1].classList.contains('red')"), False)
    seed(pg, [item(1, "Rice", "Cupboard", d(0))])
    check("header: due today", figs(pg), ["1 item", "0 past date", "Today next due"])
    seed(pg, [])
    check("header: nothing sealed", figs(pg), ["0 items", "0 past date", "– nothing due"])
    pg.evaluate("localStorage.setItem('vpt.theme', 'dark')"); pg.reload(); pg.wait_for_selector(".top")
    check("header: dark mode uses the dark bag", pg.evaluate("getComputedStyle(document.querySelector('.top')).backgroundColor"), "rgb(27, 27, 25)")
    pg.evaluate("localStorage.removeItem('vpt.theme')")

    # Backup file: off at first, set up once, then rewritten after a change.
    seed(pg, [item(1, "Cheddar", "Fridge", d(5), "AAA1")])
    pg.click("[aria-label=Settings]"); pg.wait_for_selector("text=Backup file")
    row = ".srow:has-text('Backup file')"
    check("backup: off at first", pg.inner_text(row + " .sr"), "Off")
    check("backup: says what it does", pg.inner_text(row + " small"), "Keep a copy on your phone, saved as you go")
    check("backup: the download is called a copy", pg.locator("text=Download a copy").count(), 1)
    pg.click(row); pg.wait_for_selector("#sheet .shead")
    check("backup sheet off: says what it does first", [pg.inner_text("#sheet h2"), pg.get_attribute("#sheet .switch", "aria-checked"), pg.inner_text("#sheet p.plain").startswith("Keep a copy of everything, photos included")], ["Backup file", "false", True])
    check("backup sheet off: nothing opened yet", pg.evaluate("window.__ab.picks"), 0)
    pg.click("#sheet .switch")
    pg.wait_for_function("window.__ab.writes.length >= 1")
    check("backup: suggests a file name", pg.evaluate("window.__ab.suggested"), "vacuum-pack-backup.json")
    first = json.loads(pg.evaluate("window.__ab.writes[0]"))
    check("backup: the file is a full backup", [first["app"], len(first["entries"]), first["entries"][0]["name"]], ["vacuum-pack-tracker", 1, "Cheddar"])
    pg.wait_for_selector(row + " .sr:has-text('On')")
    check("backup: settings shows the file and when", pg.inner_text(row + " small").startswith("vacuum-pack-backup.json, saved "), True)
    pg.click(row); pg.wait_for_selector("#sheet .fcard")
    check("backup sheet on: switch on, the file and when", [pg.get_attribute("#sheet .switch", "aria-checked"), pg.inner_text("#sheet .fcard b"), pg.inner_text("#sheet .fcard .ft span").startswith("Saved today at ")], ["true", "vacuum-pack-backup.json", True])
    check("backup sheet on: one action", pg.evaluate("[...document.querySelectorAll('#sheet .menu button')].map(b => b.textContent)"), ["Save it somewhere else"])
    pg.keyboard.press("Escape"); pg.mouse.click(180, 40); pg.wait_for_timeout(400)
    pg.go_back(); pg.wait_for_selector(".swipe")
    pg.click("text=Cheddar"); pg.click("button:has-text('Move')"); pg.click("#sheet >> text=Freezer")
    pg.wait_for_function("window.__ab.writes.length >= 2", timeout=6000)
    last = json.loads(pg.evaluate("window.__ab.writes[window.__ab.writes.length - 1]"))
    check("backup: rewritten after a change", last["entries"][0]["location"], "Freezer")
    check("backup: the save dialog is only shown once", pg.evaluate("window.__ab.picks"), 1)
    pg.go_back(); pg.wait_for_selector(".swipe")

    # When Chrome wants its OK again: nothing on opening, a note only after a change, one tap backs up.
    # (The stand-in file can't be stored the way a real one is, so this is checked without reloading the page.)
    pg.evaluate("window.__ab.perm = 'prompt'")
    check("not saved: nothing shown before a change", pg.locator(".abnote").count(), 0)
    pg.click("text=Cheddar"); pg.click("button:has-text('Move')"); pg.click("#sheet >> text=Fridge")
    pg.wait_for_timeout(2600); pg.go_back()
    pg.wait_for_selector(".abnote", timeout=6000)
    check("not saved: the note says since when", pg.inner_text(".abnote strong").startswith("Not backed up since "), True)
    check("not saved: the button", pg.inner_text(".abnote b"), "Back up")
    pg.click("[aria-label=Settings]"); pg.wait_for_selector(row)
    check("not saved: settings says so", [pg.inner_text(row + " .sr"), pg.inner_text(row + " small").startswith("Not backed up since ")], ["Not saved", True])
    pg.click(row); pg.wait_for_selector("#sheet .fcard")
    check("not saved: the sheet offers Back up now", pg.evaluate("[...document.querySelectorAll('#sheet .menu button')].map(b => b.textContent)"), ["Back up now", "Save it somewhere else"])
    pg.mouse.click(180, 40); pg.wait_for_timeout(400)
    pg.go_back(); pg.wait_for_selector(".abnote")
    n = pg.evaluate("window.__ab.writes.length")
    pg.click(".abnote")
    pg.wait_for_function("n => window.__ab.writes.length > n", arg=n)
    check("not saved: Back up asks Chrome once, without the save dialog", pg.evaluate("[window.__ab.asked, window.__ab.picks]"), [1, 1])
    pg.wait_for_timeout(200)
    check("not saved: the note goes away", pg.locator(".abnote").count(), 0)
    # A change that couldn't be saved is still flagged the next time the app opens.
    pg.evaluate("window.__ab.perm = 'prompt'")
    pg.click("text=Cheddar"); pg.click("button:has-text('Move')"); pg.click("#sheet >> text=Freezer")
    pg.wait_for_timeout(2600); pg.goto(URL); pg.wait_for_selector(".top")
    check("not saved: still flagged after reopening", pg.locator(".abnote").count(), 1)
    # Opening after everything was saved shows nothing, whatever Chrome's state.
    pg.evaluate("(() => { const p = JSON.parse(localStorage.getItem('vpt.backup')); p.dirty = false; localStorage.setItem('vpt.backup', JSON.stringify(p)); })()")
    pg.goto(URL); pg.wait_for_selector(".top"); pg.wait_for_timeout(500)
    check("opening: no note when everything was saved", pg.locator(".abnote").count(), 0)

    # Turning it off stops the writes.
    ctx.close()
    ctx = b.new_context(viewport={"width": 360, "height": 780}); ctx.add_init_script(FAKE); pg = ctx.new_page(); pg.goto(URL)
    seed(pg, [item(1, "Cheddar", "Fridge", d(5), "AAA1")])
    pg.click("[aria-label=Settings]"); pg.click(row); pg.click("#sheet .switch"); pg.wait_for_selector(row + " .sr:has-text('On')")
    pg.click(row); pg.click("#sheet .switch"); pg.wait_for_timeout(300)
    check("backup off: settings says off", pg.inner_text(row + " .sr"), "Off")
    n = pg.evaluate("window.__ab.writes.length")
    pg.go_back(); pg.wait_for_selector(".swipe")
    pg.click("text=Cheddar"); pg.click("button:has-text('Move')"); pg.click("#sheet >> text=Freezer")
    pg.wait_for_timeout(2600)
    check("backup off: no more writes", pg.evaluate("window.__ab.writes.length"), n)
    ctx.close()

    # Settings and the screens reached from it: compact bag header, grouped cards, no internal codes.
    ctx = b.new_context(viewport={"width": 360, "height": 780}); ctx.add_init_script(FAKE); pg = ctx.new_page(); pg.goto(URL)
    seed(pg, [dict(item(1, "Cheddar", "Fridge", d(5), "AAA1"), tp="12"), dict(item(2, "Peas", "Freezer", d(40), "BBB2"), tp="32")])
    pg.evaluate("localStorage.setItem('vpt.types', JSON.stringify({'12': 'Bag', '32': 'Container'}))")
    pg.goto(URL); pg.wait_for_selector(".top")
    pg.click("[aria-label=Settings]"); pg.wait_for_selector(".band")
    check("settings: back and title on one row", pg.evaluate("(() => { const b = document.querySelector('.band'), a = b.querySelector('button').getBoundingClientRect(), t = b.querySelector('h1').getBoundingClientRect(); return Math.abs((a.top + a.bottom) / 2 - (t.top + t.bottom) / 2) < 6 && b.querySelector('h1').textContent; })()"), "Settings")
    check("settings: three groups", pg.evaluate("[...document.querySelectorAll('.ghead')].map(g => g.textContent)"), ["Your items", "Keeping things safe", "Look"])
    check("settings: plain values", pg.inner_text(".srow:has-text('Container types') .sr"), "2 named")
    check("settings: version and licence in the footer", pg.inner_text(".foot").startswith("Vacuum Pack Tracker 0."), True)
    pg.click("text=Container types"); pg.wait_for_selector(".band h1:has-text('Container types')"); pg.wait_for_timeout(400)
    check("types: no internal codes", pg.evaluate("[...document.querySelectorAll('.view:last-child .grp .srow small')].map(x => x.textContent)"), ["1 item", "1 item"])
    pg.click(".srow:has-text('Container')")
    pg.fill(".name-in", "bag"); pg.click("#sheet >> text=Save")
    check("types: no two with the same name", pg.inner_text("#sheet .err"), "You already have a type called Bag. Choose a different name.")
    check("types: the name is not changed", pg.evaluate("JSON.parse(localStorage.getItem('vpt.types'))['32']"), "Container")
    pg.fill(".name-in", "Tray"); pg.click("#sheet >> text=Save"); pg.wait_for_timeout(300)
    check("types: a new name is saved", pg.evaluate("JSON.parse(localStorage.getItem('vpt.types'))['32']"), "Tray")
    pg.go_back(); pg.wait_for_selector(".band h1:has-text('Settings')")
    pg.wait_for_timeout(400); pg.click("text=History of used-up items"); pg.wait_for_timeout(400)
    check("history: same header", pg.inner_text(".view:last-child .band h1"), "History")
    ctx.close()

    # A browser without the save dialog doesn't offer automatic backup.
    ctx = b.new_context(viewport={"width": 360, "height": 780})
    ctx.add_init_script("delete window.showSaveFilePicker")
    pg = ctx.new_page(); pg.goto(URL); seed(pg, [])
    pg.click("[aria-label=Settings]"); pg.wait_for_selector("text=Download a copy")
    check("backup: not offered where it can't work", pg.locator(".srow:has-text('Backup file')").count(), 0)
    b.close()
sys.exit(1 if fails else 0)
