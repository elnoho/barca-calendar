#!/usr/bin/env python3
"""Build an iCalendar feed of FC Barcelona men's first-team matches.

Data: ESPN's public site API (no key needed). One request per competition.
Output: docs/barca.ics (served by GitHub Pages / raw URL for Google Calendar).
"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

MADRID = ZoneInfo("Europe/Madrid")

TEAM_ID = "83"  # FC Barcelona on ESPN
# ESPN league slug -> label shown in the event title
COMPETITIONS = {
    "esp.1": "La Liga",
    "uefa.champions": "Champions League",
    "esp.copa_del_rey": "Copa del Rey",
    "esp.super_cup": "Supercopa",
    "club.friendly": "Friendly",
}
SEASON_START = datetime(2026, 7, 1, tzinfo=timezone.utc)
SEASON_END = datetime(2027, 7, 1, tzinfo=timezone.utc)
MATCH_LENGTH = timedelta(hours=2)
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer/{}/teams/%s/schedule" % TEAM_ID


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "barca-calendar/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def short(name):
    return "Barça" if name in ("Barcelona", "FC Barcelona") else name


def esc(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def collect():
    events, ok = {}, 0
    for slug, label in COMPETITIONS.items():
        for params in ("?fixture=true", ""):  # upcoming + already played
            try:
                data = fetch(BASE.format(slug) + params)
                ok += 1
            except Exception as e:  # one competition failing must not kill the feed
                print(f"warn: {slug}{params}: {e}", file=sys.stderr)
                continue
            for ev in data.get("events", []):
                start = datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
                if not SEASON_START <= start < SEASON_END:
                    continue
                comp = ev["competitions"][0]
                teams = {c["homeAway"]: c for c in comp["competitors"]}
                home, away = teams.get("home"), teams.get("away")
                if not home or not away:
                    continue
                title = f"⚽ {short(home['team']['displayName'])} vs {short(away['team']['displayName'])} ({label})"
                status = comp.get("status", ev.get("status", {})).get("type", {})
                if status.get("completed"):
                    def score(c):
                        s = c.get("score")
                        return s.get("displayValue") if isinstance(s, dict) else s
                    title += f" {score(home)}-{score(away)}"
                tbd = ev.get("timeValid") is False or comp.get("timeValid") is False
                events[ev["id"]] = {"start": start, "title": title, "tbd": tbd,
                                    "cancelled": status.get("name") in ("STATUS_CANCELED", "STATUS_POSTPONED")}
    if ok == 0:
        sys.exit("error: every ESPN request failed; keeping the previous calendar")
    return sorted(events.items(), key=lambda kv: kv[1]["start"])


def build(events):
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//barca-calendar//EN",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:FC Barcelona",
           "X-WR-TIMEZONE:Europe/Madrid", "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
           "X-PUBLISHED-TTL:PT6H"]
    for eid, e in events:
        out += ["BEGIN:VEVENT", f"UID:espn-{eid}@barca-calendar", f"DTSTAMP:{now}"]
        title = e["title"]
        if e["tbd"]:  # kick-off not fixed yet: all-day event on that date (Madrid)
            local = e["start"].astimezone(MADRID)
            d = local.date()
            out += [f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}"]
            title += " – time TBC"
        else:
            out += [f"DTSTART:{e['start']:%Y%m%dT%H%M%SZ}",
                    f"DTEND:{e['start'] + MATCH_LENGTH:%Y%m%dT%H%M%SZ}"]
        if e["cancelled"]:
            out.append("STATUS:CANCELLED")
            title += " (postponed)"
        out += [f"SUMMARY:{esc(title)}", "END:VEVENT"]
    out.append("END:VCALENDAR")
    return "\r\n".join(out) + "\r\n"


if __name__ == "__main__":
    evs = collect()
    with open("docs/barca.ics", "w", encoding="utf-8", newline="") as f:
        f.write(build(evs))
    print(f"wrote {len(evs)} matches")
    for _, e in evs:
        print(f"  {e['start'].astimezone(MADRID):%Y-%m-%d %H:%M}  {e['title']}")
