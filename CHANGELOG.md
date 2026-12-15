# Changelog

## 0.9.2 (2026-12-14)

- Fixed: the "Is it out of its container?" buttons were squashed to thin outlines. They're full height again.

## 0.9.1 (2026-12-06)

- A cleaner Backup file sheet with an on/off switch. The Settings row always opens it: when off it explains what the backup does before anything happens; when on it shows the file and when it was saved, with "Save it somewhere else" (and "Back up now" when a change is waiting).

## 0.9.0 (2026-12-06)

- Settings rearranged into three groups on cards (Your items, Keeping things safe, Look), with icons, plain values, and version and licence in a line at the bottom.
- Settings, History, Container types, and Alerts share a compact header: back arrow and title on one row, on the bag texture.
- Container types no longer show Zwilling's type numbers, and two types can't be given the same name.

## 0.8.2 (2026-12-06)

- Section counts sit beside each heading instead of at the far right, where they lined up with the days-left column. "Past date" now has its count too, in red.

## 0.8.1 (2026-12-05)

- Chrome on Android asks for permission again each visit, so the backup isn't fully automatic. Renamed it "Backup file". Opening the app no longer asks anything; only after a change that couldn't be saved does the list show "Not backed up since …" with a Back up button. "Download a backup" is now "Download a copy".

## 0.8.0 (2026-12-05)

- A new list header: the bag's diamond texture and seal line from the opening screen, the full name, and three figures in boxes: items, past date, and the time to the next one due.
- Automatic backup. Choose a file once in Settings; after every change the app rewrites it. If Chrome needs permission again, the list shows "Backup paused" with an Allow button.

## 0.7.1 (2026-12-05)

- Moving something with a container code to the cupboard asks whether it's out of its container. "Yes, it's out" lets go of the code, so the bag or container can be scanned for something new. "No, still sealed" keeps it. Changing "Where" in the edit form doesn't ask; the × beside the container does the same there.

## 0.7.0 (2026-12-05)

- Item photos are taken in the app's own camera, framed in a 4:3 window, so what you see is what's saved. Before, the phone's camera app took the photo and the app cut the middle out afterwards, often losing the top and bottom. "Choose from photos" picks one already taken.

## 0.6.9 (2026-12-05)

- The "Past date" section is sorted by place, in the same order as the rest of the list (cupboard, fridge, freezer), then by date. It was by date only.

## 0.6.8 (2026-12-05)

- Fixed: an item set to keep for 3 months showed "2 months" left. Months are now counted on the calendar, the same way the use-by date is set.

## 0.6.7 (2026-12-05)

- The scanner now opens the camera the way Scanbot's online scanner does, which focuses well on a Galaxy S25 where ours blurred. The first time, it looks at every camera and picks the back one with a light and the most pixels (the main camera). It asks for a full HD picture that Chrome does not crop or scale, and sets no focus or zoom. The 3x zoom from 0.6.6 is gone.

## 0.6.6 (2026-12-05)

- The scanner starts at 3x zoom instead of 2x. At 2x, codes still read only some of the time on a Galaxy S25.

## 0.6.5 (2026-12-05)

- The scanner starts zoomed in 2x, so you can hold the phone farther from the code, where the camera is sharp. Samsung phones in particular ignore the browser's focus requests and blur close up.

## 0.6.4 (2026-12-05)

- Scanner focus. On phones with several back cameras, the scanner now opens the main one, and asks it to keep focusing as you move. Before, Chrome could pick a camera that stays blurry close up.

## 0.6.3 (2026-12-04)

- Simpler notifications. One icon instead of two. The title says how many and when ("3 things to use today"), and the names are listed below it, one per line, so long names are never cut from the title. Things due on a later day are one line at the end ("1 more by Sunday"), rather than "the first is due…", which was wrong when everything was due the same day.

## 0.6.2 (2026-12-03)

- Fixed: alerts could stop without the app noticing. When the phone lost its notification address, for example after Chrome updated the installed app, the alerts service dropped the phone, and the app kept showing alerts as on. Each time the app opens, it now gets a new address if needed (without asking again) and signs up with the service afresh.

## Alerts service (2026-12-03)

- The service now records each hourly run (how many phones, how many were due, how many nudged, and any error) and shows the last two days at `/status`, as counts only. It also keeps Cloudflare's own logs.
- It notes the last nudge sent to each phone.
- Time-zone work is done once per zone and kept, to stay inside the free plan's 10 ms of computing time per run.
- The app is unchanged.

## 0.6.1 (2026-12-01)

- Alerts are switched on: the app now knows the alerts service's address, so Settings shows the Alerts row.

## 0.6.0 (2026-12-01)

