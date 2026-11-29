# Vacuum Pack Tracker

An alternative to the Zwilling Fresh & Save app: a small installable web app for tracking vacuum-packed food. It records what is in each bag or container, where it is stored, and when to use it by.

- Scan the QR code on a Zwilling Fresh & Save bag or container lid, type its printed code, or add an item without one.
- Entries and photos are saved on the phone only. Nothing is sent anywhere.
- "Download a backup" keeps a copy. "Import" restores a backup or brings in a Zwilling Fresh & Save export (JSON or CSV).

## Install on Android

Open the site in Chrome, then choose "Add to Home screen" from the menu.

## Files

- `index.html` is the whole app.
- `jsqr.js` is the [jsQR](https://github.com/cozmo/jsQR) library (Apache 2.0), used when the browser has no built-in QR reader.
- `sw.js` and `manifest.webmanifest` make it installable and usable offline.

Not affiliated with Zwilling.
