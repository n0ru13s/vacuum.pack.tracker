# Roadmap

## Now: get it onto the phone

- [ ] Turn on GitHub Pages (Settings, Pages, deploy from `main`, root).
- [x] Install from Chrome with "Add to Home screen". (Fixed in 0.5.1; an ad blocker was removing the install settings line.)
- [ ] Import the Zwilling export from the menu.

## Next: test on the phone

These could not be tested without a real device.

- [ ] Live scanning of a bag label and a container lid, including the clear CPMN label that would not read from a still photo.
- [ ] Taking a photo, and how it looks at list size.
- [ ] The Light button.
- [ ] The keep-for ruler: speed, snapping, and whether the stops are the right ones.
- [ ] The splash swipe and the row swipes: distances and feel under a finger.
- [ ] Dark mode on the phone, including the date pickers.
- [ ] Working offline after the first visit.

## Then: fixes from a week of use

- [ ] Decide the label for "Move" ("Move to…" or "Change location").
- [ ] Decide whether a scan of a known container should pause to confirm the code.
- [ ] Decide whether imported names keep the dash ("Detour - Bottle Neck").
- [ ] Anything else that comes up.

## Designed, waiting on a decision

- [x] Install prompt on first visit: decided. Use the browser's own prompt, not a custom screen. "Install the app" stays in Settings.
- [ ] A new app icon, drawn by Peter. Needs `icons/icon-192.png`, `icons/icon-512.png`, and `icons/icon-maskable-512.png`.

## Later: alerts

- [ ] Show a count of past-date items on the app icon (partly in place).
- [ ] Create a second, private repository for use-by dates and the phone's delivery address.
- [ ] Add a daily scheduled GitHub Action that sends an alert when something is due.
- [ ] Add a setting in the app to turn alerts on and connect it to that repository.

## Ideas, not committed

- Syncing between devices.
- Packaging as an Android app if web alerts prove unreliable.
- A dark theme.
