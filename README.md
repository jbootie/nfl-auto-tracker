# Football Autograph Tracker

Where NFL players have been seen signing, how each training camp handles autographs, and when camp tickets are likely to come out. A fan project, not affiliated with the NFL or any team.

The page is `index.html`. Everything it shows comes from `data/`.

| File | What it holds |
|---|---|
| `sightings.json` | One line per report of a player signing, or not signing |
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

Changes go through a pull request. `scripts/validate.py` checks the files automatically.

To preview: `python3 -m http.server`, then open http://localhost:8000.