- Alerts: a notification before something goes past its date, and a reminder each Monday for anything already past. Choose how far ahead (on the day, 3 days, 1 week) and morning or evening, and send a test alert to check it works.
- Only use-by dates and the phone's notification address go to the alerts service. The alert's words, with the item's name, place, and code, are written on the phone.
- The service itself is in the new `alerts/` folder and runs on Cloudflare. Until its address is put in the app, the Alerts row in Settings stays hidden, so nothing changes yet for anyone using the app.

## 0.5.4 (2026-12-01)

- The icon files have new names, so an installed app notices the new icon without being reinstalled. Chrome treats an icon's address as permanent and only looks again when the address changes; 0.5.3 swapped the picture but kept the old addresses.

## 0.5.3 (2026-12-01)

- New app icon: the red valve on the bag texture, taken from the opening screen. It replaces the snowflake. An installed app can take a day or so to show it; reinstalling shows it at once.

## 0.5.2 (2026-12-01)

- The app no longer holds back the browser's own install offer, so Chrome shows it when it chooses to. "Install the app" in Settings still works. The two custom install screens that were mocked up are not being built.

## 0.5.1 (2026-12-01)

- Fixed: Chrome on Android said "This app cannot be installed". An ad blocker (AdGuard) was rewriting the page and removing the line that points to the install settings, so Chrome found none. The app now puts that line back when it is missing.
- Fixed: the rewritten page could stay on the phone after the ad blocker was turned off. The app now fetches the whole page afresh each time it is online.
- Removed the temporary install test pages under `diag/`.

## 0.5.0 (2026-12-01)

- A hidden extra on the opening screen: tap the red circle and the drawn code lifts off the label and resolves into a working code that opens the app when scanned, for sharing it. Tap again, or anywhere else, to put it away. With reduced motion it appears at once.
- The drawn code on the label now has a slight corner smile. The three corner boxes and the nose are unchanged.

## 0.4.0 (2026-12-01)

- The list now runs Cupboard, Fridge, Freezer. The Add, Edit, and Move choices follow the same order.
- Each row shows the container's code as a tag in its own column, so codes line up down the list and can be matched to what is in your hand. Rows without a code leave the column empty.
- Lengths of time read in the largest unit that fits: days up to 13, weeks up to 8, months up to 23, then years. They are rounded down, so the time left is never overstated. This applies to the list, the item screen, History, and the opening screen.
- The "Used it up" swipe panel is now red.
- In the Past date section the count no longer repeats the word "past"; the red figure and the heading already say it. Screen readers still hear "past date".
- Section headings are bolder.
- Temporary: install test pages under `diag/`, for the Android install problem. They are not part of the app.

## 0.3.1 (2026-11-29)

- Fixed: pulling down on the opening screen now refreshes the app. Pull past the marker and release.
- Fixed: a refresh stays on the screen you were on, without the opening screen appearing over it, and Back still works. A refresh while adding or editing keeps what you typed.
- A refresh now fetches the newest version straight away when online, so updates no longer need the app opened twice. Offline, or on a slow connection, the saved copy is used.
- Tests: logic checks for dates, codes, and imports; more flow checks (CSV import, dark mode, reduced motion, button names); sample data that does not go stale; one command to run everything; an automatic check on every pull request. No change to how the app behaves.

## 0.3.0 (2026-11-29)

- Dark mode for the whole app. A Theme control offers Match phone, Light, and Dark.
- A Settings screen, opened with a gear at the top right of the list. It holds the theme, a switch for the opening screen, container types (which can be renamed), history, import, backup, install, version, and licence. The three-dot menu is gone.
- History is grouped by month and shows how long each item was kept and whether it was used early or late. A used-up item offers "Put back" and "Pack again".
- Swipe a row left to mark it used, with Undo. Swipe right to open the move menu.
- Transitions: screens slide when moving forward and back, sheets slide up and down, and messages fade in. They are switched off when the phone asks for reduced motion.
- Fixed: the "Past date" heading was grey and is now red.

## 0.2.0 (2026-11-28)

- Splash screen on launch, drawn as a vacuum bag with a label. The label shows how many items are sealed, how many are past date, and the next one due. Swipe up to open the app. Follows the phone's light or dark setting.

## 0.1.0 (2026-11-28)

First version.

- List grouped by location, with past-date items pinned on top.
- Item screen with photo, days left, and "Used it up".
- Add and edit form with a swipeable keep-for ruler, name suggestions from earlier entries, and optional amount.
- Scanner for Zwilling Fresh & Save codes, with exact matching on the printed code, a typed-code fallback, and a one-time question per container type.
- Photos, history of used-up items, import of Zwilling exports, and backup and restore.
- Installable and usable offline.
