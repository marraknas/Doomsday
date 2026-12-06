"""
Rajini re-release watch: Rohini Silver Screens, Koyambedu (BookMyShow venue code RSSC), shows on
Sat 12 Dec 2026, for Annamalai, Sivaji: The Boss and Kabali (any spelling, language or format).

Where tickets can appear (checked 6 Dec 2026):
  * BookMyShow is Rohini Koyambedu's only online seller: Rohini isn't on District (Zomato, which took
    over TicketNew/Paytm movies) and rohinisilverscreens.com has no booking. Box office + Rohini's
    social posts are the offline routes.
  * The venue page  in.bookmyshow.com/cinemas/chennai/rohini-silver-screens-koyambedu/buytickets/RSSC/<yyyymmdd>
    is server-rendered:  <script>window.__INITIAL_STATE__ = {...}</script>  with
      venueShowtimesFunctionalApi.queries["getShowtimesByVenue-RSSC-<date>"].data
        .ShowDatesArray[]  {DateCode, isDisabled}       the date strip; 12 Dec is greyed out until Rohini opens it
        .showDetailsTransformed {Date, Event[{EventTitle, ChildEvents[{EventName, EventCode, EventLanguage,
                                 EventDimension, EventUrl, ShowTimes[{ShowTime, ShowDateCode, Attributes,
                                 AvailStatus, SessionId, MinPrice, MaxPrice}]}]}]}
    While the asked-for date is still disabled, the page shows the first open date instead.
  * Early signal: the film turning up in BookMyShow Chennai's Now Showing / Coming Soon pages.

Runs two ways, same checks:
  * inside monitor.py on GitHub Actions (check() -> findings, messages() -> alert texts), and
  * on your own computer as a backup:   python3 rajini.py        (standard library only)
"""

import html
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

VENUE = "RSSC"
VENUE_NAME = "Rohini Silver Screens, Koyambedu"
DATE = "20261212"                     # the only day we care about
DATE_LABEL = "Sat 12 Dec"
BASE = "https://in.bookmyshow.com"
VENUE_PATH = "/cinemas/chennai/rohini-silver-screens-koyambedu/buytickets/RSSC/"
VENUE_URL = BASE + VENUE_PATH + DATE
CITY_PAGES = ("/explore/movies-chennai", "/explore/upcoming-movies-chennai")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")

# ---------------------------------------------------------------- matching any spelling

TARGETS = {          # name -> (spelling skeletons, Tamil script, skeletons that must NOT match)
    "Annamalai": (("anamalai",), "அண்ணாமலை", ("ruvanamalai",)),          # not "Thiruvannamalai" (2008)
    "Sivaji: The Boss": (("sivaji",), "சிவாஜி", ()),
    "Kabali": (("kabali",), "கபாலி", ()),
}


def skeleton(s):
    """Spelling-proof key: 'Annaamalai'/'Annamalai' -> 'anamalai', 'Shivaaji'/'Sivaji' -> 'sivaji',
    'Kabaali'/'Kabalee' -> 'kabali'. Letters only, sh->s, w->v, e/i/y->i, o/u->u, doubled letters once."""
    s = re.sub(r"[^a-z]", "", (s or "").lower())
    s = s.replace("sh", "s").replace("zh", "l").replace("w", "v")
    s = re.sub(r"[eiy]", "i", s)
    s = re.sub(r"[ou]", "u", s)
    return re.sub(r"(.)\1+", r"\1", s)


def which_target(*texts):
    """The target film any of these texts (title, name, URL slug) refers to, else None."""
    for text in texts:
        if not text:
            continue
        sk = skeleton(text)
        for name, (keys, tamil, nots) in TARGETS.items():
            if any(n in sk for n in nots):
                continue
            if any(k in sk for k in keys) or (tamil and tamil in text):
                return name
    return None


# ---------------------------------------------------------------- fetching + parsing

class RajiniError(Exception):
    pass


def fetch(path_or_url, tries=2):
    url = path_or_url if path_or_url.startswith("http") else BASE + path_or_url
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                "Accept-Language": "en-IN,en;q=0.9", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code} {e.reason}"
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = f"{type(e).__name__}: {getattr(e, 'reason', e)}"
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                raise RajiniError("SSL certificates missing for this Python. On a Mac, run "
                                  "'Install Certificates.command' from your Python folder, then retry.")
        if i + 1 < tries:
            time.sleep(3)
    raise RajiniError(f"{url.replace(BASE, 'bookmyshow')} → {last}")


