# Doomsday Watch → now: Rajini re-release watch

**Currently watching (Dec 2026):** Rohini Silver Screens, Koyambedu on **Sat 12 Dec** for **Annamalai,
Sivaji: The Boss and Kabali**, any spelling, language or format (`rajini.py`).
Doomsday (Shaw + GV) and DBS Sailing are switched off (`WATCH_DOOMSDAY` / `WATCH_DBS` in `monitor.py`); their
sections below are kept for reference.

## Rajini watch: how it works

Checked on 6 Dec: **BookMyShow is Rohini Koyambedu's only online seller.** Rohini isn't on District
(Zomato's app, which took over TicketNew/Paytm movies), and rohinisilverscreens.com has no booking.

Every run reads three BookMyShow pages:

1. **Rohini's venue page for 12 Dec** (`…/buytickets/RSSC/20261212`). The page carries its data inside
   (`window.__INITIAL_STATE__`): the date strip with an on/off flag per date, and every film + showtime with
   format, price and seat status.
2. **BookMyShow Chennai Now Showing** and 3. **Coming Soon**, as an early warning that a film exists.

| Alert | When |
|---|---|
| 🚨🚨 **FILM — ROHINI — SAT 12 DEC** | one of the three has 12 Dec shows at Rohini: every show with time, format, seat status, price; Book button |
| 🆕 More FILM shows | Rohini adds more 12 Dec shows of it (new ones flagged) |
| 🟢 Rohini opened 12 Dec | the 12 Dec date gets switched on (none of the three in it yet) |
| 🟢⚠️ Rohini switched on 12 Dec, couldn't read the list | the date flipped on but the page didn't give the 12th's films: check by hand |
| 👀 FILM at Rohini on another date | e.g. Sivaji on Fri 11 Dec while the 12th is still off |
| 👀 FILM appeared on BookMyShow Chennai | the film exists on BookMyShow (bookings anywhere in Chennai) |

- Spelling-proof matching (`which_target`): Annamalai/Annaamalai/அண்ணாமலை, Sivaji/Shivaji/Sivaaji/சிவாஜி,
  Kabali/Kabaali/Kabalee/கபாலி, plus "4K", "Re-Release", language and 2D/3D tags. Thiruvannamalai is excluded.
- Each alert goes out once (`state.json` → `rajini_seen`); if Telegram fails, the next run resends.
- Alerts go to the chats in **`CARNIVAL_CHAT_ID`** (you + the Jailer group). Test runs go to you only and say
  whether GitHub can read BookMyShow.
- ⚠️ to you after 2 failed runs in a row (~10 min), with a hint to start the laptop backup.

## Laptop backup (if BookMyShow blocks GitHub)

BookMyShow blocks some cloud servers. If the test run says GitHub can't read it, or you just want a second
watcher, run the same check from your own computer (needs only Python 3, no installs):

```
cd <folder with rajini.py>
python3 rajini.py --once                 # one check + a test message to you (asks for the bot token once)
caffeinate -i python3 rajini.py          # Mac: keeps checking every ~2 min and stops the Mac sleeping
```

The token and chat IDs are saved in `~/.rajini_watch.json` on your computer only (never in this repo).
Its alerts end with "(from your laptop backup)". Stop it with Ctrl+C. If Python complains about SSL
certificates on a Mac, run "Install Certificates.command" from your Python folder once.
## What it checks

| Site | Signal |
|------|--------|
| Shaw | `get_selectors` bookable-movie list contains a "Doomsday" title (catches IMAX / Infinity Vision / Premiere variants, which Shaw lists separately), and `get_date_selectors?movieId=1112` returns any dates |
| GV   | `nowshowing` / `advancesales` lists contain a "Doomsday" title (GV lists IV / Atmos / Gold Class variants separately), and `sessionforfilm` for film 1395 or any matched variant returns showtimes |

Each finding is alerted once (tracked in `state.json`). New formats/cinemas opening later trigger a follow-up alert.

## Messages you'll get

- 🚨 **Tickets are out**: a dashboard card (formats, cinemas, show counts, dates, first show per
  format, for both chains) with **Book at GV / Book at Shaw** buttons
- 🆕 **More showtimes opened**: the same card, with what changed badged **NEW** and spelled out in the
  caption: a new format/listing, **new dates** for a listing already on sale (up to 31 Dec, the opening run),
  or a listing showing at a **new cinema** (e.g. "Shaw Infinity Vision: new dates Thu 17 Dec – Wed 23 Dec").
- 🎯 **IMAX (Shaw)**: a separate IMAX timetable card (every IMAX showtime by cinema and date,
  with available / selling fast / sold out) when IMAX opens, and again whenever Shaw adds new IMAX dates
- If the card can't be rendered for any reason, the alert still goes out as plain text
- 👀 **Daily heartbeat** after 9am SGT, so you know it's alive
- ⚠️ **Check failing**: after 3 consecutive failed runs on a site; ✅ when it recovers

## DBS Sailing At The Bay (registration watch)

The same run also reads www.dbs.com/sailing/index.html. That page is plain HTML: each month's sign-up is one
red button (e.g. "November Registration" linking to a cvent.me page), put up about a week before the month.

- ⛵🌊 A sailing card ("You can book December slots now! Get ready to sail!") the moment a registration
  button appears that the bot hasn't seen before: a new "December Registration" button, the old button
  renamed, or the same text pointing to a new link. It has a Register button straight to the sign-up page.
  Later months alert too. The card is drawn by `render_sailing` in `card.py`.
- Goes **only** to the chats in the `CARNIVAL_CHAT_ID` secret (you + the Jailer group). If that secret
  is empty, only you get it. Doomsday chats never get DBS alerts. A test run also sends the DBS test card to
  these chats (the Doomsday test cards still go to you only).
- Every link ever shown is remembered (`state.json` → `dbs_seen`), so a flickering page can't alert twice.
- ⚠️ to you if the DBS check fails 6 runs in a row (~30 min); ✅ when it recovers.

## Files

- `monitor.py`: the checks, state, and Telegram sending
- `rajini.py`: the Rajini re-release watch (also runs on its own as the laptop backup)
- `card.py`: renders the alert cards (Pillow); fonts are in `assets/fonts` (Poppins, OFL)

## Setup

1. Repo secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (optional: `HEALTHCHECK_URL`)
2. Actions tab → **Doomsday Watch** → **Run workflow** with **test_mode** ticked. You should get a
   🧪 TEST RUN message listing Endgame Encore showtimes. That proves the whole chain works.
3. The schedule then runs by itself. Disable the workflow once you've bought tickets.
