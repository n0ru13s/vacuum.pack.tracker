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
    devs = lambda *labels: [{"kind": "videoinput", "label": l, "deviceId": "id" + str(i)} for i, l in enumerate(labels)]
    pick = lambda d: pg.evaluate("d => window.__vpt.pickCam(d)", d)
    check("camera: the main back camera on a phone with several", pick(devs("camera2 2, facing back", "camera2 1, facing front", "camera2 0, facing back")), "id2")
    check("camera: camera2 0 is not confused with camera2 03", pick(devs("camera2 03, facing back", "camera2 0, facing back")), "id1")
    check("camera: any back camera when none is the main one", pick(devs("Front camera", "Back camera")), "id1")
    check("camera: nothing to go on, leave it to Chrome", pick(devs("", "")), "")
    tune = lambda c: pg.evaluate("c => window.__vpt.camTune(c)", c)
    check("focus: keeps focusing when the camera can", tune({"focusMode": ["manual", "single-shot", "continuous"]}), {"focusMode": "continuous"})
    check("focus: asks for nothing the camera does not offer", tune({"focusMode": ["manual"]}), {})
    check("focus: a camera that says nothing", tune({}), {})
    check("zoom: starts at 3x when the camera can zoom", tune({"zoom": {"min": 1, "max": 10}}), {"zoom": 3})
    check("zoom: only as far as the camera goes", tune({"zoom": {"min": 1, "max": 1.6}}), {"zoom": 1.6})
    check("zoom: a camera that stops at 2.5x", tune({"zoom": {"min": 1, "max": 2.5}}), {"zoom": 2.5})
    check("zoom: none when the camera has almost no zoom", tune({"zoom": {"min": 1, "max": 1.2}}), {})
    check("zoom: together with focus", tune({"focusMode": ["continuous"], "zoom": {"min": 1, "max": 8}}), {"focusMode": "continuous", "zoom": 3})
    pg.evaluate("e => {localStorage.setItem('vpt.v2', JSON.stringify([e])); localStorage.setItem('vpt.types', JSON.stringify({'12': 'Bag'})); localStorage.setItem('vpt.splash', '0');}", ENTRY)
    pg.goto(URL)
    pg.click("text=Scan a code")
    try:
        pg.wait_for_selector("h1:has-text('Sample - Dark Roast')", timeout=8000); got = "Sample - Dark Roast"
    except Exception:
        got = pg.evaluate("(document.querySelector('.scan-msg') || {}).innerText || ''")
    check("scan: reading the code from the camera opens the item", got, "Sample - Dark Roast")
    check("scan: the camera is let go after", pg.evaluate("[...document.querySelectorAll('video')].every(v => !v.srcObject || v.srcObject.getTracks().every(t => t.readyState === 'ended'))"), True)
    b.close()
sys.exit(1 if fails else 0)
