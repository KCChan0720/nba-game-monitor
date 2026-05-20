import os
from datetime import date as _date
from typing import List
import requests
from .models import Game, PlayEvent, GameStatus

# 启动时设置环境变量 NBA_MOCK=1 可使用 mock 数据，方便在无赛程时预览所有 UI 状态
MOCK_MODE = os.environ.get('NBA_MOCK', '') == '1'

_MOCK_GAMES = [
    Game('mock_live_1', 'GSW', 'LAL', 102, 98, GameStatus.LIVE, 3, 'PT04M21.00S', ''),
    Game('mock_live_2', 'BOS', 'MIA', 110, 82, GameStatus.LIVE, 4, 'PT01M05.00S', ''),
    Game('mock_up_1',   'DEN', 'PHX', 0,   0,  GameStatus.UPCOMING, 0, '', '2099-01-01T11:30:00Z'),
    Game('mock_up_2',   'NYK', 'BKN', 0,   0,  GameStatus.UPCOMING, 0, '', '2099-01-01T14:00:00Z'),
    Game('mock_fin_1',  'CLE', 'MIL', 118, 112, GameStatus.FINISHED, 4, '', ''),
    Game('mock_fin_2',  'OKC', 'SAS', 95,  88,  GameStatus.FINISHED, 4, '', ''),
    Game('mock_fin_3',  'NOP', 'MEM', 101, 99,  GameStatus.FINISHED, 4, '', ''),
]

_MOCK_EVENTS = {
    'mock_live_1': [
        PlayEvent(1,  'GSW', 'Stephen Curry 3PT Jump Shot (32 PTS)',    3, 'PT04M21.00S', '3pt',  '99', '96'),
        PlayEvent(2,  'LAL', 'LeBron James Driving Layup (28 PTS)',      3, 'PT03M55.00S', '2pt',  '99', '98'),
        PlayEvent(3,  'GSW', 'Draymond Green Defensive Rebound',         3, 'PT03M40.00S', 'rebound', '99', '98'),
        PlayEvent(4,  'LAL', 'Anthony Davis Block',                      3, 'PT03M20.00S', 'block',   '99', '98'),
        PlayEvent(5,  'GSW', 'Klay Thompson 3PT Jump Shot (18 PTS)',     3, 'PT02M50.00S', '3pt',  '102', '98'),
        PlayEvent(6,  'LAL', 'Austin Reaves Free Throw (8 PTS)',         3, 'PT02M10.00S', 'freethrow', '102', '99'),
        PlayEvent(7,  'GSW', 'Stephen Curry Assist',                     3, 'PT01M45.00S', 'assist',   '102', '99'),
        PlayEvent(8,  'LAL', 'LeBron James Steal',                       3, 'PT01M20.00S', 'steal',    '102', '99'),
        PlayEvent(9,  'GSW', 'Andrew Wiggins Driving Dunk (14 PTS)',     3, 'PT00M55.00S', '2pt',  '104', '99'),
        PlayEvent(10, 'LAL', 'Anthony Davis Turnaround Jumper (22 PTS)', 3, 'PT00M30.00S', '2pt',  '104', '101'),
    ],
    'mock_live_2': [
        PlayEvent(1,  'BOS', 'Jayson Tatum 3PT Jump Shot (28 PTS)',  4, 'PT01M05.00S', '3pt',  '55', '110'),
        PlayEvent(2,  'MIA', 'Jimmy Butler Free Throw (16 PTS)',      4, 'PT00M48.00S', 'freethrow', '56', '110'),
        PlayEvent(3,  'BOS', 'Jaylen Brown Assist',                   4, 'PT00M30.00S', 'assist',    '56', '110'),
    ],
}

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
    if MOCK_MODE:
        return sort_games(list(_MOCK_GAMES))
    resp = requests.get(_SCOREBOARD_URL, headers=_NBA_HEADERS, timeout=_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    games = []
    for g in data['scoreboard']['games']:
        game = Game(
            game_id=g['gameId'],
            home_tricode=g['homeTeam']['teamTricode'],
            away_tricode=g['awayTeam']['teamTricode'],
            home_score=g['homeTeam']['score'],
            away_score=g['awayTeam']['score'],
            status=GameStatus(g['gameStatus']),
            period=g.get('period', 0),
            clock=parse_clock_from_game(g),
            start_time_utc=g.get('gameTimeUTC', ''),
        )
        games.append(game)
    return sort_games(games)


def fetch_play_events(game_id: str) -> List[PlayEvent]:
    if MOCK_MODE:
        return list(_MOCK_EVENTS.get(game_id, []))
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


def fetch_games_for_date(date_str: str) -> List[Game]:
    """
    通过 NBA stats API 获取指定日期的比赛（非今日）。
    date_str 格式：'YYYY-MM-DD'
    """
    if MOCK_MODE:
        return sort_games(list(_MOCK_GAMES))
    try:
        from datetime import datetime as _dt
        dt = _dt.strptime(date_str, '%Y-%m-%d')
        game_date = dt.strftime('%m/%d/%Y')
        from nba_api.stats.endpoints import scoreboardv2
        board = scoreboardv2.ScoreboardV2(game_date=game_date)
        dfs = board.get_data_frames()
        headers_df = dfs[0]   # GameHeader
        line_df = dfs[1]      # LineScore
    except Exception:
        return []

    games = []
    for _, row in headers_df.iterrows():
        game_id = str(row['GAME_ID'])
        status_id = int(row['GAME_STATUS_ID'])
        status = {1: GameStatus.UPCOMING, 2: GameStatus.LIVE, 3: GameStatus.FINISHED}.get(status_id, GameStatus.FINISHED)

        # 从 LineScore 里找两支球队的得分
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


def today_str() -> str:
    return _date.today().isoformat()  # 'YYYY-MM-DD'
