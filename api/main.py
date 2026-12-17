"""ACC Reality Check API (DS2002 capstone).

Reads only acc.db, which sits next to this file on PythonAnywhere, so it never contacts
Torvik or ESPN. Every value that comes from a request goes into SQL through a ? placeholder.

Routes
  GET /teams                      all 18 ACC teams with record, efficiency margin, opponent Barthag, label
  GET /teams/{team}               one ACC team's summary and its last five games (404 if unknown)
  GET /games?date=YYYY-MM-DD      every game in the database on that Eastern date (400 if malformed)
  GET /matchup?a=...&b=...        both teams' current ratings, the favorite, and the margin gap (404 if unknown)
  GET /leaders?stat=...           ACC players per game: points, rebounds, assists, steals, blocks (400 otherwise)

Run locally:  uvicorn main:app --app-dir api --reload   then open http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query

HERE = os.path.dirname(os.path.abspath(__file__))
# On PythonAnywhere acc.db sits next to main.py. In the repository it sits one folder up.
DB_PATH = os.environ.get('ACC_DB') or next(
    (p for p in (os.path.join(HERE, 'acc.db'), os.path.join(HERE, '..', 'acc.db'))
     if os.path.exists(p) and os.path.getsize(p) > 0),
    os.path.join(HERE, 'acc.db'))

app = FastAPI(
    title='ACC Reality Check',
    description=('Which ACC men\'s basketball teams are as good as their records? '
                 'Built from Bart Torvik\'s ratings and ESPN box scores (DS2002, Fall 2026).'),
    version='1.0.0',
)

LEADER_STATS = {'points': 'pts', 'rebounds': 'reb', 'assists': 'ast', 'steals': 'stl', 'blocks': 'blk'}

LABEL_HELP = {
    'Earned it': 'top-half efficiency margin against a top-half schedule',
    'Schedule-padded': ('record ranks at least four places above the rating against a bottom-half '
                        'schedule, or unbeaten against a bottom-half schedule'),
    'Record ahead of rating': ('record ranks at least four places above the rating, '
                               'though the schedule has not been easy'),
    'Better than its record': 'rating ranks at least four places above the record',
    'Struggling': 'bottom-half rating and a .500 or losing record',
    'Holding steady': 'record and rating roughly agree',
}


def query(sql: str, params: tuple = ()) -> list[dict]:
    if not os.path.exists(DB_PATH) or os.path.getsize(DB_PATH) == 0:
        raise HTTPException(status_code=503, detail='acc.db is missing or empty on the server')
    conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


TEAM_SQL = '''
WITH latest AS (SELECT MAX(snapshot_date) AS d FROM ratings),
acc AS (SELECT team_id, espn_name, torvik_name FROM teams WHERE is_acc = 1),
r_now AS (SELECT * FROM ratings WHERE snapshot_date = (SELECT d FROM latest)),
rec AS (
    SELECT tg.team_id, COUNT(*) AS games, SUM(tg.win) AS wins,
           COUNT(*) - SUM(tg.win) AS losses, AVG(tg.margin) AS avg_margin,
           AVG(ro.barthag) AS avg_opp_barthag,
           COUNT(*) - COUNT(ro.barthag) AS unrated_opponents
    FROM team_games tg
    JOIN acc ON acc.team_id = tg.team_id
    JOIN teams o ON o.team_id = tg.opponent_id
    LEFT JOIN r_now ro ON ro.team = o.torvik_name
    GROUP BY tg.team_id
)
SELECT acc.team_id, acc.espn_name AS team, acc.torvik_name,
       rec.games, rec.wins, rec.losses,
       ROUND(1.0 * rec.wins / rec.games, 3) AS win_pct,
       ROUND(rec.avg_margin, 1)             AS avg_margin,
       ROUND(r.adjoe, 1)                    AS adjoe,
       ROUND(r.adjde, 1)                    AS adjde,
       ROUND(r.adjoe - r.adjde, 1)          AS eff_margin,
       ROUND(r.barthag, 4)                  AS barthag,
       r.barthag_rank                       AS national_rank,
       ROUND(rec.avg_opp_barthag, 3)        AS avg_opp_barthag,
       rec.unrated_opponents,
       r.snapshot_date                      AS ratings_date
FROM rec
JOIN acc ON acc.team_id = rec.team_id
JOIN r_now r ON r.team = acc.torvik_name
'''


def _rank(rows: list[dict], key: str) -> dict[int, int]:
    """Competition rank (1 = highest value), ties share a rank."""
    ordered = sorted(rows, key=lambda r: r[key], reverse=True)
    ranks, prev, prev_rank = {}, None, 0
    for i, r in enumerate(ordered, start=1):
        rank = prev_rank if r[key] == prev else i
        ranks[r['team_id']] = rank
        prev, prev_rank = r[key], rank
    return ranks


def _acc_summaries() -> list[dict]:
    rows = query(TEAM_SQL)
    half = len(rows) / 2
    wp, em, sos = _rank(rows, 'win_pct'), _rank(rows, 'eff_margin'), _rank(rows, 'avg_opp_barthag')
    for r in rows:
        t = r['team_id']
        r['win_pct_rank'], r['eff_margin_rank'], r['schedule_rank'] = wp[t], em[t], sos[t]
        gap = em[t] - wp[t]            # positive: the record ranks higher than the rating
        if em[t] > half and r['win_pct'] <= 0.5:
            label = 'Struggling'
        elif (gap >= 4 or r['losses'] == 0) and sos[t] > half:
            label = 'Schedule-padded'
        elif gap >= 4:
            label = 'Record ahead of rating'
        elif gap <= -4:
            label = 'Better than its record'
        elif em[t] <= half and sos[t] <= half:
            label = 'Earned it'
        else:
            label = 'Holding steady'
        r['label'] = label
        r['label_means'] = LABEL_HELP[label]
    return sorted(rows, key=lambda r: r['eff_margin'], reverse=True)


def _resolve(name: str, acc_only: bool) -> dict | None:
    """Find a team by ESPN name, ESPN display name, Torvik spelling, or ESPN id (case-insensitive)."""
    rows = query('''
        SELECT DISTINCT t.team_id, t.espn_name, t.torvik_name, t.is_acc
        FROM teams t
        LEFT JOIN team_crosswalk c ON c.team_id = t.team_id
        WHERE lower(t.espn_name) = lower(?) OR lower(c.source_name) = lower(?)
           OR CAST(t.team_id AS TEXT) = ?
    ''', (name.strip(), name.strip(), name.strip()))
    if acc_only:
        rows = [r for r in rows if r['is_acc'] == 1]
    return rows[0] if rows else None


@app.get('/')
def root():
    return {'project': 'ACC Reality Check', 'docs': '/docs',
            'routes': ['/teams', '/teams/{team}', '/games?date=YYYY-MM-DD',
                       '/matchup?a=...&b=...', '/leaders?stat=points'],
            'ratings_date': query('SELECT MAX(snapshot_date) AS d FROM ratings')[0]['d'],
            'last_game_date': query('SELECT MAX(game_date) AS d FROM games')[0]['d']}


@app.get('/teams')
def list_teams():
    """All 18 ACC teams with record, efficiency margin, average opponent Barthag, and a label."""
    return _acc_summaries()


@app.get('/teams/{team}')
def one_team(team: str):
    """One ACC team's summary and its last five games. Accepts 'Virginia', 'NC State', 'N.C. State', or an ESPN id."""
    hit = _resolve(team, acc_only=True)
    if hit is None:
        raise HTTPException(status_code=404, detail=f'no ACC team named {team!r}')
    summary = next(r for r in _acc_summaries() if r['team_id'] == hit['team_id'])
    summary['last_five'] = query('''
        SELECT tg.game_date, o.espn_name AS opponent, tg.site,
               tg.pts_for, tg.pts_against, tg.margin,
               CASE WHEN tg.win = 1 THEN 'W' ELSE 'L' END AS result
        FROM team_games tg
        JOIN games g ON g.game_id = tg.game_id
        JOIN teams o ON o.team_id = tg.opponent_id
        WHERE tg.team_id = ?
        ORDER BY tg.game_date DESC, g.start_utc DESC
        LIMIT 5
    ''', (hit['team_id'],))
    return summary


