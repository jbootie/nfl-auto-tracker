"""Builds the calendar feeds in data/calendars/ from data/events.json.

Run it after any change to events.json: python3 scripts/calendars.py
There is one file per state, even with no events, so that subscriptions never break.
"""
import datetime, hashlib, json, pathlib, re

root = pathlib.Path(__file__).resolve().parent.parent / "data"
out = root / "calendars"
STATES = "AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY".split()
# Hours behind UTC in winter. States with two time zones are left out: list their cities below.
ZONES = {
    5: "CT DC DE GA MA MD ME NC NH NJ NY OH PA RI SC VA VT WV",
    6: "AL AR IA IL LA MN MO MS OK WI",
    7: "AZ CO MT NM UT WY",
    8: "CA NV WA",
    10: "HI",
}
OFFSET = {s: h for h, names in ZONES.items() for s in names.split()}
CITIES = {
    5: ["Fort Lauderdale, FL", "Miami, FL", "Miami Gardens, FL", "Tampa, FL", "Brandon, FL", "Orlando, FL", "Jacksonville, FL", "Indianapolis, IN", "Louisville, KY", "Detroit, MI", "Knoxville, TN"],
    6: ["Nashville, TN", "Hendersonville, TN", "Memphis, TN", "Allen, TX", "Arlington, TX", "Dallas, TX", "Frisco, TX", "Houston, TX", "League City, TX", "San Antonio, TX", "Austin, TX", "Omaha, NE"],
}
OFFSET.update({c: h for h, names in CITIES.items() for c in names})

def dst(day):
    """US daylight time: second Sunday in March to first Sunday in November."""
    march, nov = datetime.date(day.year, 3, 8), datetime.date(day.year, 11, 1)
    start = march + datetime.timedelta((6 - march.weekday()) % 7)
    return start <= day < nov + datetime.timedelta((6 - nov.weekday()) % 7)

def clock(text, half):
    if text == "noon":
        return 12, 0
    m = re.fullmatch(r"(\d{1,2})(?::(\d\d))?(?: ([ap])\.m\.)?", text)
    half = m and (m[3] or half)
    if not half or not 1 <= int(m[1]) <= 12:
        return None
    return int(m[1]) % 12 + (12 if half == "p" else 0), int(m[2] or 0)

def times(text):
    """'6 to 7 p.m.' -> ((18, 0), (19, 0)). None when the time is not a plain clock time."""
    a, _, b = text.partition(" to ")
    half = re.search(r"([ap])\.m\.$", b or a)
    start = clock(a, half and half[1])
    end = clock(b, None) if b else None
    if not start or (b and (not end or end <= start)):
        return None
    return start, end

def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def fold(line):
    """Calendar lines may be at most 75 bytes, and long ones continue after a space."""
    parts, cur = [], ""
    for ch in line:
        if len((cur + ch).encode()) > (75 if not parts else 74):
            parts.append(cur)
            cur = ""
        cur += ch
    return "\r\n ".join(parts + [cur])

def event(e):
    day = datetime.date.fromisoformat(e["date"])
    last = datetime.date.fromisoformat(e["end_date"] or e["date"])
    hours = OFFSET.get(e["place"], OFFSET.get(e["place"][-2:]))
    clocks = None if e["end_date"] else times(e["time"])
    title = f"{e['player']} autograph signing"
    if clocks and hours is not None:
        behind = datetime.timedelta(hours=hours - (dst(day) and e["place"][-2:] not in ("AZ", "HI")))
        utc = lambda c: (datetime.datetime.combine(day, datetime.time(*c)) + behind).strftime("%Y%m%dT%H%M%SZ")
        start, end = clocks
        when = [f"DTSTART:{utc(start)}", f"DTEND:{utc(end)}" if end else "DURATION:PT1H"]
    else:
        when = [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{last + datetime.timedelta(1):%Y%m%d}"]
        title += f" ({e['time'][0].lower() + e['time'][1:]})"
    notes = [e["event"], f"Time: {e['time']} (local)" if clocks else e["time"], f"Price: {e['price'] or 'not listed'}", e["note"]]
    if not e["confirmed"]:
        notes.append("Not confirmed by the organizer.")
    notes += ["Check the organizer's page before you travel: players cancel and tickets sell out.", e["tickets"] or e["source"]]
    uid = hashlib.sha256("|".join((e["player"], e["date"], e["place"])).encode()).hexdigest()[:20]
    return ["BEGIN:VEVENT", f"UID:{uid}@footballautotracker.com", "DTSTAMP:20260101T000000Z", *when,
            "SUMMARY:" + esc(title), "LOCATION:" + esc(", ".join(filter(None, (e["venue"], e["place"])))),
            "DESCRIPTION:" + esc("\n".join(filter(None, notes))), "URL:" + (e["tickets"] or e["source"]),
            "TRANSP:TRANSPARENT", "END:VEVENT"]

def build():
    events = json.loads((root / "events.json").read_text(encoding="utf-8"))
    files = {}
    for s in ["all", *STATES]:
        name = "Football autograph signings" + ("" if s == "all" else f" in {s}")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Football Autograph Tracker//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
                 f"NAME:{name}", f"X-WR-CALNAME:{name}", "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H",
                 # Some apps reject a calendar with nothing in it, so every feed carries this harmless block.
                 "BEGIN:VTIMEZONE", "TZID:UTC", "BEGIN:STANDARD", "DTSTART:19700101T000000", "TZOFFSETFROM:+0000", "TZOFFSETTO:+0000", "END:STANDARD", "END:VTIMEZONE"]
        for e in events:
            if s in ("all", e["place"][-2:]):
                lines += event(e)
        files[f"{s}.ics"] = "\r\n".join(map(fold, lines + ["END:VCALENDAR"])) + "\r\n"
    return files

def stale():
    """Names of feeds that do not match events.json. Line endings are ignored."""
    files = build()
    have = {p.name: p.read_text(encoding="utf-8") for p in out.glob("*.ics")}
    return sorted(n for n in {*files, *have} if n not in files or files[n].replace("\r\n", "\n") != have.get(n))

if __name__ == "__main__":
    out.mkdir(exist_ok=True)
    for p in out.glob("*.ics"):
        p.unlink()
    for name, text in build().items():
        (out / name).write_bytes(text.encode())
    print(f"Wrote {len(build())} calendar feeds.")
