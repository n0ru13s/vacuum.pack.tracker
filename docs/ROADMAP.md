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
- [x] A new app icon: the valve. (0.5.3)

## Now: alerts

- [x] Design the alert screens and wording.
- [x] Build the alerts service (`alerts/`) and the app side. (0.6.0)
- [x] Peter: create a free Cloudflare account and connect it to this repository, folder `alerts`. The Worker is `vacuum-pack-alerts`.
- [x] Put the service's address in the app (`ALERTS_URL` in `index.html`) so the Alerts row appears. (0.6.1)
- [ ] Try it on the phone: turn on, send a test alert, and live with it for a couple of weeks.

## Ideas, not committed

- Syncing between devices.
- Packaging as an Android app if web alerts prove unreliable.
- A dark theme.
