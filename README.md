# ACC Reality Check

**DS2002 · Fall 2026 · Capstone**

> Which ACC men's basketball teams are as good as their records, and which ones built their records on easy opponents?

<!-- STAGED FOR YOU TO WRITE: every "TODO" below is yours. The facts in the "notes" blocks come from the final notebook run on 2026-12-17. Use them, put them in your own words, and delete the notes before you submit. -->

## Team

| Name | GitHub | Role / main contributions |
|------|--------|---------------------------|
| Elijah Schoeniger | elijashschoeniger-cpu | Torvik ratings and the name crosswalk |
| Elijah Schoeniger | elijahschoeniger-cpu | ESPN pulls and box scores |
| Elijah Schoeniger | elijahschoeniger-cpu | SQLite schema and the six queries |
| AJ Amos | pizzeman | The API, plus chart 4 (drawn by someone who did not write the API) |

## Summary

We set out to investigate the relationship between an ACC teams schedule and their record. The data we used derived from ESPN and Bart Torvik (analyst). We found that there is some discrepancy between the win record and the quality of team, though they do agree broadly across the ACC. For example, Pittsburgh looks better than how the team actually played (11-1, 1st in win % but 13th in efficiency margin at +14.0) Some teams are more reliant on individual players (e.g., NC State is reliant on Paul McNeil Jr.). The Barthag (rating developed by Torvik) is an accurate predictor for 70% of the 126 ACC games that we analyzed this season, with Louisville having the highest averaged Barthag (0.688).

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

1. Open `2026-12-18 — ACC Reality Check — Capstone.ipynb` in Colab, Kaggle, or Jupyter, with this repository as the working folder. In Colab, clone the repo or mount Drive first, and keep `raw/` and `acc.db` in Drive.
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

### Deploying to PythonAnywhere (TODO: whoever owns the API)

Follow `DS2002 PythonAnywhere How-To.pdf`. In short, in a PythonAnywhere Bash console:

```bash
pip install --upgrade pythonanywhere
mkvirtualenv my_venv --python=python3.10
pip install "uvicorn[standard]" fastapi
mkdir -p ~/my_fastapi
```

Upload `api/main.py` **and** `acc.db` into `~/my_fastapi/` (Files tab). Then check the database arrived at its real size (about 2.1 MB, never 0 bytes):

```bash
ls -lh ~/my_fastapi/acc.db
```

Create the site, with your username in place of USERNAME:

```bash
pa website create --domain USERNAME.pythonanywhere.com --command '/home/USERNAME/.virtualenvs/my_venv/bin/uvicorn --app-dir /home/USERNAME/my_fastapi --uds ${DOMAIN_SOCKET} main:app'
```

After every new `acc.db` upload or code change:

```bash
pa website reload --domain USERNAME.pythonanywhere.com
```

Then put the address in the table above and in `API_URL` in notebook section 6, and rerun the notebook so chart 4 comes from the live site.

## Key findings

_TODO: three to five bullets, each with its number and the number of games it rests on._
- Pittsburgh, Syracuse, Boston College had records ahead of their ratings; Louisville and North Carolina had ratings ahead of their record.
- Louisville had the hardest schedule (0.688) and Syracuse the easiest (0.394).
- ACC teams average 69,8 possessions per game based on 215 team-games. The win margin is within five point 39 times in the same 215 team-games.
- Barthag predicted 77% of 126 games, and 53 out of 53 when the gap was at least 0.30.

> **Notes (delete before submitting).** All of these come from notebook section 4.
> - Q1: records ahead of ratings: Pittsburgh, Syracuse, Boston College, SMU, California and Wake Forest; ratings ahead of records: Louisville and North Carolina (correlation 0.56).
> - Q2: hardest schedule Louisville (0.688), easiest Syracuse (0.394); our ranking vs. Torvik's `sos` rank correlation 0.98.
> - Q3: most reliant on close wins: SMU (3 of 10 wins), Notre Dame (3 of 10 wins) and North Carolina (2 of 8 wins); trending up: Syracuse (+10.4) and Wake Forest (+3.8); trending down: North Carolina (-9.8) and Florida State (-9.4).
> - Q4: the gap between raw and adjusted margin correlates -0.85 with opponent strength. Most inflated raw numbers: Syracuse (raw +27.5 vs. adjusted +14.4), Miami (raw +36.0 vs. adjusted +26.9) and Wake Forest (raw +22.7 vs. adjusted +14.1).
> - Q5: most dependent on one scorer: NC State (Paul McNeil Jr., 24.4% of points), Florida State (Sebastian Rancik, 23.7% of points) and North Carolina (Terrence Brown, 23.7% of points).
> - Q6: favorite won 97 (77.0%) of 126 games, and 53 of 53 when the Barthag gap was 0.30 or more.

## Reflection

_Every member contributes. Write at least one solid paragraph for each question._

### 1. The crosswalk
_Which names failed to match, how did you fix them, and what would have happened to your answers if one ACC school had gone unmatched?_

