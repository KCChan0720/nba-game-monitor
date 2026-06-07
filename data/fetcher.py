import time as _time
import random as _random
import uuid as _uuid
from datetime import date as _date
from typing import List
import requests
from .models import Game, PlayEvent, PlayerStat, GameStatus

_NBA_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)',
    'Accept': 'application/json',
    'Referer': 'https://www.nba.com',
    'Origin': 'https://www.nba.com',
}
_TIMEOUT = 10

_SCOREBOARD_URL = 'https://cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard_00.json'
_PLAYBYPLAY_URL  = 'https://cdn.nba.com/static/json/liveData/playbyplay/playbyplay_{game_id}.json'
_BOXSCORE_URL    = 'https://cdn.nba.com/static/json/liveData/boxscore/boxscore_{game_id}.json'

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
            series_text=g.get('seriesText', ''),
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


_DATE_CACHE: dict = {}   # {beijing_date: (fetch_time, games)}
_CACHE_TTL_PAST   = 3600  # 过去的日期结果不变，缓存 1 小时
_CACHE_TTL_FUTURE = 600   # 未来日期每 10 分钟刷新一次


def fetch_games_for_date(beijing_date_str: str) -> List[Game]:
    """
    通过腾讯体育 API 获取指定北京日期的 NBA 比赛。
    beijing_date_str 格式：'YYYY-MM-DD'（北京时间日期）

    原理：NBA 比赛美东晚间开打，北京时间是第二天上午。
    腾讯 startTime 用北京时间，indexID 用 NBA 赛历日期（比北京日期早一天）。
    """
    # ── 内存缓存：过去日期缓存 1 小时，未来日期缓存 10 分钟 ──────────────────
    _now = _time.monotonic()
    if beijing_date_str in _DATE_CACHE:
        _ts, _cached = _DATE_CACHE[beijing_date_str]
        _is_past = beijing_date_str < _date.today().isoformat()
        _ttl = _CACHE_TTL_PAST if _is_past else _CACHE_TTL_FUTURE
        if _now - _ts < _ttl:
            return list(_cached)

    _TQ_HEADERS = {
        'User-Agent': (
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/124.0.0.0 Safari/537.36'
        ),
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Origin': 'https://sports.qq.com',
        'Referer': 'https://sports.qq.com/nba/',
        'Connection': 'keep-alive',
        'Sec-Fetch-Site': 'same-site',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Dest': 'empty',
    }
    _STATUS_MAP = {'0': GameStatus.UPCOMING, '1': GameStatus.LIVE, '2': GameStatus.FINISHED}
    # 腾讯球队缩写 → NBA tricode
    _TQ_TRICODE = {
        '老鹰': 'ATL', '凯尔特人': 'BOS', '篮网': 'BKN', '黄蜂': 'CHA',
        '公牛': 'CHI', '骑士': 'CLE', '独行侠': 'DAL', '掘金': 'DEN',
        '活塞': 'DET', '勇士': 'GSW', '火箭': 'HOU', '步行者': 'IND',
        '快船': 'LAC', '湖人': 'LAL', '灰熊': 'MEM', '热火': 'MIA',
        '雄鹿': 'MIL', '森林狼': 'MIN', '鹈鹕': 'NOP', '尼克斯': 'NYK',
        '雷霆': 'OKC', '魔术': 'ORL', '76人': 'PHI', '太阳': 'PHX',
        '开拓者': 'POR', '国王': 'SAC', '马刺': 'SAS', '猛龙': 'TOR',
        '爵士': 'UTA', '奇才': 'WAS',
    }
    from datetime import datetime as _dt2, timedelta as _td
    try:
        # NBA 赛历日期 = 北京日期 - 1天（NBA 比赛美东晚间，北京时间是第二天上午）
        beijing_date = _dt2.strptime(beijing_date_str, '%Y-%m-%d').date()
        nba_index_date = (beijing_date - _td(days=1)).isoformat()
        qimei = _uuid.uuid4().hex  # 每次随机，避免被识别为重复请求
        url = (
            f'https://matchweb.sports.qq.com/feeds/type/list'
            f'?indexID={nba_index_date}&preLimit=0&limit=30&type=1500&indexKey=100000&qimei={qimei}'
        )
        # 403 可能是腾讯反爬限制，最多重试 5 次，指数退避 + 随机 jitter
        resp = None
        for attempt in range(5):
            resp = requests.get(url, headers=_TQ_HEADERS, timeout=_TIMEOUT)
            if resp.status_code != 403:
                break
            if attempt < 4:
                delay = (2 ** attempt) * 0.5 + _random.uniform(0, 0.5)  # 0.5s/1s/2s/4s + jitter
                _time.sleep(delay)
        resp.raise_for_status()
        items = resp.json()['data']['info']['type1500']['list']
    except Exception as e:
        return []

    games = []
    seen_matchups: set = set()
    for item in items:
        m = item.get('matchInfo', {})
        if m.get('matchType') != '2':
            continue
        left  = _TQ_TRICODE.get(m.get('leftName', ''),  '')
        right = _TQ_TRICODE.get(m.get('rightName', ''), '')
        if not left or not right:
            continue  # 过滤"待定"场次
        start_time = m.get('startTime', '')
        # 严格按北京日期过滤：startTime 必须是用户选择的北京日期
        if not start_time.startswith(beijing_date_str):
            continue
        # 去重：同一组对决只保留一条
        matchup_key = tuple(sorted([left, right]))
        if matchup_key in seen_matchups:
            continue
        seen_matchups.add(matchup_key)
        status = _STATUS_MAP.get(m.get('matchPeriod', '2'), GameStatus.FINISHED)
        games.append(Game(
            game_id=m.get('mid', ''),
            home_tricode=right,
            away_tricode=left,
            home_score=int(m.get('rightGoal', 0) or 0),
            away_score=int(m.get('leftGoal', 0) or 0),
            status=status,
            period=0,
            clock='',
            start_time_utc=start_time,
        ))
    result = sort_games(games)
    _DATE_CACHE[beijing_date_str] = (_time.monotonic(), result)
    return list(result)


def fetch_player_stats(game_id: str) -> List[PlayerStat]:
    """获取比赛双方得分榜前5球员（按得分降序）。"""
    url = _BOXSCORE_URL.format(game_id=game_id)
    try:
        resp = requests.get(url, headers=_NBA_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()['game']
        stats: List[PlayerStat] = []
        for team in [data['homeTeam'], data['awayTeam']]:
            tricode = team['teamTricode']
            for p in team.get('players', []):
                s = p.get('statistics', {})
                pts = int(s.get('points', 0) or 0)
                if pts == 0:
                    continue
                stats.append(PlayerStat(
                    name=p.get('name', ''),
                    tricode=tricode,
                    points=pts,
                    rebounds=int(s.get('reboundsTotal', 0) or 0),
                    assists=int(s.get('assists', 0) or 0),
                ))
        # 按得分降序，每队取前2名共4人
        home = sorted([s for s in stats if s.tricode == data['homeTeam']['teamTricode']], key=lambda x: -x.points)[:2]
        away = sorted([s for s in stats if s.tricode == data['awayTeam']['teamTricode']], key=lambda x: -x.points)[:2]
        return away + home
    except Exception:
        return []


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
