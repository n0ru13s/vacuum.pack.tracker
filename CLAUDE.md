# Vacuum Pack Tracker: notes for working on this repository

A personal, installable web app that replaces the Zwilling Fresh & Save app. It tracks what is in each vacuum bag or container, where it is stored, and when to use it by. Owner: Peter (GitHub `n0ru13s`).

Read `docs/DESIGN.md` before changing any screen, and `docs/ROADMAP.md` for what is planned.

## How it is built

- One page, no build step, no framework: `index.html` holds the markup, styles, and script. The one exception is `alerts.js`, the alert wording, which the page and `sw.js` both load so the words are written in one place.
- Hosted on GitHub Pages from the `main` branch root. All paths are relative because the site lives under `/vacuum.pack.tracker/`.
- `sw.js` caches the app for offline use. The page itself is fetched from the network first, falling back to the saved copy when offline or slow; other files are served from the saved copy and refreshed in the background. **Bump `CACHE` in `sw.js` with every release**, or phones keep the old files.
- Ad blockers that rewrite pages (AdGuard on Android does) can remove `<link rel="manifest">`, which makes Chrome say "This app cannot be installed". A small script in the head puts the link back, and `sw.js` fetches the page with `cache: "reload"` so a rewritten copy is not kept. Do not remove either. To see what a phone really received, use `chrome://inspect/#devices` with USB debugging; it may need `adb devices` run once on the computer before the phone asks for permission.
- Changing the app icon means new file names, not new pictures under the old names. Chrome treats an icon address as permanent for installed apps.
- `vendor/jsqr.js` is the QR reader used when the browser has no `BarcodeDetector`.
- Bump `VERSION` at the top of the script in `index.html` and add a line to `CHANGELOG.md` with every release.

## Where data lives

Everything stays on the phone, with one exception: when alerts are on, the alerts service is sent the use-by dates, the phone's notification address, its time zone, and the alert settings. Never names, photos, or notes.

- Entries: `localStorage` key `vpt.v2`, a JSON array.
- Container type names: `localStorage` key `vpt.types`, a map from type key to a name such as "Bag".
- Alerts: `localStorage` key `vpt.alerts` (`on`, `id`, `lead`, `slot`, `upcoming`, `past`). The `id` is a random string that stands for this phone at the service. A copy of the sealed items for the offline worker lives in the browser cache `vpt-data`; `sw.js` must not delete it when clearing old caches.
- Backup file: `localStorage` key `vpt.backup` (`on`, `name`, `last`, `dirty`). The chosen file's handle is kept in IndexedDB, store `handles`, key `backup`. After every save the app rewrites that file 2 seconds later with the same content as "Download a backup". Chrome on Android forgets the permission between visits, so a change that can't be saved sets `dirty` and the list shows "Not backed up since …" with a Back up button; opening the app without changes asks nothing. The app can't know the file's folder, only its name.
- Settings: `localStorage` keys `vpt.theme` (`light` or `dark`; absent means match the phone), `vpt.splash` (`0` turns the opening screen off), and `vpt.lastLoc` (the last location chosen).
- For the length of a visit only (`sessionStorage`): `vpt.onSplash` marks that the opening screen is showing, and `vpt.draft` holds a half-filled form across a refresh. The current screen is kept in `history.state`.
- Photos: IndexedDB database `vpt` (version 2), store `photos`, JPEG blobs at 960 by 720 (4:3), keyed by photo id. They are taken in the app's own camera (the `photo` screen), cropped to the 4:3 frame shown on screen.

Entry fields: `id`, `name`, `amount`, `notes`, `location`, `packed`, `useBy` (dates as `YYYY-MM-DD`), `photo`, `code`, `size`, `tp`, `qr`, `status` (`active` or `used`), `usedOn`, `modified`, `source`.

Never change these keys or field names without writing a migration. Peter's real data is in them.

## Alerts