def initial_state(page):
    i = page.find("window.__INITIAL_STATE__")
    if i < 0:
        return None
    j = page.find("{", i)
    try:
        return json.JSONDecoder().raw_decode(page, j)[0]
    except ValueError:
        return None


STATUS = {"0": "SOLD OUT", "1": "almost full", "2": "filling fast"}


def venue_snapshot(page):
    """-> {"date": <date shown>, "open12": bool|None, "dates": {code: open}, "films": [...]}.
    Raises RajiniError if the page isn't a readable BookMyShow venue page (blocked / changed)."""
    st = initial_state(page)
    if not st:
        snippet = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page[:3000]))[:160]
        raise RajiniError(f"BookMyShow venue page had no showtime data (blocked or changed?): {snippet}")
    queries = (st.get("venueShowtimesFunctionalApi") or {}).get("queries") or {}
    keys = [k for k in queries if k.startswith(f"getShowtimesByVenue-{VENUE}")]
    if not keys:
        raise RajiniError("BookMyShow venue page: showtime data missing (page layout changed?)")
    key = next((k for k in keys if k.endswith(DATE)), keys[0])
    data = (queries[key] or {}).get("data") or {}
    dates = {str(d.get("DateCode")): not d.get("isDisabled", False) for d in data.get("ShowDatesArray") or []}
    sdt = data.get("showDetailsTransformed") or {}
    shown = str(sdt.get("Date") or key.rsplit("-", 1)[-1])
    films = []
    for ev in sdt.get("Event") or []:
        title = ev.get("EventTitle") or ""
        for ch in ev.get("ChildEvents") or []:
            shows = []
            for s in ch.get("ShowTimes") or []:
                shows.append({
                    "sid": str(s.get("SessionId") or f"{s.get('ShowDateTime')}-{ch.get('EventCode')}"),
                    "date": str(s.get("ShowDateCode") or shown), "time": s.get("ShowTime") or "?",
                    "sort": str(s.get("ShowDateTime") or ""), "attrs": (s.get("Attributes") or "").strip(),
                    "status": STATUS.get(str(s.get("AvailStatus")), "available"),
                    "price": (s.get("MinPrice"), s.get("MaxPrice"))})
            films.append({"title": title, "name": ch.get("EventName") or title, "code": ch.get("EventCode") or "",
                          "lang": ch.get("EventLanguage") or "", "dim": ch.get("EventDimension") or "",
                          "slug": ch.get("EventUrl") or "", "shows": sorted(shows, key=lambda x: x["sort"]),
                          "target": which_target(title, ch.get("EventName"), ch.get("EventUrl"))})
    return {"date": shown, "open12": dates.get(DATE), "dates": dates, "films": films}


def city_hits(page):
    """Target films anywhere on a BookMyShow Chennai listing page -> {(target, label, link)}."""
    hits = set()
    for slug, code in re.findall(r"/movies/(?:chennai/)?([a-z0-9-]+)/(ET\d{6,})", page):
        t = which_target(slug.replace("-", " "))
        if t:
            hits.add((t, slug.replace("-", " ").title(), f"{BASE}/movies/chennai/{slug}/{code}"))
    for label in re.findall(r'"(?:title|name|eventName|EventTitle|EventName)"\s*:\s*"([^"]{2,90})"', page):
        t = which_target(label)
        if t:
            hits.add((t, html.unescape(label), None))
    return hits


# ---------------------------------------------------------------- the check