@app.get('/games')
def games_on(date: str = Query(..., description='Eastern date, YYYY-MM-DD')):
    """Every game in the database on that Eastern date, with both teams and both scores."""
    try:
        datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        raise HTTPException(status_code=400, detail='date must be written YYYY-MM-DD')
    return query('''
        SELECT g.game_id, g.game_date, g.start_utc,
               a.espn_name AS away, g.away_pts, h.espn_name AS home, g.home_pts,
               CASE WHEN g.neutral_site = 1 THEN 1 ELSE 0 END AS neutral_site,
               CASE WHEN g.home_pts > g.away_pts THEN h.espn_name ELSE a.espn_name END AS winner
        FROM games g
        JOIN teams h ON h.team_id = g.home_id
        JOIN teams a ON a.team_id = g.away_id
        WHERE g.game_date = ?
        ORDER BY g.start_utc
    ''', (date,))


def _rating(name: str) -> dict:
    hit = _resolve(name, acc_only=False)
    torvik = hit['torvik_name'] if hit else name.strip()
    rows = query('''
        SELECT team AS torvik_name, conf, record, ROUND(adjoe, 1) AS adjoe, ROUND(adjde, 1) AS adjde,
               ROUND(adjoe - adjde, 1) AS eff_margin, ROUND(barthag, 4) AS barthag,
               barthag_rank AS national_rank, ROUND(adjt, 1) AS adj_tempo, snapshot_date AS ratings_date
        FROM ratings
        WHERE lower(team) = lower(?) AND snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
    ''', (torvik or '',))
    if not rows:
        raise HTTPException(status_code=404, detail=f'no rated team named {name!r}')
    out = rows[0]
    out['team'] = hit['espn_name'] if hit else out['torvik_name']
    return out


