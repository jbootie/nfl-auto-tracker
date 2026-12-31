"""Checks the data files. Runs on every pull request."""
import datetime, json, pathlib, re, sys
import calendars

root = pathlib.Path(__file__).resolve().parent.parent / "data"
load = lambda n: json.loads((root / f"{n}.json").read_text(encoding="utf-8"))
TEAMS = set("ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC LV LAC LAR MIA MIN NE NO NYG NYJ PHI PIT SF SEA TB TEN WAS".split())
WAYS = {"camp", "pre", "reg", "post", "mail", "event"}
errors = []
tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()

def check(ok, where, msg):
    if not ok:
        errors.append(f"{where}: {msg}")

def valid_date(d):
    if d == "":
        return True
    if not re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", d):
        return False
    try:
        datetime.date.fromisoformat((d + "-01-01")[:10] if len(d) == 4 else (d + "-01")[:10])
    except ValueError:
        return False
    return d <= tomorrow

seen = set()
for i, r in enumerate(load("sightings"), 1):
    w = f"sightings #{i} ({r.get('player')})"
    check(set(r) == {"player", "team", "way", "date", "details", "source", "fan", "signed"}, w, "wrong fields")
    check(bool(str(r.get("player", "")).strip()), w, "no player")
    check(r.get("team") in TEAMS, w, "unknown team")
    check(r.get("way") in WAYS, w, "unknown way")
    check(valid_date(r.get("date", "x")), w, "bad or future date")
    check(str(r.get("source", "")).startswith("https://"), w, "source must be an https link")
    check(isinstance(r.get("fan"), bool) and isinstance(r.get("signed"), bool), w, "fan and signed must be true or false")
    check(len(r.get("details", "")) <= 200, w, "details over 200 characters")
    key = (r.get("player"), r.get("team"), r.get("way"), r.get("date"), r.get("details"))
    check(key not in seen, w, "duplicate")
    seen.add(key)

seen = set()
for i, e in enumerate(load("events"), 1):
    w = f"events #{i} ({e.get('player')})"
    text = ("player", "date", "end_date", "time", "event", "venue", "place", "price", "note", "tickets", "source")
    if set(e) != {*text, "team", "former", "confirmed"} or not all(isinstance(e[k], str) for k in text):
        check(False, w, "wrong fields")
        continue
    check(all(e[k].strip() for k in ("player", "time", "event")), w, "player, time and event are required")
    check(e["team"] in TEAMS, w, "unknown team")
    for k in ("date", "end_date"):
        try:
            ok = (k == "end_date" and not e[k]) or datetime.date.fromisoformat(e[k]).isoformat() == e[k]
        except ValueError:
            ok = False
        check(ok, w, f"{k} must be YYYY-MM-DD")
    check(not e["end_date"] or e["end_date"] > e["date"], w, "end_date must be after date")
    check(re.fullmatch(r".+, [A-Z]{2}", e["place"]) is not None, w, "place must be City, ST")
    check(e["source"].startswith("https://") and (not e["tickets"] or e["tickets"].startswith("https://")), w, "links must be https")
    check(isinstance(e["former"], bool) and isinstance(e["confirmed"], bool), w, "former and confirmed must be true or false")
    check(len(e["note"]) <= 200, w, "note over 200 characters")
    key = (e["player"], e["date"], e["place"])
    check(key not in seen, w, "duplicate")
    seen.add(key)

if not errors:
    old = calendars.stale()
    check(not old, "calendars", f"{len(old)} feeds are out of date. Run: python3 scripts/calendars.py")
check({e["place"][-2:] for e in load("events") if isinstance(e.get("place"), str)} <= set(calendars.STATES), "events", "unknown state")

camps = load("camps")
for c in camps:
    w = f"camps ({c.get('team')})"
    check(c.get("team") in TEAMS and c.get("group") in (1, 2, 3), w, "bad team or group")
    check(str(c.get("source", "")).startswith("https://"), w, "source must be an https link")
    check(c.get("group") != 1 or 0 <= c["min_age"] < c["max_age"] <= 17, w, "bad ages")
check({c["team"] for c in camps} == TEAMS, "camps", "must cover all 32 teams")

tickets = load("tickets")
for t in tickets:
    w = f"tickets ({t.get('team')})"
    check(t.get("status") in ("estimate", "confirmed", "none"), w, "bad status")
    check(re.fullmatch(r"\d{4}|9", t.get("sort", "")) is not None, w, "sort must be MMDD, or 9 for no ticket")
    check(all(str(t.get(k, "")).startswith("https://") for k in ("source", "page")), w, "links must be https")
check(sorted(t["team"] for t in tickets) == sorted(TEAMS), "tickets", "must list each team once")
check(valid_date(load("meta")["updated"]), "meta", "bad date")

print("\n".join(errors) or "All data files look good.")
sys.exit(bool(errors))
