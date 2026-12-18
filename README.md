# ACC Reality Check

**DS2002 · Fall 2026 · Capstone**

> Which ACC men's basketball teams are as good as their records, and which ones built their records on easy opponents?

## Team

| Name | GitHub | Role / main contributions |
|------|--------|---------------------------|
| Elijah Schoeniger | elijahschoeniger-cpu | Torvik ratings and the name crosswalk, ESPN pulls and box scores, SQLite schema and the six queries, the API |
| AJ Amos | pizzeman | Chart 4 from the API (the brief requires someone who did not write the API), presentation, report, API testing |

## Summary

We set out to investigate the relationship between an ACC team's schedule and its record. The data we used came from ESPN and Bart Torvik (analyst). We found that there is some discrepancy between the win record and the quality of team, though they do agree broadly across the ACC. For example, Pittsburgh's record looks better than how the team actually played (11-1, 1st in win % but 13th in efficiency margin at +14.0). Some teams are more reliant on individual players (e.g., NC State is reliant on Paul McNeil Jr.). The Barthag (rating developed by Torvik) picked the winner in 77% of the 126 games that we analyzed this season, and Louisville faced the hardest schedule (its opponents' average Barthag was 0.688).

## Links

| What | Where |
|---|---|
| Final notebook | [`2026-12-18 — ACC Reality Check — Capstone.ipynb`](./2026-12-18%20—%20ACC%20Reality%20Check%20—%20Capstone.ipynb) |
| Live API | TODO: `https://USERNAME.pythonanywhere.com` (docs at `/docs`) |
| Presentation video (≤ 8 min, every member speaks) | TODO: link that opens in a private window with no login |
| Slides | [link to slides](https://docs.google.com/presentation/d/1Hdb213vNALJriUpx1_3n91E4mY5ZbRM8LBQyNR_un6U/edit?usp=sharing) |

## Data

| Source | Address | Pulled |
|---|---|---|
| Bart Torvik team ratings (live CSV) | https://barttorvik.com/2027_team_results.csv | Saved snapshots: 2026-12-16, 2026-12-17 (`raw/torvik/torvik_YYYY-MM-DD.csv`) |
| Bart Torvik daily ratings archive | https://barttorvik.com/timemachine/bundles/2027_team_results_daily.zip | Downloaded 2026-12-17. Used for every day from 2026-11-18 with no saved CSV (28 snapshots) |
| ESPN scoreboard (JSON) | `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?groups=2&dates=YYYYMMDD&limit=200` | Every date 2026-11-01 through 2026-12-16, pulled 2026-12-17 |
| ESPN game summary (JSON) | `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event=GAME_ID` | 214 finished games, pulled 2026-12-17 |

The ESPN raw JSON (~100 MB) is not committed. Section 1 of the notebook rebuilds it from the source. The Torvik snapshots are committed, because a day that was not saved cannot be downloaded again.

## How to run

1. Open `2026-12-18 — ACC Reality Check — Capstone.ipynb` in Colab (use the **Open in Colab** button at the top of the notebook) or in Jupyter. The first code cell clones this repository if needed and moves into it, so the notebook finds the saved Torvik snapshots in `raw/torvik/`.
2. **Kernel → Restart and run all.** The first run downloads every scoreboard and box score (about 3 minutes). Later runs read `raw/` and finish in seconds.
3. Torvik refuses requests from Colab. If the download cell says so, open the CSV in a browser, save it as `raw/torvik/torvik_<today>.csv`, and rerun.
4. The load uses `INSERT OR REPLACE` on primary keys, so rerunning on a later day adds the new games and the new snapshot without duplicates. The notebook prints the row counts after two loads to show this.
5. Section 6 calls the live API at `API_URL`. Set it to your PythonAnywhere address, or set the environment variable `ACC_API_URL`. If the live site doesn't answer, the cell starts `api/main.py` locally and says so.

Requirements: `pandas`, `matplotlib`, `requests`, `fastapi`, and `uvicorn` (the last two only for the local API fallback).

## The database: `acc.db`

| Table | One row per | Primary key | Rows (2026-12-17) |
|---|---|---|---|
| `teams` | team that appears in our games (ESPN id, ESPN name, Torvik name, ACC flag) | `team_id` | 170 |
| `team_crosswalk` | spelling of a team in a source (`espn`, `espn_display`, `torvik`) and how it was matched | `(source, source_name)` | 509 |
| `ratings` | Division I team per snapshot date (adjoe, adjde, Barthag, rank, tempo, sos, WAB) | `(snapshot_date, team)` | 10,950 |
| `games` | finished game: Eastern date, UTC start, home/away ids, scores, neutral flag | `game_id` | 214 |
| `team_games` | team per game: points for/against, margin, home/away/neutral, box score totals, estimated possessions | `(game_id, team_id)` | 428 |
| `player_games` | player per game: minutes, points, rebounds, assists, steals, blocks, turnovers, shooting | `(game_id, athlete_id)` | 4,644 |

## The API

Code in [`api/main.py`](./api/main.py), packages in [`api/requirements.txt`](./api/requirements.txt). It reads only `acc.db`, and every request value goes into SQL as a `?` placeholder.

| Route | Returns | Errors |
|---|---|---|
| `GET /teams` | all 18 ACC teams: record, efficiency margin, average opponent Barthag, label | none |
| `GET /teams/{team}` | one team's summary and its last five games (accepts `Virginia`, `NC State`, `N.C. State`, or an ESPN id) | 404 for an unknown or non-ACC team |
| `GET /games?date=YYYY-MM-DD` | every game on that Eastern date with both teams and scores | 400 for a malformed date |
| `GET /matchup?a=...&b=...` | both teams' newest ratings, the favorite, the Barthag and efficiency-margin gaps | 404 unknown team, 400 same team twice |
| `GET /leaders?stat=...` | ACC players ranked per game by `points`, `rebounds`, `assists`, `steals`, or `blocks` (`min_games`, `limit` optional) | 400 for any other stat |

Labels in `/teams`: **Earned it**, **Schedule-padded**, **Record ahead of rating**, **Better than its record**, **Holding steady**, **Struggling** (rules in `api/main.py` and notebook section 6).



## Use of AI tools

Following the course's AI policy, we disclose that we used Claude (Anthropic) on this project. TODO: check this list matches what your team did, and edit it.

- **Written with Claude:** the pipeline and SQL code in the notebook, the generated answer text in section 4, the charts, the API (`api/main.py`), and this README's Data, How to run, database, and API sections.
- **Edited with Claude:** grammar and factual corrections in the summary, key findings, and reflection.
- **Written by our team:** the summary, key findings, reflection answers, and presentation. We checked the results against the notebook output.

## Key findings

- Pittsburgh, Syracuse, and Boston College had records ahead of their ratings; Louisville and North Carolina had ratings ahead of their records (18 teams, 215 team-games).
- Louisville had the hardest schedule (opponents' average Barthag 0.688) and Syracuse the easiest (0.394).
- ACC teams average 69.8 possessions per game based on 215 team-games. The final margin was five points or fewer in 39 of those 215 team-games.
- The team with the higher Barthag won 97 of 126 games (77%), and 53 of 53 when the gap was at least 0.30.

## Reflection

_Every member contributes. Write at least one solid paragraph for each question._

### 1. The crosswalk
_Which names failed to match, how did you fix them, and what would have happened to your answers if one ACC school had gone unmatched?_

Some of the team names did not match between ESPN and Torvik. Our automatic pass handled lowercase, "St." versus "State", and stripped punctuation, and by trying ESPN's short and display names it matched 161 of 170 teams. Next came a round of hand fixes, such as Miami to Miami FL, NC State to N.C. State, Ole Miss to Mississippi, UConn to Connecticut, and a few other school names. Adams State was left unmatched because it is not Division I, so Torvik does not rate it. The notebook shows that all 18 ACC teams were matched and that no Torvik row is used twice.

**TODO:** what would have happened to your answers if one ACC school had gone unmatched.


### 2. A pipeline decision
_Choose one decision, such as how you handled unrated opponents, how you estimated possessions, or how you assigned game dates. What else could you have done, and how might your results have changed?_

Converting game times to dates could have had a large impact. We chose to standardize the dates to Eastern time, which moved 139 of 214 games back to the previous day. Having inaccurate and non-standard datetimes would disrupt our time-based graphs, such as win margins. Dates would shift earlier or later, and spikes would no longer be as visible. Also, opponents would no longer accurately line up.

**TODO:** the alternative (using ESPN's UTC dates as they come) and how it would have changed your results, especially Q6.

### 3. Trust
_If the pipeline ran automatically every morning for the rest of the season, what would break first, and how would you find out?_

Torvik would refuse requests from Colab, and we would know because the cell prints a message when the download fails. The rest of the notebook would keep running on the last snapshot, so the data would quietly go stale. Torvik's file also already included games played the evening it was downloaded, so California showed 9-3 on Torvik but 8-3 in our data because of the difference in download times.

**TODO:** how you would find out each morning that the ratings had gone stale.


### 4. Your numbers and Torvik's
_Describe a place where your own calculation and Torvik's rating told different stories. Which did you believe, and why?_

With Louisville, our raw margin per 100 possessions was +11.9, whereas the Torvik-adjusted margin was +23.1. For Syracuse, our raw margin per 100 was +27.5, whereas the Torvik-adjusted margin was +14.4. For Miami, it was +36.0 versus +26.9, and for Wake Forest, +22.7 versus +14.1. The gap between raw and adjusted margin correlates approximately -0.85 with the strength of the opponent. Torvik's favorite won 97 of 126 games, or 77% of the time, and 53 of 53 when the Barthag gap was 0.30 or more.

**TODO:** which one you believed, and why.

### 5. Teamwork
_How did your team divide the work, and what would you change with another week?_

- **Eli:** extracting, transforming, and loading the data; organizing the Colab notebook and API calls.
- **AJ:** developing the presentation, writing the report, and verifying the API.

With another week, we would want to automate this pipeline outside of a Jupyter notebook, as a Python script that runs every morning.

**TODO:** what that script would do when Torvik blocks the download (Torvik has no public API, so a script can be refused too).

## Presentation outline (≤ 8 minutes, every member speaks)

| Part | Time | Speaker | One-sentence claim with its number |
|---|---|---|---|
| The question | 0.5 min | AJ Amos | How accurate are ACC records at predicting Division I skill? |
| Data and pipeline, plus one decision you can defend | 1.5 min | AJ Amos | Chose to standardize team names and time zones. |
| Findings, Q1 to Q6 | 4 min | Elijah Schoeniger | TODO |
| Live API call | 1 min | AJ Amos |  |
| What broke | 1 min | Elijah Schoeniger | TODO |

