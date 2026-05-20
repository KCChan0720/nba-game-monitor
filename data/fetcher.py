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
        ))
    return events[-10:]  # most recent 10 notable events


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