@app.get('/matchup')
def matchup(a: str = Query(..., description='first team'), b: str = Query(..., description='second team')):
    """Both teams' current ratings, which one is the favorite, and the gap between their efficiency margins."""
    ra, rb = _rating(a), _rating(b)
    if ra['torvik_name'] == rb['torvik_name']:
        raise HTTPException(status_code=400, detail='a and b must be two different teams')
    fav, dog = (ra, rb) if ra['barthag'] >= rb['barthag'] else (rb, ra)
    return {
        'a': ra, 'b': rb,
        'favorite': fav['team'],
        'barthag_gap': round(fav['barthag'] - dog['barthag'], 4),
        'eff_margin_gap': round(abs(ra['eff_margin'] - rb['eff_margin']), 1),
        'note': 'favorite = higher Barthag in the newest Torvik snapshot; '
                'eff_margin_gap is points per 100 possessions on a neutral court',
    }


@app.get('/leaders')
def leaders(stat: str = Query(..., description='points, rebounds, assists, steals, or blocks'),
            min_games: int = Query(3, ge=1, description='minimum games played'),
            limit: int = Query(25, ge=1, le=200)):
    """ACC players ranked by a per-game statistic."""
    column = LEADER_STATS.get(stat.lower())
    if column is None:
        raise HTTPException(status_code=400,
                            detail=f'stat must be one of {sorted(LEADER_STATS)}, not {stat!r}')
    # The column name comes from the allow-list above, never from the request text.
    return query(f'''
        SELECT pg.player, t.espn_name AS team, COUNT(*) AS games,
               SUM(pg.{column}) AS total,
               ROUND(1.0 * SUM(pg.{column}) / COUNT(*), 1) AS per_game
        FROM player_games pg
        JOIN teams t ON t.team_id = pg.team_id
        WHERE t.is_acc = 1
        GROUP BY pg.athlete_id
        HAVING COUNT(*) >= ?
        ORDER BY per_game DESC, total DESC
        LIMIT ?
    ''', (min_games, limit))
