"""The scanner: choosing the camera, asking it to keep focusing, and a whole scan with a stand-in camera
showing a container's QR code. A real phone's camera and focus cannot be tested here."""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

URL = "http://localhost:8766/"
fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    if not ok: fails += 1
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else ": got %r, wanted %r" % (got, want)))

# The pattern of zwilling://zwillingapp/food-storage/in/?tc=12ML74&s=s&cc=AAA1, one row per line.
QR = [
    "111111101001110001000110001111111",
    "100000100011100011000100101000001",
    "101110101011010011011110001011101",
    "101110100101000011001010101011101",
    "101110100110111011100010101011101",
    "100000101011001010001000101000001",
    "111111101010101010101010101111111",
    "000000000000000000001010000000000",
    "101000110001000100100001000100101",
    "010110011110110110011101101101001",
    "101110100011100100010101100100001",
    "100101001100110010000011011111010",
    "100111111000110010010100011101011",
    "110001000111100011010101011001011",
    "111010111000110100010101001100001",
    "010010001011001000110000111111001",
    "111100101001100110011000011101010",
    "010011000011010100011101111100101",
    "111001101101100110110101000010101",
    "001001011010111010111001111011001",
    "110001101111101110010010001101011",
    "001000000010110010011111011101011",
    "111011110111010100011101010010101",
    "001101011111101000011001001010010",
    "111111101100011110011001111111000",
    "000000001101100110011000100011111",
    "111111101110111100111000101011101",
    "100000100111100110111010100011011",
    "101110100011001010101011111111000",
    "101110100110010011110111100011111",
    "101110101011100100011110010010011",
    "100000100000100010101010110001000",
    "111111101010110010011000111001001",
]

