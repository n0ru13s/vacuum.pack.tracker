# Design decisions

The design was worked out as mockups before the build. This records what was decided and why, so later changes stay consistent.

## Direction: "Ledger"

A quiet typographic list. Ink on warm paper, one typeface for text and a monospace for numbers and codes. Colour appears only when something needs attention: red for items past date, and for the "Used it up" swipe.

Two other directions were mocked up and set aside: "Countdown" (dark, built around a single use-next item) and "Shelf" (a photo grid).

| Token | Value |
|---|---|
| Background | `#F6F6F3` |
| Ink | `#141412` |
| Secondary text | `#5E5E58` |
| Row rule | `#DEDED8` |
| Outline | `#BDBDB5` |
| Past date | `#B3361B` |
| Text | Hanken Grotesk |
| Numbers and codes | JetBrains Mono |

## List

- The list is the product, so it starts right under the header. Since 0.8.0 the header carries three figure boxes (see "List header" below); they replaced the one-line summary.
- Each section heading has its count right beside it, Past date included (in red). Counts stay away from the right edge so they aren't read as part of the days-left column.
- Section headings are bold capitals, so the places read as the structure of the list.
- Past-date items are pinned first. Everything else is grouped by where it is stored: Cupboard, Fridge, Freezer.
- Each row: a 4:3 thumbnail, the name on one line (cut off with an ellipsis), the amount beneath when there is one, the container code as an outlined tag in its own column, and the time left as a single number on the right.
- The code column has a fixed width so codes line up and can be scanned down the list against the container in hand. A row without a code leaves it empty. History rows do not show it.
- Time reads in the largest unit that fits: days up to 13, weeks up to 8, months up to 23, then years, rounded down so the time left is never overstated. In the Past date section the red figure and the heading carry "past", so the row shows the unit alone and the code column stays aligned; screen readers still hear "past date".
- Items without a photo show the first letter of the name in an outlined box of the same shape, so rows stay aligned.
- Two labelled buttons sit at thumb reach: "Scan a code" (main) and "Add manually". An icon alone was judged not obvious enough.

## Item screen

Photo, name, notes, then the days left as the main figure with the use-by date and a thin bar from packed date to use-by date. Facts follow: where, amount, keeping for, container. "Used it up" is the main button, with "Move" beside it.

An item with no photo keeps the photo area as an empty frame that takes a photo when tapped.

## Add and edit

- The two screens are the same form in the same order, so there is only one layout to learn.
- Fields: photo, name, amount or weight (optional), notes, where, keep for, packed on, container.
- A name and an optional amount replaced an earlier "from or amount" field that tried to do two jobs.
- **Keep for** is a swipeable ruler: days, then weeks, then months, with the use-by date shown beside the length. This follows the Zwilling app's timeline, which was fast to use. Tapping the use-by date allows an exact date.
- **Name suggestions** appear as pills under the name on the add screen, drawn from every earlier entry, most recent first, narrowing as you type. Tapping one fills in the whole earlier record except the dates. An "Undo" line follows, and every text field has a clear button.
- Add opens with today as the packed date, 3 months as the length, and the last-used location.

## Scanner

- Full-screen camera with a square frame, a labelled "Light" button, and "Type the code instead".
- A scan goes straight to the right place: the item screen if the container is in use, otherwise the add screen with the container filled in.
- The first time a new container type is scanned, the app asks what to call it (Bag, Container, or another name), once.
- The word is "container", because codes are on both bags and lids.

## Photos

4:3 landscape, the standard phone camera shape, used at every size so the preview on the form matches the item screen and the list.

Photos are taken in the app's own camera, not the phone's camera app. A full-width 4:3 window sits over the camera picture, with the rest dimmed and faint thirds lines, so what is inside the window is exactly what is saved. Above it: "Frame the food or its package" and "Only what's inside the frame is saved", since the photo is as often the original package or the food as the bag. Below: a round shutter, and "Choose from photos" for one already taken (cropped to 4:3 from the middle). The Light button shows when the camera has one. The camera opens the same way as the scanner's.

## Splash

The splash is the bag itself: the embossed diamond texture, the double seal line, and the red valve, with the name on a pale label laid out like the real Zwilling labels (a code square with a four-character code beneath, which is the version number).

