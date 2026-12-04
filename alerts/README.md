# Alerts service

A small Cloudflare Worker that sends "something is due" nudges to phones running Vacuum Pack Tracker.

- **What it stores, per phone:** use-by dates, the address notifications are sent to, the time zone, and the alert settings. No names, photos, or notes. Turning alerts off in the app deletes the phone's record.
- **What it does:** every hour it finds the phones whose morning (8) or evening (18) it is. If one has something entering its lead time, due today, or (on Mondays) past date, it sends an empty nudge. The phone writes the notification's wording from what it has stored.
- **Its signing key** is made by the service on first use and kept in its own storage. It is never in this repository.

## Deploying

Cloudflare deploys this folder on every change to `main` (Workers & Pages, the project's Settings, Builds; root directory `alerts`). Storage is created on the first deploy.

## Limits on the free plan

One run can nudge about 22 phones, because each needs two calls and a free run allows 50. Past that, the service needs batching or the paid plan.

## Tests

`tests/alerts_test.py` loads this file in a browser with stand-in storage and a stand-in push service. Run everything with `sh tests/run.sh`.

## Checking on it

- `GET /status` lists the last 48 hourly runs: when, how many phones, how many were due, how many were nudged, the push service's answers, and any error. No dates or addresses.
- Cloudflare's own logs are under the Worker's Observability tab.
