# Football Autograph Tracker

Where NFL players have been seen signing, where they are signing next, how each training camp handles autographs, and when camp tickets are likely to come out. A fan project, not affiliated with the NFL or any team.

The page is `index.html`. Everything it shows comes from `data/`.

| File | What it holds |
|---|---|
| `sightings.json` | One line per report of a player signing, or not signing |
| `events.json` | Upcoming public signings, one line per player. Past dates hide themselves |
| `calendars/` | Calendar feeds that visitors subscribe to, one per state. Built from `events.json`, so do not edit by hand |
| `camps.json` | Camp site and signing rules. `group`: 1 kids only, 2 all ages, 3 not confirmed |
| `tickets.json` | Ticket date per team. `status`: `estimate`, `confirmed` or `none` |
| `meta.json` | Last update and the ticket year |

## Rules for new entries

- Every entry needs a public source that names the player and says he signed. A photo of a player near fans is not enough.
- Use the date of the signing. If the source gives only a month or season, use `YYYY-MM` or `YYYY`. Leave it empty rather than guess.
- `team` is the player's team on that day.
- `way` is `camp`, `pre`, `reg`, `post`, `mail` or `event`.
- Set `fan` to `true` for blogs, forums and form entries.
- Write details in your own words. Do not copy captions or articles.
- Never include home addresses, private places, or the names of fans or children.
- Mark a ticket date `confirmed` only when the team has announced it.
- Check for an existing entry before adding one.

## Rules for upcoming signings

- Only public signings in person. Leave out private and mail-in signings, and events with books or items signed ahead of time.
- The organizer, venue or ticket seller should name the player and the date. Set `confirmed` to `false` when only listing sites do, and then only if two of them agree.
- `team` is the player's current team. For a former player, use the team he is best known for and set `former` to `true`.
- `place` is always `City, ST`. Use business addresses only.
- `end_date` is for signings where the exact day is not announced. Otherwise leave it empty.
- `price` is the cheapest autograph, not an add-on. Leave it empty if it is not listed.
- After any change to `events.json`, run `python3 scripts/calendars.py` to rebuild the calendar feeds. The check fails if they are out of date.
- Write `time` like `6 p.m.`, `6 to 7 p.m.` or `11 a.m. to noon`, so that calendars can read it. Anything else becomes an all-day event.
- After the event, a source must say he signed before it goes in `sightings.json`.

Changes go through a pull request. `scripts/validate.py` checks the files automatically.

To preview: `python3 -m http.server`, then open http://localhost:8000.

## Publishing

GitHub Actions publishes the site on Cloudflare. footballautotracker.com itself is still served by GitHub Pages until the domain moves, so for now the live copy on Cloudflare has its own `workers.dev` address.

| What happens | Result |
|---|---|
| A pull request is opened or updated | The checks run, and the change goes to the staging site. With two open, staging shows the one pushed last |
| A pull request is merged | The checks run again. If they pass, the live copy is updated and then checked |
| **Actions > site > Run workflow** | Publishes again by hand. Live only from `main` |
| **Actions > roll back > Run workflow** | Puts the previous version back in one step |
| Once a day | footballautotracker.com is checked |

The address is under **View deployment** on the pull request, and in the summary of each run.

If a release, a roll back or the daily check fails, an issue is opened and assigned to the repository owner.

**To undo a bad change:** run **roll back**, then revert its pull request. Without the revert, the next merge publishes the bad change again. Running **roll back** twice returns to the newer version.

| File | What it does |
|---|---|
| `wrangler.toml` | The live and staging Workers on Cloudflare |
| `scripts/build_site.py` | Copies `index.html` and `data/` into `public/`, the only folder that is published |
| `scripts/check_live.py` | Checks a published site: version, page, data and calendar feeds |
| `e2e/` | Browser tests at phone and desktop sizes |
| `.github/workflows/` | `checks`, `site`, `roll-back` and `daily-check` |

Publishing needs two repository secrets, `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. The token expires on January 1, 2028. Replace it before then, or publishing stops.

To run the browser tests (Node 22 or later):

```
npm ci
npx playwright install chromium
npm run build
npm test
```
