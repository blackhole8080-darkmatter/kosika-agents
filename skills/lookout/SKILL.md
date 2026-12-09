---
name: lookout
description: Watches web pages and tells your phone when a page changes or when words you chose appear.
---
# Lookout

## What it does
You say watch URL, or watch URL for WORDS. A check reads each page once, compares it with last time, and reports only what is new. It needs no model.

## Use it when
You want to know when a page changes, such as a release page, without looking yourself.

## What it may touch
Reads only pages on sites you allow with --allow-site. One GET, no cookies, no sign-in, nothing posted. Notes go to the one --notify address and nowhere else.

## Limits
Only sites you allowed. A new site must be allowed first. A check is run by whatever schedules it, nothing in Kosika runs it by itself. The page's own lines are sent, cut short.

## Example
Command: `kosika run main.kos --input say.json --memory memory --allow-site example.com --notify https://ntfy.sh/YOUR-PRIVATE-TOPIC`
Input: {"msg": {"text": "watch https://example.com/ for Example Domain"}}
Expected: Watching https://example.com/ for "Example Domain". Then my watches lists it, check says how many pages were read, stop 1 stops it. Note: the header comment in main.kos shows input as {"text": ...} but the program needs the msg wrapper shown here.

## Test
1. Structure test. 2. kosika test main.kos. 3. Live run against example.com with a throwaway memory folder, no --notify.

## Checked on 9 December 2026
kosika test main.kos: 6 passed, 0 failed. Live: watch added, my watches listed it, check twice said Read 1 of 1 pages. Nothing new, a page on a site that was not allowed was refused with the right words, stop 1 worked. The phone note was not sent (no --notify used).

## Rating
7/10. One thing to look at: with words that were already on the page when the watch started, the first check said Nothing new. That may be by design, it is not confirmed.
Untested: the ntfy phone notification, a watched page that really changes, scheduling the check every 15 minutes.