Some of the team names did not match up with each other. These were fixed by hand. For example, NC State was written as N.C. State. One name did fail to match (Adams State) because it is not Division I.

> **Notes (delete).** The automatic pass (lowercase, `&` → and, St./State, punctuation stripped, trying ESPN's location, short name, and display name) matched 161 of 170 ESPN teams. Fixed by hand: Miami → Miami FL, NC State → N.C. State, Ole Miss → Mississippi, UConn → Connecticut, UAlbany → Albany, SE Louisiana → Southeastern Louisiana, Long Island University → LIU, Texas A&M-Corpus Christi → Texas A&M Corpus Chris. Left unmatched because it has no Torvik row (not Division I): Adams State. The notebook asserts that all 18 ACC teams match and that no Torvik row is used twice. An unmatched ACC school drops out of every inner join to `ratings` without any error message. Think about which answers would then cover 17 teams.

### 2. A pipeline decision
_Choose one decision. What else could you have done, and how might your results have changed?_

Converting game dates time could have had a large impact. We chose to standardize the dates as Eastern Standard, which moved 139 teams back to the previous day. Having inaccurate and non-standard datetimes would disrupt our time-based graphs, such as win margins. Dates shift earlier/later and spikes are no longer as visible. Also, opponents would no longer accurately line up. Instead, we could have chosen another timezone besides EST with similar trends. The only part that would need to accommodate this shift is the start of preseason; that cut-off must line up with whatever timezone we choose. 

> **Notes (delete).** Candidates from the decision log (notebook section 5): (a) game dates from Eastern time, which moved 139 of 214 games to the previous day; (b) unrated opponents kept in records but left out of the Q2 average and Q6 (1 game); (c) possessions estimated as FGA − OREB + TO + 0.475·FTA, averaged across both teams; (d) Q6 snapshots filled from Torvik's daily archive with a strict "dated before the game" rule.

### 3. Trust
_If the pipeline ran automatically every morning for the rest of the season, what would break first, and how would you find out?_

Torvik would refuse requests from Colab, and we would know because the cell outputs when the command fails. Also, data would not change day after day since the program will just be using stale data. To fix, the project can be converted into a simple python script that is stored and maintained on Github outside of a Colab notebook. That script has access to the public Torvik API. We would know that the service works by seeing updated data day after day.

> **Notes (delete).** Things that actually came up or nearly did: Torvik refuses requests from Colab; Torvik retired the per-day archive files in favor of a season bundle; the live CSV already includes games from the evening it was downloaded (California 9-3 on Torvik vs. 8-3 in our games); one team-game's player points don't add up to the team score (1 of 428); ESPN's JSON is undocumented. The pipeline's `require()` helper and asserts fail loudly.

### 4. Your numbers and Torvik's
_Describe a place where your own calculation and Torvik's rating told different stories. Which did you believe, and why?_

TODO

> **Notes (delete).** Q4 is the natural one: Louisville has a raw margin of +11.9 per 100 possessions but Torvik's adjusted margin is +23.1, against the toughest schedule (opponents' average Barthag 0.688). Syracuse is the reverse: raw +27.5, adjusted +14.4. Or Q2: Stanford ranks 8th by our average opponent Barthag but 10th by Torvik's sos.

### 5. Teamwork
_How did your team divide the work, and what would you change with another week?_

Eli - in charge of extracting, transforming, and loading data for project. Also, organizing colab and API calls
AJ - in charge of developing presentation, writing report, and verifying API implementation

With another week, we would want to work on automating this program independently of Jupyter notebook. Discussed above, ideally we'd move the project to a separate Python script with unlimited access to Torvik data. In this way, the csv does not need to be downloaded manually from the Internet.

## Presentation outline (≤ 8 minutes, every member speaks)

| Part | Time | Speaker | One-sentence claim with its number |
|---|---|---|---|
| The question | 0.5 min | AJ Amos | How accurate are ACC records at predicting Division 1 skill? |
| Data and pipeline, plus one decision you can defend | 1.5 min | AJ Amos | Chose to standardize team name and timezone. |
| Findings, Q1 to Q6 | 4 min | Elijah Schoeniger | TODO |
| Live API call | 1 min | AJ Amos |  |
| What broke | 1 min | Elijah Schoeniger | TODO |

## Submission checklist (due Fri Dec 18, 11:59 pm ET)

- [ ] Rerun the notebook on the 18th (Restart & Run All) so it has the newest games and snapshot, then push with its outputs
- [ ] `acc.db` from that run committed **and** uploaded to PythonAnywhere, site reloaded
- [ ] `API_URL` in section 6 set to the live address; chart 4 printed "calling the API at https://…pythonanywhere.com"
- [ ] Team names in notebook section 0 and in this README; chart 4's author named in section 6
- [ ] Summary, key findings, and the five reflection answers written; notes blocks deleted
- [ ] Video recorded, link tested in a private window, pasted here and in notebook section 8
- [ ] Canvas: repo URL, live API URL, video link
