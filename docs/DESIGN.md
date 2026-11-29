# Design decisions

The design was worked out as mockups before the build. This records what was decided and why, so later changes stay consistent.

## Direction: "Ledger"

A quiet typographic list. Ink on warm paper, one typeface for text and a monospace for numbers and codes. Colour appears only when something needs attention: red for items past date.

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

- The list is the product, so it starts at the top. A one-line summary replaces count tiles.
- Past-date items are pinned first. Everything else is grouped by where it is stored: Freezer, Fridge, Cupboard.
- Each row: a 4:3 thumbnail, the name on one line (cut off with an ellipsis), the amount beneath when there is one, and the days left as a single number on the right.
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

## Splash

The splash is the bag itself: the embossed diamond texture, the double seal line, and the red valve, with the name on a pale label laid out like the real Zwilling labels (a code square with a four-character code beneath, which is the version number).

- The label carries a summary: items sealed, items past date in red, and the next item due. With nothing past date the red figure is left out; with no items the label shows the name only.
- It appears on every launch and is swiped up to dismiss. Tapping "Swipe up" or pressing Enter also dismisses it.
- It has light and dark versions that follow the phone's setting. The label stays light in both because it is a paper label. The rest of the app is light only for now.
- The label uses the full name, "Vacuum Pack Tracker". The list title and the home screen icon use "Vacuum Pack", because Android cuts icon labels at about 12 characters.

Two earlier splash ideas were set aside: a plain icon-and-name screen (too generic), and a version built around one large number (really a home screen).

## Alerts (not built yet)

Planned approach: a count on the app icon, plus a daily scheduled GitHub Action in a second, private repository that sends an alert when something is due. Only use-by dates and the phone's delivery address would leave the phone. See `ROADMAP.md`.
