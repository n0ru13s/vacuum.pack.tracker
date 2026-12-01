# Vacuum Pack Tracker: notes for working on this repository

A personal, installable web app that replaces the Zwilling Fresh & Save app. It tracks what is in each vacuum bag or container, where it is stored, and when to use it by. Owner: Peter (GitHub `n0ru13s`).

Read `docs/DESIGN.md` before changing any screen, and `docs/ROADMAP.md` for what is planned.

## How it is built

- One page, no build step, no framework: `index.html` holds the markup, styles, and script.
- Hosted on GitHub Pages from the `main` branch root. All paths are relative because the site lives under `/vacuum.pack.tracker/`.
- `sw.js` caches the app for offline use. The page itself is fetched from the network first, falling back to the saved copy when offline or slow; other files are served from the saved copy and refreshed in the background. **Bump `CACHE` in `sw.js` with every release**, or phones keep the old files.
- Ad blockers that rewrite pages (AdGuard on Android does) can remove `<link rel="manifest">`, which makes Chrome say "This app cannot be installed". A small script in the head puts the link back, and `sw.js` fetches the page with `cache: "reload"` so a rewritten copy is not kept. Do not remove either. To see what a phone really received, use `chrome://inspect/#devices` with USB debugging; it may need `adb devices` run once on the computer before the phone asks for permission.
- Changing the app icon means new file names, not new pictures under the old names. Chrome treats an icon address as permanent for installed apps.
- `vendor/jsqr.js` is the QR reader used when the browser has no `BarcodeDetector`.
- Bump `VERSION` at the top of the script in `index.html` and add a line to `CHANGELOG.md` with every release.

## Where data lives

Everything stays on the phone. There is no server.

- Entries: `localStorage` key `vpt.v2`, a JSON array.
- Container type names: `localStorage` key `vpt.types`, a map from type key to a name such as "Bag".
- Settings: `localStorage` keys `vpt.theme` (`light` or `dark`; absent means match the phone), `vpt.splash` (`0` turns the opening screen off), and `vpt.lastLoc` (the last location chosen).
- For the length of a visit only (`sessionStorage`): `vpt.onSplash` marks that the opening screen is showing, and `vpt.draft` holds a half-filled form across a refresh. The current screen is kept in `history.state`.
- Photos: IndexedDB database `vpt`, store `photos`, JPEG blobs at 960 by 720 (4:3), keyed by photo id.

Entry fields: `id`, `name`, `amount`, `notes`, `location`, `packed`, `useBy` (dates as `YYYY-MM-DD`), `photo`, `code`, `size`, `tp`, `qr`, `status` (`active` or `used`), `usedOn`, `modified`, `source`.

Never change these keys or field names without writing a migration. Peter's real data is in them.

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

This starts a local server and runs both test files in a phone-sized browser:

- `tests/logic_test.py` checks the date, code, and import logic directly, through a hook that only exists when the address ends in `?test=1`.
- `tests/smoke_test.py` walks through the main flows: splash, settings, theme, import (JSON and CSV), scanning by typed code, swipes, undo, move, add, history, renaming a type, backup, dark mode, and reduced motion.
- `tests/fixtures.py` builds made-up sample data with dates relative to today, so the tests do not go stale.

The same tests run automatically on every pull request and on `main` (`.github/workflows/test.yml`).

Rules for every change:

1. Run `sh tests/run.sh` before starting, so you know the starting point is green.
2. Add or update a test in the same change as the feature or fix. A bug fix gets a test that would have caught the bug.
3. Run the tests again before opening the pull request, and say in it how many checks passed.
4. Do not merge or ask for a merge while the automatic check is red.

The tests cannot cover the live camera, taking photos, the light, installing, or how gestures feel under a finger. Those need a real Android phone; say so in the pull request when a change touches them.

## Working with Peter

He is a designer. Mock up interface changes before building them, state what was and was not tested, and keep explanations short and plain.
