from datetime import date as _date
from typing import List
import requests
from .models import Game, PlayEvent, GameStatus

_NBA_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)',
    'Accept': 'application/json',
    'Referer': 'https://www.nba.com',
    'Origin': 'https://www.nba.com',
}
_TIMEOUT = 10

_SCOREBOARD_URL = 'https://cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard_00.json'
_PLAYBYPLAY_URL = 'https://cdn.nba.com/static/json/liveData/playbyplay/playbyplay_{game_id}.json'

_NOTABLE_ACTION_TYPES = {'2pt', '3pt', 'freethrow', 'rebound', 'assist', 'turnover', 'block', 'steal'}


def fetch_today_games() -> List[Game]:
    resp = requests.get(_SCOREBOARD_URL, headers=_NBA_HEADERS, timeout=_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    games = []
    for g in data['scoreboard']['games']:
        games.append(Game(
            game_id=g['gameId'],
            home_tricode=g['homeTeam']['teamTricode'],
            away_tricode=g['awayTeam']['teamTricode'],
            home_score=g['homeTeam']['score'],
            away_score=g['awayTeam']['score'],
            status=GameStatus(g['gameStatus']),
            period=g.get('period', 0),
            clock=parse_clock_from_game(g),
            start_time_utc=g.get('gameTimeUTC', ''),
        ))
    return sort_games(games)


def fetch_play_events(game_id: str) -> List[PlayEvent]:
    url = _PLAYBYPLAY_URL.format(game_id=game_id)
    resp = requests.get(url, headers=_NBA_HEADERS, timeout=_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    events = []
    for action in data['game']['actions']:
        action_type = action.get('actionType', '')
        if action_type not in _NOTABLE_ACTION_TYPES:
            continue
        events.append(PlayEvent(
            action_number=action.get('actionNumber', 0),
            team_tricode=action.get('teamTricode', ''),
            description=action.get('description', ''),
            period=action.get('period', 0),
            clock=action.get('clock', ''),
            action_type=action_type,
            score_away=str(action.get('scoreAway', '')),
            score_home=str(action.get('scoreHome', '')),
        ))
    return events[-10:]


def fetch_games_for_date(date_str: str) -> List[Game]:
    """通过 NBA stats API 获取指定日期的比赛。date_str 格式：'YYYY-MM-DD'"""
    try:
        from datetime import datetime as _dt
        dt = _dt.strptime(date_str, '%Y-%m-%d')
        game_date = dt.strftime('%m/%d/%Y')
        from nba_api.stats.endpoints import scoreboardv2
        board = scoreboardv2.ScoreboardV2(game_date=game_date)
        dfs = board.get_data_frames()
        headers_df = dfs[0]
        line_df = dfs[1]
    except Exception:
        return []

    games = []
    for _, row in headers_df.iterrows():
        game_id = str(row['GAME_ID'])
        status_id = int(row['GAME_STATUS_ID'])
        status = {1: GameStatus.UPCOMING, 2: GameStatus.LIVE, 3: GameStatus.FINISHED}.get(
            status_id, GameStatus.FINISHED
        )
        g_lines = line_df[line_df['GAME_ID'] == row['GAME_ID']]
        away_tricode = home_tricode = ''
        away_score = home_score = 0
        for _, ls in g_lines.iterrows():
            pts = int(ls['PTS'] or 0) if ls['PTS'] is not None else 0
            abbr = str(ls['TEAM_ABBREVIATION'])
            if ls['TEAM_ID'] == row['VISITOR_TEAM_ID']:
                away_tricode, away_score = abbr, pts
            else:
                home_tricode, home_score = abbr, pts
        games.append(Game(
            game_id=game_id,
            home_tricode=home_tricode,
            away_tricode=away_tricode,
            home_score=home_score,
            away_score=away_score,
            status=status,
            period=0,
            clock='',
            start_time_utc='',
        ))
    return sort_games(games)


def sort_games(games: List[Game]) -> List[Game]:
    def key(g: Game):
        if g.status == GameStatus.LIVE:
            return (0, g.score_diff())
        elif g.status == GameStatus.UPCOMING:
            return (1, g.start_time_utc)
        else:
            return (2, '')
    return sorted(games, key=key)


def parse_clock_from_game(raw: dict) -> str:
    return raw.get('gameClock', '')


def today_str() -> str:
    return _date.today().isoformat()
