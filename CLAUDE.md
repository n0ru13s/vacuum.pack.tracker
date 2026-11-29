# Vacuum Pack Tracker: notes for working on this repository

A personal, installable web app that replaces the Zwilling Fresh & Save app. It tracks what is in each vacuum bag or container, where it is stored, and when to use it by. Owner: Peter (GitHub `n0ru13s`).

Read `docs/DESIGN.md` before changing any screen, and `docs/ROADMAP.md` for what is planned.

## How it is built

- One page, no build step, no framework: `index.html` holds the markup, styles, and script.
- Hosted on GitHub Pages from the `main` branch root. All paths are relative because the site lives under `/vacuum.pack.tracker/`.
- `sw.js` caches the app for offline use (serve from cache, refresh in the background). **Bump `CACHE` in `sw.js` with every release**, or phones keep the old files.
- `vendor/jsqr.js` is the QR reader used when the browser has no `BarcodeDetector`.
- Bump `VERSION` at the top of the script in `index.html` and add a line to `CHANGELOG.md` with every release.

## Where data lives

Everything stays on the phone. There is no server.

- Entries: `localStorage` key `vpt.v2`, a JSON array.
- Container type names: `localStorage` key `vpt.types`, a map from type key to a name such as "Bag".
- Settings: `localStorage` keys `vpt.theme` (`light` or `dark`; absent means match the phone), `vpt.splash` (`0` turns the opening screen off), and `vpt.lastLoc` (the last location chosen).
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
- Colours and type are the tokens at the top of the stylesheet, with a dark set beside the light one. Use the tokens, never a literal colour, or dark mode breaks. Red is only for items past date.
- Motion respects reduced-motion; keep new animations short and switch them off under it.
- Photos are 4:3 everywhere: list thumbnail, item screen, and form preview.
- Keep it one file unless there is a strong reason. Do not add a build step.

## Testing

```
python3 -m http.server 8766        # from the repository root
python3 tests/smoke_test.py        # needs Playwright for Python
```

The smoke test imports `tests/sample-export.json` (made-up data) and walks through the main flows in a phone-sized browser. It cannot test the live camera, photo capture, the light, or installing; those need a real Android phone.

## Working with Peter

He is a designer. Mock up interface changes before building them, state what was and was not tested, and keep explanations short and plain.