- The label carries a summary: items sealed, items past date in red, and the next item due. With nothing past date the red figure is left out; with no items the label shows the name only.
- It appears on every launch and is swiped up to dismiss. Tapping "Swipe up" or pressing Enter also dismisses it.
- Pulling down on it refreshes the app: a small marker follows the pull and reads "Release to refresh" past the threshold. After the refresh the splash is still there.
- A refresh on any other screen stays on that screen and does not bring the splash back.
- It has light and dark versions that follow the theme. The label stays light in both because it is a paper label. It can be turned off in Settings.
- The label uses the full name, "Vacuum Pack Tracker". The list title and the home screen icon use "Vacuum Pack", because Android cuts icon labels at about 12 characters.

Two earlier splash ideas were set aside: a plain icon-and-name screen (too generic), and a version built around one large number (really a home screen).
- The drawn code is a mark, not a working code: three corner boxes, a nose, and a slight corner smile in the loose dots. It should read as a code first and a face second.
- Hidden extra: tapping the red circle (the valve) opens a working code for sharing the app. The circle presses in and a ring spreads from it, the drawn code lifts off the label as a card, and its squares resolve into the real pattern from the centre outward, in about three quarters of a second. The card sits below the circle so the circle stays whole. Tapping the circle, the card, or anywhere else puts it away; swiping up still opens the app. Under reduced motion it appears at once.
- The working code carries the app's address, which is fixed in the script (`EGG_BITS`). If the app ever moves, regenerate it; a test checks that it still reads as the address.

## App icon

The icon is the valve from the opening screen: the red dot in its grey ring, centred on the pale bag texture. It is the one mark that belongs only to this app, and the pale ground reads on both light and dark wallpapers.

- One fixed icon. A home-screen icon cannot switch between light and dark, and the single-colour "themed" version Android offers was tried and rejected because it loses the red.
- Other directions set aside: the valve on ink, the seal with the valve, the smiling code, a whole bag in miniature, and six further treatments of the valve (cropped, off-centre, moulded, red ground, ink with a pale ring, heavy ring).
- The source is `icons/valve.svg`. The three PNGs are exported from it: 192 and 512 pixels, and a 512 pixel copy for Android to crop. The valve sits inside the central 80% circle so no crop cuts into it.
- If the icon ever changes again, give the files new names. Chrome only re-reads an installed app's icon when its address changes.

## Dark mode

The same ledger on an ink ground, matching the dark splash.

| Token | Light | Dark |
|---|---|---|
| Background | `#F6F6F3` | `#141412` |
| Sheet | `#F6F6F3` | `#1E1E1B` |
| Ink | `#141412` | `#F1F0EA` |
| Secondary text | `#5E5E58` | `#A3A39B` |
| Row rule | `#DEDED8` | `#2B2B27` |
| Outline | `#BDBDB5` | `#4A4A44` |
| Past date | `#B3361B` | `#F0705A` |

- Filled buttons flip to off-white with dark text. The past-date red is lifted in dark so it stays readable.
- Sheets sit one step lighter than the ground in dark, so they separate from the page.
- The scanner is always dark. Photos are left as they are.
- Theme has three options, "Match phone" (the default), "Light", and "Dark", because a single switch cannot say "follow my phone".

## Settings

A screen of its own, opened with a gear at the top right of the list. A gear replaced the three dots because there is no longer a menu to open.

Installing uses the browser's own prompt. The app does not hold it back or replace it; the full-screen and card versions on the canvas were set aside. "Install the app" in Settings asks the browser for the same prompt, and shows written steps when the browser has none to give.

Sections: Appearance (theme, and a switch for the opening screen), Containers (rename container types), Your data (history, import, backup), About (install, version, licence).

History lives here rather than on the list, so the list holds live items only.

## History

- A one-line summary: how many items were used up and the average days kept.
- Grouped by the month an item was used, newest first.
- Each row shows when it was used and how that compared with its use-by date ("29 days early", "on the day"). The number on the right is days kept.
- A used-up item has the same layout as a live one, with "Put back" for mistakes and "Pack again", which opens the add form filled in from that record.
- For entries imported from Zwilling, the used date is the last time Zwilling changed the record, which is an estimate.

## Row swipes

- Swipe left reveals a red "Used it up" panel. A short swipe leaves it open to tap; a long swipe completes it. Undo follows for five seconds.
- Swipe right reveals a pale "Move" panel and always opens the move menu, since a place still has to be chosen.
- Red marks the action that removes the item from the list; pale marks the one that only relocates it.
- The item screen keeps its "Used it up" and "Move" buttons, so nothing depends on knowing the swipes.

## Motion

- Screens slide a short distance and fade: in from the right going forward, from the left going back.
- Sheets slide up and their backdrop fades in; closing reverses it.
- Messages rise and fade in. Rows spring back or slide away when swiped.
- All of it is switched off when the phone asks for reduced motion.