- `alerts/` is a Cloudflare Worker, deployed by Cloudflare from that folder on every change to `main`. It keeps each phone's dates and notification address, and once an hour nudges the phones whose morning (8) or evening (18) it is and that have something due. Its signing key is made by the service and never appears in this repository.
- The nudge is empty. `sw.js` receives it and writes the notification with `alerts.js`, from the copy of the items in the `vpt-data` cache.
- `ALERTS_URL` in `index.html` is the service's address, `https://vacuum-pack-alerts.norules.workers.dev`. While it is empty the app does not offer alerts. The Worker's name in Cloudflare must stay `vacuum-pack-alerts`, matching `name` in `alerts/wrangler.jsonc`, or its builds fail.
- If the rules for when to alert change, change them in both `alerts/src/index.js` (`shouldAlert`, which decides whether to nudge) and `alerts.js` (`compose`, which decides what to say).

## Zwilling QR codes

Two link formats carry the same three values:

- `zwilling://zwillingapp/food-storage/in/?tc=12ML74&s=l&cc=28O2`
- `https://cwa.app.link/food-storage?tc=32IC91&s=m&cc=38B9`

`cc` is the code printed beside the QR and is what entries are matched on. `s` is the size (`s`, `m`, `l`). `tc` is a product type code; the app uses its first two characters as the type key and asks the user once what to call each type. The Zwilling export writes a container as `12 / S / 4I8R`, which is type key, size, code. The meaning of the type numbers is not confirmed.

## Conventions

- Interface text: plain words, Canadian spelling, sentence case, no jargon. Say "container", not "bag", for the thing with a code.
- Never put user-supplied text into the page as markup. Build elements with the `h()` helper and `textContent`.
- Colours and type are the tokens at the top of the stylesheet, with a dark set beside the light one. Use the tokens, never a literal colour, or dark mode breaks. Red is only for items past date and the "Used it up" swipe panel.
- Motion respects reduced-motion; keep new animations short and switch them off under it.
- Photos are 4:3 everywhere: list thumbnail, item screen, and form preview.
- Keep it one file unless there is a strong reason. Do not add a build step.

## Testing

```
sh tests/run.sh        # needs Python 3 and Playwright for Python
```

This starts a local server and runs the test files in a phone-sized browser:

- `tests/logic_test.py` checks the date, code, and import logic directly, through a hook that only exists when the address ends in `?test=1`.
- `tests/smoke_test.py` walks through the main flows: splash, settings, theme, import (JSON and CSV), scanning by typed code, swipes, undo, move, add, history, renaming a type, backup, dark mode, and reduced motion.
- `tests/scan_test.py` checks which camera is chosen, scans a real container code shown by a stand-in camera, and takes an item photo through the 4:3 frame.
- `tests/backup_test.py` checks the list header's figures, the backup file, and the Settings layout (groups, compact header, no type numbers, no duplicate type names), with a stand-in for the phone's save dialog.
- `tests/alerts_test.py` loads the alerts service in the browser with stand-in storage and a stand-in push service.
- `tests/alerts_app_test.py` covers the alert wording, the Alerts screens, exactly what is sent to the service, and a real nudge delivered to the offline worker. That last part needs the full Chromium (`channel="chromium"`), which `playwright install chromium` provides.
- `tests/fixtures.py` builds made-up sample data with dates relative to today, so the tests do not go stale.

The same tests run automatically on every pull request and on `main` (`.github/workflows/test.yml`).

Rules for every change:

1. Run `sh tests/run.sh` before starting, so you know the starting point is green.
2. Add or update a test in the same change as the feature or fix. A bug fix gets a test that would have caught the bug.
3. Run the tests again before opening the pull request, and say in it how many checks passed.
4. Do not merge or ask for a merge while the automatic check is red.

The tests cannot cover the phone's real save dialog or whether Chrome keeps the backup permission between visits, the live camera, taking photos, the light, installing, a notification arriving on a real phone, or how gestures feel under a finger. Those need a real Android phone; say so in the pull request when a change touches them.

## Working with Peter

He is a designer. Mock up interface changes before building them, state what was and was not tested, and keep explanations short and plain.