def check(fetcher=fetch):
    """-> (findings {key: info}, ctx). Keys (remembered, so each alerts once):
         rj:open12                      Rohini switched 12 Dec on (any film)
         rj:show12:<session>            a show of a target film on 12 Dec (what you want)
         rj:other:<film>:<date>         a target film at Rohini on another date (heads-up)
         rj:city:<film>                 a target film appears on BookMyShow Chennai (early heads-up)
    """
    findings = {}
    snap = venue_snapshot(fetcher(VENUE_PATH + DATE))
    if snap["open12"] or snap["date"] == DATE:
        findings["rj:open12"] = {"films": sorted({f["title"] for f in snap["films"] if snap["date"] == DATE}),
                                 "readable": snap["date"] == DATE}
    for f in snap["films"]:
        if not f["target"]:
            continue
        for s in f["shows"]:
            if s["date"] == DATE:
                findings[f"rj:show12:{s['sid']}"] = {"film": f, "show": s}
            else:
                findings[f"rj:other:{f['target']}:{s['date']}"] = {"film": f, "date": s["date"]}
    city_err, city = None, {}
    for p in CITY_PAGES:            # nice-to-have: a failure here never hides the venue result
        try:
            for t, label, link in sorted(city_hits(fetcher(p)), key=lambda h: h[2] is None):
                city.setdefault(t, {"target": t, "label": label, "link": link})   # one per film, link preferred
        except RajiniError as e:
            city_err = str(e)
    for t, v in city.items():
        findings[f"rj:city:{t}"] = v
    return findings, {"snap": snap, "city_err": city_err}


# ---------------------------------------------------------------- alert texts

def _day(code):
    try:
        return datetime.strptime(code, "%Y%m%d").strftime("%a %-d %b")
    except ValueError:
        return code


def _show_line(film, s, new=False):
    fmt = " · ".join(x for x in (film["lang"], film["dim"], s["attrs"]) if x)
    lo, hi = s["price"]
    price = f" · ₹{float(lo):.0f}–{float(hi):.0f}" if lo and hi and lo != hi else (f" · ₹{float(lo):.0f}" if lo else "")
    flag = "🔴 " if s["status"] == "SOLD OUT" else ""
    return f"• {flag}<b>{s['time']}</b> — {html.escape(fmt)} — {s['status']}{price}{'  🆕' if new else ''}"


def messages(new_keys, findings, ctx, tag=""):
    """Alert texts for newly seen findings, most important first -> [(text, buttons)]."""
    out = []
    book = [[{"text": f"🎟 Book at Rohini — {DATE_LABEL}", "url": VENUE_URL}]]
    new = set(new_keys)
    # 1) target films with 12 Dec shows: one message per film, all its 12 Dec shows, new ones flagged
    by_film = {}
    for k, v in findings.items():
        if k.startswith("rj:show12:"):
            by_film.setdefault(v["film"]["target"], []).append((v["film"], v["show"], k in new))
    for target, rows in by_film.items():
        if not any(n for _, _, n in rows):
            continue
        first = not any(k.startswith("rj:show12:") and k not in new and findings[k]["film"]["target"] == target
                        for k in findings)
        rows.sort(key=lambda r: r[1]["sort"])
        head = (f"🚨🚨 <b>{html.escape(target.upper())} — ROHINI — {DATE_LABEL.upper()}</b>\n"
                f"Tickets are OPEN on BookMyShow. Book now!" if first else
                f"🆕 <b>More {html.escape(target)} shows at Rohini on {DATE_LABEL}</b>")
        lines = [_show_line(f, s, n and not first) for f, s, n in rows]
        out.append((f"{head}\n\n" + "\n".join(lines) + f"\n\n📍 {VENUE_NAME}{tag}", book))
    # 2) Rohini opened 12 Dec (only worth its own message if none of the three are in it yet)
    if "rj:open12" in new and not by_film:
        o = findings["rj:open12"]
        if o.get("readable"):
            listing = ", ".join(html.escape(f) for f in o["films"][:12]) or "none listed yet"
            out.append((f"🟢 <b>Rohini has opened {DATE_LABEL} bookings on BookMyShow</b>\n"
                        f"Films on the 12th: {listing}\n"
                        f"None of Annamalai / Sivaji / Kabali yet. Still watching, you'll get a 🚨 the moment one "
                        f"is added.{tag}", book))
        else:      # the switch flipped but the page didn't give the 12th's list: don't guess, send a human
            out.append((f"🟢⚠️ <b>Rohini just switched on {DATE_LABEL} on BookMyShow</b>, but I couldn't read "
                        f"the film list for the 12th from here. <b>Open it now and check</b> for Annamalai / "
                        f"Sivaji / Kabali.{tag}", book))
    # 3) heads-ups
    for k in new_keys:
        v = findings[k]
        if k.startswith("rj:other:"):
            out.append((f"👀 <b>{html.escape(v['film']['target'])}</b> is showing at Rohini on "
                        f"{_day(v['date'])}, but not on the 12th yet. Watching for the 12th.{tag}",
                        [[{"text": "Rohini on BookMyShow", "url": BASE + VENUE_PATH + v["date"]}]]))
        elif k.startswith("rj:city:"):
            link = v["link"] or f"{BASE}/explore/movies-chennai"
            out.append((f"👀 <b>{html.escape(v['target'])}</b> just appeared on BookMyShow Chennai "
                        f"(“{html.escape(v['label'])}”). Rohini may open it soon; watching for the 12th.{tag}",
                        [[{"text": "Open on BookMyShow", "url": link}], book[0]]))
    return out