## Alerts

People do not open a freezer list every day, so the app has to speak up. Alerts are reached from Settings.

- **Before turning on:** one sentence on what alerts do, a plain statement of what leaves the phone, and one button. The phone then asks for permission.
- **Settings:** how far ahead (on the day, 3 days, 1 week), time of day (morning or evening), and two switches: things coming up, and a reminder each Monday for anything past date. One check: "Send a test alert". A "Next alert" line was mocked up and dropped; the test alert proves more, and a date worked out on the phone could be wrong if the service had stopped.
- **The wording** names the item, its place, and its code, so the right container can be pulled without opening the app. Several items share one alert. Days with nothing due are silent.
- **Privacy:** the service is sent only use-by dates, the address the phone's notifications go to, its time zone, and the settings. It nudges the phone with an empty message, and the phone writes the words from its own copy of the items. Turning alerts off deletes the phone's record.
- **Notification wording (0.6.3):** one icon, the valve on the left; no picture on the right. The title says only how many and when, such as "3 things to use today" or "1 thing to use by Sunday", so it never gets cut off. Names go in the body, one per line, at most five, then "2 more". If things fall on different days, the title counts the soonest day and the rest is one last line, such as "1 more by Sunday". Past date, on Mondays: "2 things are past date", names below. Whether the unopened notification keeps the line breaks needs checking on the phone.
- **Why a service:** the first plan used a private GitHub repository and a key pasted into the app, which only the owner could have used. A small shared service (`alerts/`, a Cloudflare Worker) lets anyone turn alerts on with one tap.
- The Alerts row stays hidden until the service's address is set in the app (`ALERTS_URL`).

## List header (0.8.0)

The header is the bag from the opening screen: its grey, its embossed diamond lines, and its seal line along the bottom edge, so it reads as a separate area from the list. The title is the full name, "Vacuum Pack Tracker", at 26 so it fits beside Settings on a 360-wide phone. Below it, three figures in rounded boxes, filled like the opening screen's label: items; past date (red only when there is one); and the time to the next item due ("5 days to next", "4 weeks to next", "Today", or a dash when nothing is sealed). In dark mode the bag and boxes use the dark set.

## Backup file (0.8.1)

Settings, Your data: "Backup file". The first tap opens the phone's own save dialog once; from then on the app rewrites that one file after every change (one file, updated in place), with the same content as "Download a copy", so "Import a backup" restores it. Chrome on Android forgets its permission between visits, so it isn't called automatic. Opening the app asks nothing. After a change that couldn't be saved, the list shows a dark note under the figures, "Not backed up since 10:21 p.m." (or a date if not today), with a small light "Back up" button; one tap gives Chrome its OK and saves, and later changes in that visit save on their own. The Settings row reads "On" with the file name and last save, or "Not saved" with "Not backed up since …". Tapping the row, in any state, opens one sheet (0.9.1): "Backup file" with a switch beside the title. Off, it explains what it does and that turning it on opens the phone's save screen; nothing happens until the switch is turned on. On, it shows the file as a card (name, and "Saved today at 12:59 a.m." or "Not backed up since …"), the restore line, and "Save it somewhere else" (plus "Back up now" when a change is waiting). Switching it off leaves the file where it is. The app is only told the file's name, never its folder, so it doesn't show a path. The note is ink, not red: red stays for past date. Browsers without the save dialog don't show the row.

## Settings and the screens reached from it (0.9.0)

These screens share a compact header: the back arrow and the title on one row, at 26, on the bag texture with the seal line, like the list header but about half as tall. Content sits on cards (the label colour, thin edge, 14 px corners) under small grey group headings, so each group reads as one thing.

- Settings has three groups, most used first: Your items (history, container types), Keeping things safe (alerts, backup file, download a copy, import), and Look (theme, opening screen). Each row has a small line icon. Values are plain words ("2 named", "On", "Mornings, on the day"), not code-style type. "Install the app" is a card at the top, shown only before the app is installed. Version and licence are a small line at the bottom, with "Everything is saved on this phone only".
- History: the summary line, then one card per month with its count beside the month name.
- Container types: one card, each type with its item count. Zwilling's type numbers are not shown; they are an internal detail. Two types can't share a name: renaming to a name already used says "You already have a type called Bag. Choose a different name."
- Alerts: when on, cards for on/off, when to tell me, what to tell me about, and the test alert; the note on what leaves the phone is a small line at the bottom. When off, the explanation and button as before.

The item screen, add and edit, and the camera screens keep their own headers.
