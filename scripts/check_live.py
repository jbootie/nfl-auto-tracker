"""Checks that a published copy of the site works: the page, its data and the calendar feeds.

python3 scripts/check_live.py https://footballautotracker.com
  --version X      also wait until version X is the one being served
  --not-version X  also wait until version X is no longer served (after a roll back)
  --tries N        how often to try, 10 seconds apart (default 3)
  --print-version  only print the version being served
"""
import argparse, json, sys, time, urllib.request

DATA = ("sightings", "camps", "tickets", "events", "meta")


def get(url):
    """Returns the body and the content type. Anything but a 200 is an error."""
    fresh = f"{url}?check={time.time_ns()}"
    r = urllib.request.Request(fresh, headers={"User-Agent": "football-autograph-tracker-check", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(r, timeout=20) as f:
        if f.status != 200:
            raise ValueError(f"{url} answered {f.status}")
        return f.read().decode("utf-8"), f.headers.get("Content-Type", "")


def served(site):
    return json.loads(get(f"{site}/version.json")[0])["version"]


def check(site, version, not_version):
    if version or not_version:
        now = served(site)
        if version and now != version:
            raise ValueError(f"version {now} is being served, not {version}")
        if not_version and now == not_version:
            raise ValueError(f"version {now} is still being served")
    page, kind = get(f"{site}/")
    if "text/html" not in kind or "<title>Football Autograph Tracker</title>" not in page:
        raise ValueError("the front page is not the tracker")
    for name in DATA:
        if not json.loads(get(f"{site}/data/{name}.json")[0]) and name != "events":
            raise ValueError(f"data/{name}.json is empty")
    for name in ("all", "MD"):
        feed, kind = get(f"{site}/data/calendars/{name}.ics")
        if "text/calendar" not in kind or not feed.startswith("BEGIN:VCALENDAR"):
            raise ValueError(f"the {name} calendar feed is not a calendar ({kind})")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("site")
    p.add_argument("--version", default="")
    p.add_argument("--not-version", default="")
    p.add_argument("--tries", type=int, default=3)
    p.add_argument("--print-version", action="store_true")
    a = p.parse_args()
    site = a.site.rstrip("/")
    if a.print_version:
        print(served(site))
        return
    for n in range(1, a.tries + 1):
        try:
            check(site, a.version, a.not_version)
            print(f"{site} works.")
            return
        except (OSError, ValueError, KeyError) as e:
            print(f"Try {n} of {a.tries}: {e}", file=sys.stderr)
            if n < a.tries:
                time.sleep(10)
    sys.exit(f"{site} failed the check.")


if __name__ == "__main__":
    main()