def video(path, w=640, h=480, frames=30):
    """A short grey video with the code in the middle, as raw YUV that Chrome can use as a camera."""
    px = 9; side = len(QR) * px; x0 = (w - side) // 2; y0 = (h - side) // 2
    y = bytearray([225]) * (w * h)
    for r, row in enumerate(QR):
        for c, bit in enumerate(row):
            if bit == "1":
                for dy in range(px):
                    s = (y0 + r * px + dy) * w + x0 + c * px
                    y[s:s + px] = bytes([20]) * px
    uv = bytes([128]) * ((w // 2) * (h // 2) * 2)
    with open(path, "wb") as f:
        f.write(("YUV4MPEG2 W{} H{} F30:1 Ip A1:1 C420jpeg\n".format(w, h)).encode())
        for _ in range(frames):
            f.write(b"FRAME\n"); f.write(y); f.write(uv)

ENTRY = {"id": "s1", "name": "Sample - Dark Roast", "amount": "", "notes": "", "location": "Freezer", "packed": "2026-11-01",
         "useBy": "2099-12-30", "photo": "", "code": "AAA1", "size": "s", "tp": "12", "qr": "", "status": "active",
         "usedOn": "", "modified": "", "source": "test"}

path = os.path.join(tempfile.mkdtemp(), "camera.y4m"); video(path)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + path])
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    ctx.grant_permissions(["camera"], origin=URL.rstrip("/"))
    pg = ctx.new_page()
    pg.goto(URL + "?test=1")
    # Choosing the camera, as Scanbot does: back cameras only, the one with a light first, then the most pixels.
    info = lambda i, label, caps, st: pg.evaluate("([i,l,c,s]) => window.__vpt.camInfo(i,l,c,s)", [i, label, caps, st])
    S25 = [
        info("front", "camera2 1, facing front", {"facingMode": ["user"], "width": {"max": 3648}, "height": {"max": 2736}}, {"facingMode": "user"}),
        info("wide", "camera2 2, facing back", {"facingMode": ["environment"], "width": {"max": 4000}, "height": {"max": 3000}}, {"facingMode": "environment"}),
        info("main", "camera2 0, facing back", {"facingMode": ["environment"], "torch": True, "width": {"max": 4080}, "height": {"max": 3060}}, {"facingMode": "environment"}),
        info("tele", "camera2 3, facing back", {"facingMode": ["environment"], "width": {"max": 4000}, "height": {"max": 3000}}, {"facingMode": "environment"}),
    ]
    rank = lambda l: pg.evaluate("l => window.__vpt.rankCams(l)", l)
    check("camera: the back camera with a light wins", rank(S25), "main")
    check("camera: without lights, the most pixels wins", rank([dict(c, torch=False) for c in S25]), "main")
    check("camera: never the front camera", rank([S25[0]]), "")
    check("camera: facing read from the label when the camera does not say", info("x", "Back camera", {}, {})["facing"], "environment")
    check("camera: pixels from the largest picture size", info("x", "", {"width": {"max": 1920}, "height": {"max": 1080}}, {})["pixels"], 1920 * 1080)
    check("camera: nothing to go on, leave it to Chrome", rank([info("a", "", {}, {}), info("b", "", {}, {})]), "")
    # The photo frame: which part of the camera picture is inside it.
    crop = lambda *a: pg.evaluate("a => window.__vpt.frameCrop.apply(null, a)", list(a))
    # A phone screen 390 x 844 showing a 1080 x 1920 upright camera picture, with the full-width 4:3 frame 293 high.
    c = crop(390, 844, 1080, 1920, 0, 200, 390, 292.5)
    check("frame: the crop is 4:3", round(c["w"] / c["h"], 2), 1.33)
    check("frame: the crop is within the picture", c["x"] >= 0 and c["y"] >= 0 and c["x"] + c["w"] <= 1080 and c["y"] + c["h"] <= 1920, True)
    check("frame: a frame filling the screen crops the visible part of the picture", crop(390, 844, 1080, 1920, 0, 0, 390, 844), {"x": 96, "y": 0, "w": 887, "h": 1920})
    check("frame: a frame in the middle of a picture shown at its own size", crop(100, 100, 100, 100, 10, 20, 40, 30), {"x": 10, "y": 20, "w": 40, "h": 30})
    pg.evaluate("e => {localStorage.setItem('vpt.v2', JSON.stringify([e])); localStorage.setItem('vpt.types', JSON.stringify({'12': 'Bag'})); localStorage.setItem('vpt.splash', '0');}", ENTRY)
    pg.goto(URL)
    pg.click("text=Scan a code")
    try:
        pg.wait_for_selector("h1:has-text('Sample - Dark Roast')", timeout=8000); got = "Sample - Dark Roast"
    except Exception:
        got = pg.evaluate("(document.querySelector('.scan-msg') || {}).innerText || ''")
    check("scan: reading the code from the camera opens the item", got, "Sample - Dark Roast")
    check("scan: the camera is let go after", pg.evaluate("[...document.querySelectorAll('video')].every(v => !v.srcObject || v.srcObject.getTracks().every(t => t.readyState === 'ended'))"), True)
    # Moving to the cupboard and saying it's out of its container frees the code.
    pg.goto(URL); pg.wait_for_selector(".swipe")
    pg.click("text=Sample - Dark Roast"); pg.click("button:has-text('Move')")
    pg.click("#sheet >> text=Cupboard")
    pg.click("#sheet >> text=Yes, it's out"); pg.wait_for_timeout(500)
    e1 = pg.evaluate("JSON.parse(localStorage.getItem('vpt.v2'))[0]")
    check("cupboard: it's out moves it and lets go of the code", [e1["location"], e1["code"], e1["size"], e1["tp"], e1["qr"]], ["Cupboard", "", "", "", ""])
    check("cupboard: says the code is free", pg.inner_text("#toast"), "Moved to the cupboard. AAA1 is free.")
    # Put it back for the photo checks below.
    pg.evaluate("e => localStorage.setItem('vpt.v2', JSON.stringify([e]))", ENTRY)
    # Taking an item photo in the app's camera, from the add form.
    pg.goto(URL); pg.click("text=Add manually"); pg.wait_for_selector("text=Take photo")
    pg.click(".pacts >> text=Take photo")
    pg.wait_for_selector(".shutter:not([disabled])", timeout=8000)
    check("photo: the camera opens with the frame and its prompt", pg.evaluate("!!document.querySelector('.pframe') && document.querySelector('.pmsg b').textContent"), "Frame the food or its package")
    pg.click(".shutter")
    pg.wait_for_selector("img.ptile", timeout=8000)
    check("photo: back on the form with the new photo", pg.evaluate("document.querySelector('img.ptile').alt"), "Current photo")
    size = pg.evaluate("new Promise(r => { const i = document.querySelector('img.ptile'); const f = () => r([i.naturalWidth, i.naturalHeight]); i.complete ? f() : i.onload = f; })")
    check("photo: saved at 960 by 720", size, [960, 720])
    check("photo: the camera is let go after", pg.evaluate("[...document.querySelectorAll('video')].every(v => !v.srcObject || v.srcObject.getTracks().every(t => t.readyState === 'ended'))"), True)
    # Closing the camera without taking a photo leaves the form as it was.
    pg.click(".pacts >> text=Retake photo"); pg.wait_for_selector(".pframe")
    before = pg.evaluate("document.querySelector('img.ptile') && document.querySelector('img.ptile').src")
    pg.click("[aria-label='Close the camera']"); pg.wait_for_selector("img.ptile")
    check("photo: closing keeps the photo there was", pg.evaluate("document.querySelector('img.ptile').src"), before)
    # From an item with no photo.
    pg.goto(URL); pg.click("text=Sample - Dark Roast"); pg.click("text=Add a photo")
    pg.wait_for_selector(".shutter:not([disabled])", timeout=8000); pg.click(".shutter")
    pg.wait_for_selector("h1:has-text('Sample - Dark Roast')", timeout=8000); pg.wait_for_timeout(300)
    check("photo: an item gets its photo and stays on its screen", pg.evaluate("JSON.parse(localStorage.getItem('vpt.v2'))[0].photo !== ''"), True)
    b.close()
sys.exit(1 if fails else 0)