def status_line(ctx):
    snap = ctx["snap"]
    open_dates = [_day(d) for d, ok in sorted(snap["dates"].items()) if ok]
    targets = sorted({f["target"] for f in snap["films"] if f["target"]})
    state12 = ("OPEN" if snap["open12"] or snap["date"] == DATE else "not open yet")
    return (f"Rohini {DATE_LABEL}: {state12} · Rohini dates open: {', '.join(open_dates) or 'none'} · "
            f"Annamalai/Sivaji/Kabali at Rohini: {', '.join(targets) or 'none yet'}")


# ---------------------------------------------------------------- backup: run on your own computer
#   python3 rajini.py           checks every ~2 min, alerts via your bot (asks for the token once)
#   python3 rajini.py --once    one check, prints what it sees, sends you a test message
# On a Mac, keep it awake while it runs:   caffeinate -i python3 rajini.py

CONF = os.path.expanduser("~/.rajini_watch.json")
STATE = os.path.expanduser("~/.rajini_watch_state.json")


def _tg(token, chat, text, buttons=None):
    body = {"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if buttons:
        body["reply_markup"] = json.dumps({"inline_keyboard": buttons})
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage",
                                 data=urllib.parse.urlencode(body).encode())
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def _config():
    conf = {}
    if os.path.exists(CONF):
        conf = json.load(open(CONF))
    conf["token"] = os.environ.get("TELEGRAM_BOT_TOKEN") or conf.get("token") or input("Telegram bot token: ").strip()
    conf["chats"] = (os.environ.get("RAJINI_CHAT_ID") or conf.get("chats")
                     or input("Chat IDs to alert, comma-separated (you first): ").strip())
    with open(CONF, "w") as fh:
        json.dump(conf, fh)
    os.chmod(CONF, 0o600)                       # the token stays private on this computer
    return conf["token"], [c.strip() for c in conf["chats"].split(",") if c.strip()]


def local_main(argv):
    token, chats = _config()
    seen = set(json.load(open(STATE)).get("seen", [])) if os.path.exists(STATE) else set()
    tag = "\n<i>(from your laptop backup)</i>"
    if "--once" in argv:
        findings, ctx = check()
        print(status_line(ctx))
        for k in findings:
            print("  ", k)
        _tg(token, chats[0], f"🧪 <b>Laptop backup works</b>\n{html.escape(status_line(ctx))}")
        print("Test message sent to", chats[0])
        return
    _tg(token, chats[0], f"💻 Laptop backup watcher started. Checking Rohini every ~2 min.\n"
                         f"{html.escape(DATE_LABEL)}: Annamalai / Sivaji / Kabali")
    fails = 0
    while True:
        try:
            findings, ctx = check()
            fails = 0
            new = [k for k in findings if k not in seen]
            print(datetime.now().strftime("%H:%M:%S"), status_line(ctx), f"| new: {len(new)}", flush=True)
            sent = False
            for text, buttons in messages(new, findings, ctx, tag):
                for c in chats:
                    try:
                        _tg(token, c, text, buttons)
                        sent = True
                    except Exception as e:  # noqa: BLE001
                        print("  telegram", c, e, file=sys.stderr)
            if sent or not messages(new, findings, ctx):
                seen |= set(new)
                json.dump({"seen": sorted(seen)}, open(STATE, "w"))
        except RajiniError as e:
            fails += 1
            print(datetime.now().strftime("%H:%M:%S"), "check failed:", e, file=sys.stderr, flush=True)
            if fails == 5:          # ~10 min
                try:
                    _tg(token, chats[0], f"⚠️ Laptop backup can't read BookMyShow (5x in a row):\n"
                                         f"<code>{html.escape(str(e)[:250])}</code>")
                except Exception:  # noqa: BLE001
                    pass
        time.sleep(110 + random.uniform(0, 30))


if __name__ == "__main__":
    local_main(sys.argv[1:])
