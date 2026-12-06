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

    # Automatic backup: off at first, set up once, then rewritten after a change.
    seed(pg, [item(1, "Cheddar", "Fridge", d(5), "AAA1")])
    pg.click("[aria-label=Settings]"); pg.wait_for_selector("text=Automatic backup")
    check("backup: off at first", pg.inner_text(".srow:has-text('Automatic backup') .sr"), "Off")
    pg.click(".srow:has-text('Automatic backup')")
    pg.wait_for_function("window.__ab.writes.length >= 1")
    check("backup: suggests a file name", pg.evaluate("window.__ab.suggested"), "vacuum-pack-backup.json")
    first = json.loads(pg.evaluate("window.__ab.writes[0]"))
    check("backup: the file is a full backup", [first["app"], len(first["entries"]), first["entries"][0]["name"]], ["vacuum-pack-tracker", 1, "Cheddar"])
    pg.wait_for_selector(".srow:has-text('Automatic backup') .sr:has-text('On')")
    check("backup: settings says where", pg.inner_text(".srow:has-text('Automatic backup') small").startswith("Saved to vacuum-pack-backup.json at "), True)
    # A change rewrites the file a moment later, without asking again.
    pg.go_back(); pg.wait_for_selector(".swipe")
    pg.click("text=Cheddar"); pg.click("button:has-text('Move')"); pg.click("#sheet >> text=Freezer")
    pg.wait_for_function("window.__ab.writes.length >= 2", timeout=6000)
    last = json.loads(pg.evaluate("window.__ab.writes[window.__ab.writes.length - 1]"))
    check("backup: rewritten after a change", last["entries"][0]["location"], "Freezer")
    check("backup: the save dialog is only shown once", pg.evaluate("window.__ab.picks"), 1)
    pg.go_back(); pg.wait_for_selector(".swipe")

    # If Chrome forgets the permission, the list says so and one tap on Allow carries on.
    # (The stand-in file can't be stored the way a real one is, so this is checked without reloading the page.)
    pg.evaluate("window.__ab.perm = 'prompt'")
    pg.click("text=Cheddar"); pg.click("button:has-text('Move')"); pg.click("#sheet >> text=Fridge")
    pg.wait_for_timeout(2600); pg.go_back()
    pg.wait_for_selector(".abnote", timeout=6000)
    check("backup paused: note on the list", pg.inner_text(".abnote span"), "Backup paused. Chrome needs your OK to keep saving.")
    n = pg.evaluate("window.__ab.writes.length")
    pg.click(".abnote")
    pg.wait_for_function("n => window.__ab.writes.length > n", arg=n)
    check("backup paused: Allow asks Chrome, without the save dialog again", pg.evaluate("[window.__ab.asked, window.__ab.picks]"), [1, 1])
    pg.wait_for_timeout(200)
    check("backup paused: the note goes away", pg.locator(".abnote").count(), 0)

    # Turning it off stops the writes.
    pg.click("[aria-label=Settings]"); pg.wait_for_selector(".srow:has-text('Automatic backup') .sr:has-text('On')")
    pg.click(".srow:has-text('Automatic backup')")
    pg.click("#sheet >> text=Turn off"); pg.wait_for_timeout(300)
    check("backup off: settings says off", pg.inner_text(".srow:has-text('Automatic backup') .sr"), "Off")
    n = pg.evaluate("window.__ab.writes.length")
    pg.go_back(); pg.wait_for_selector(".swipe")
    pg.click("text=Cheddar"); pg.click("button:has-text('Move')"); pg.click("#sheet >> text=Freezer")
    pg.wait_for_timeout(2600)
    check("backup off: no more writes", pg.evaluate("window.__ab.writes.length"), n)
    ctx.close()

    # A browser without the save dialog doesn't offer automatic backup.
    ctx = b.new_context(viewport={"width": 360, "height": 780})
    ctx.add_init_script("delete window.showSaveFilePicker")
    pg = ctx.new_page(); pg.goto(URL); seed(pg, [])
    pg.click("[aria-label=Settings]"); pg.wait_for_selector("text=Download a backup")
    check("backup: not offered where it can't work", pg.locator(".srow:has-text('Automatic backup')").count(), 0)
    b.close()
sys.exit(1 if fails else 0)
