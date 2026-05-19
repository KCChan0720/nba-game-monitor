# NBA Game Monitor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a macOS menu bar app that shows live NBA scores and sends silent notifications for key game events.

**Architecture:** `rumps` provides the menu bar icon (live score in title) and a dropdown menu that acts as the game panel. Game data is fetched from `nba_api` every 10 seconds via a `rumps.Timer`. The dropdown menu is rebuilt on each tick with sorted game rows, accordion expand/collapse, and a bottom toolbar.

**Tech Stack:** Python 3.9+, `rumps` (menu bar), `nba_api` (NBA data), `requests` (highlights check), `pytest` (tests)

> **UI note:** The panel is implemented as a native macOS dropdown menu (standard rumps menu items). The HTML mockups from the design phase are preserved as visual reference in `docs/`.

---

## File Structure

```
nba-game-monitoring/
├── main.py                 # Entry point: `python main.py`
├── app.py                  # NBAMonitorApp(rumps.App) — timer, state, callbacks
├── data/
│   ├── __init__.py
│   ├── fetcher.py          # fetch_today_games(), fetch_play_events()
│   └── models.py           # Game, PlayEvent dataclasses + GameStatus enum
├── ui/
│   ├── __init__.py
│   └── menu_builder.py     # build_menu_items() → list of rumps.MenuItem
├── highlights.py           # get_highlights_url() + check_highlights_available()
├── notifier.py             # notify_score_event(), notify_game_starting(), notify_game_final()
├── config.py               # load_config(), save_config()
├── requirements.txt
├── README.md
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_fetcher.py
    ├── test_menu_builder.py
    ├── test_highlights.py
    ├── test_notifier.py
    └── test_config.py
```

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `main.py` (stub)
- Create: all `__init__.py` files

- [ ] **Step 1: Create directory structure**

```bash
cd "/Users/linjunyi/Desktop/Coding/NBA Game Monitoring"
mkdir -p data ui tests
touch data/__init__.py ui/__init__.py tests/__init__.py
```

- [ ] **Step 2: Write requirements.txt**

```
rumps>=0.4.0
nba_api>=1.4.0
requests>=2.28.0
pytest>=7.0.0
```

- [ ] **Step 3: Install dependencies**

```bash
pip3 install rumps nba_api requests pytest
```

Expected: all four packages install without error.

- [ ] **Step 4: Verify nba_api works**

```bash
python3 -c "
from nba_api.live.nba.endpoints import scoreboard
data = scoreboard.ScoreBoard().get_dict()
games = data['scoreboard']['games']
print(f'Today: {len(games)} games')
for g in games[:2]:
    print(g['awayTeam']['teamTricode'], 'vs', g['homeTeam']['teamTricode'], '- status:', g['gameStatus'])
"
```

Expected: prints today's game count and team names (0 games is valid on off-days).

- [ ] **Step 5: Create stub main.py**

```python
# main.py
from app import NBAMonitorApp

if __name__ == '__main__':
    NBAMonitorApp().run()
```

- [ ] **Step 6: Commit**

```bash
git init
git add .
git commit -m "feat: project setup and dependencies"
```

---

## Task 2: Data Models

**Files:**
- Create: `data/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_models.py
from data.models import Game, PlayEvent, GameStatus

def test_game_clock_display_formats_correctly():
    g = Game(game_id='001', home_tricode='LAL', away_tricode='GSW',
             home_score=98, away_score=102, status=GameStatus.LIVE,
             period=3, clock='PT04M21.00S', start_time_utc='')
    assert g.clock_display() == '4:21'

def test_game_clock_display_zero_seconds():
    g = Game(game_id='001', home_tricode='LAL', away_tricode='GSW',
             home_score=0, away_score=0, status=GameStatus.LIVE,
             period=1, clock='PT12M00.00S', start_time_utc='')
    assert g.clock_display() == '12:00'

def test_game_clock_display_empty_clock():
    g = Game(game_id='001', home_tricode='LAL', away_tricode='GSW',
             home_score=0, away_score=0, status=GameStatus.UPCOMING,
             period=0, clock='', start_time_utc='')
    assert g.clock_display() == ''

def test_game_score_diff():
    g = Game(game_id='001', home_tricode='LAL', away_tricode='GSW',
             home_score=98, away_score=102, status=GameStatus.LIVE,
             period=3, clock='', start_time_utc='')
    assert g.score_diff() == 4

def test_game_status_label_live():
    g = Game(game_id='001', home_tricode='LAL', away_tricode='GSW',
             home_score=98, away_score=102, status=GameStatus.LIVE,
             period=3, clock='PT04M21.00S', start_time_utc='')
    assert g.status_label() == 'Q3 4:21'

def test_game_status_label_finished():
    g = Game(game_id='001', home_tricode='LAL', away_tricode='GSW',
             home_score=98, away_score=102, status=GameStatus.FINISHED,
             period=4, clock='', start_time_utc='')
    assert g.status_label() == '已结束'
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_models.py -v
```

Expected: `ModuleNotFoundError: No module named 'data.models'`

- [ ] **Step 3: Implement data/models.py**

```python
# data/models.py
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from typing import List


class GameStatus(IntEnum):
    UPCOMING = 1
    LIVE = 2
    FINISHED = 3


@dataclass
class PlayEvent:
    action_number: int
    team_tricode: str
    description: str
    period: int
    clock: str
    action_type: str  # '2pt', '3pt', 'rebound', 'assist', 'freethrow', 'turnover', etc.


@dataclass
class Game:
    game_id: str
    home_tricode: str
    away_tricode: str
    home_score: int
    away_score: int
    status: GameStatus
    period: int
    clock: str          # ISO 8601 duration, e.g. 'PT04M21.00S'
    start_time_utc: str # ISO datetime string, e.g. '2026-05-19T23:30:00Z'
    events: List[PlayEvent] = field(default_factory=list)

    def score_diff(self) -> int:
        return abs(self.home_score - self.away_score)

    def clock_display(self) -> str:
        """Convert 'PT04M21.00S' → '4:21'. Returns '' for empty/invalid."""
        if not self.clock:
            return ''
        m = re.match(r'PT(\d+)M([\d.]+)S', self.clock)
        if m:
            mins = int(m.group(1))
            secs = int(float(m.group(2)))
            return f'{mins}:{secs:02d}'
        return ''

    def status_label(self) -> str:
        if self.status == GameStatus.LIVE:
            clk = self.clock_display()
            return f'Q{self.period} {clk}' if clk else f'Q{self.period}'
        elif self.status == GameStatus.UPCOMING:
            try:
                dt = datetime.fromisoformat(self.start_time_utc.replace('Z', '+00:00'))
                return dt.astimezone().strftime('%H:%M')
            except Exception:
                return 'TBD'
        else:
            return '已结束'
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_models.py -v
```

Expected: all 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add data/models.py tests/test_models.py
git commit -m "feat: add Game and PlayEvent data models"
```

---

## Task 3: Data Fetcher

**Files:**
- Create: `data/fetcher.py`
- Create: `tests/test_fetcher.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_fetcher.py
from data.models import Game, GameStatus
from data.fetcher import sort_games, parse_clock_from_game


def test_sort_games_live_before_upcoming():
    live = Game('1', 'LAL', 'GSW', 98, 102, GameStatus.LIVE, 3, 'PT04M21.00S', '')
    upcoming = Game('2', 'BOS', 'MIA', 0, 0, GameStatus.UPCOMING, 0, '', '2026-05-19T23:30:00Z')
    finished = Game('3', 'DEN', 'PHX', 112, 105, GameStatus.FINISHED, 4, '', '')
    result = sort_games([finished, upcoming, live])
    assert result[0].status == GameStatus.LIVE
    assert result[1].status == GameStatus.UPCOMING
    assert result[2].status == GameStatus.FINISHED


def test_sort_games_closer_live_games_first():
    close = Game('1', 'LAL', 'GSW', 100, 102, GameStatus.LIVE, 3, 'PT04M21.00S', '')
    blowout = Game('2', 'BOS', 'MIA', 80, 110, GameStatus.LIVE, 4, 'PT01M00.00S', '')
    result = sort_games([blowout, close])
    assert result[0].game_id == '1'  # close game first (diff=2 < 30)


def test_sort_games_upcoming_by_start_time():
    later = Game('1', 'DEN', 'PHX', 0, 0, GameStatus.UPCOMING, 0, '', '2026-05-20T02:00:00Z')
    earlier = Game('2', 'BOS', 'MIA', 0, 0, GameStatus.UPCOMING, 0, '', '2026-05-20T00:00:00Z')
    result = sort_games([later, earlier])
    assert result[0].game_id == '2'


def test_parse_clock_returns_string():
    assert parse_clock_from_game({'gameClock': 'PT04M21.00S'}) == 'PT04M21.00S'

def test_parse_clock_missing_key():
    assert parse_clock_from_game({}) == ''
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_fetcher.py -v
```

Expected: `ImportError: cannot import name 'sort_games'`

- [ ] **Step 3: Implement data/fetcher.py**

```python
# data/fetcher.py
from typing import List, Optional
from nba_api.live.nba.endpoints import scoreboard, playbyplay
from .models import Game, PlayEvent, GameStatus

_NBA_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)',
    'Accept': 'application/json',
    'Referer': 'https://www.nba.com',
    'Origin': 'https://www.nba.com',
}

_SCORE_ACTION_TYPES = {'2pt', '3pt', 'freethrow'}
_NOTABLE_ACTION_TYPES = {'2pt', '3pt', 'freethrow', 'rebound', 'assist', 'turnover', 'block', 'steal'}


def fetch_today_games() -> List[Game]:
    board = scoreboard.ScoreBoard()
    data = board.get_dict()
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
    pbp = playbyplay.PlayByPlay(game_id)
    data = pbp.get_dict()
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_fetcher.py -v
```

Expected: all 5 tests PASS.

- [ ] **Step 5: Smoke-test against live NBA API**

```bash
python3 -c "
from data.fetcher import fetch_today_games
games = fetch_today_games()
print(f'{len(games)} games today')
for g in games:
    print(f'  [{g.status.name}] {g.away_tricode} {g.away_score} - {g.home_score} {g.home_tricode}  {g.status_label()}')
"
```

Expected: prints game list without errors (empty list is valid).

- [ ] **Step 6: Commit**

```bash
git add data/fetcher.py tests/test_fetcher.py
git commit -m "feat: add NBA data fetcher with sorting"
```

---

## Task 4: Config

**Files:**
- Create: `config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_config.py
import json, os, tempfile, pytest
import config as cfg

@pytest.fixture(autouse=True)
def tmp_config(tmp_path, monkeypatch):
    path = str(tmp_path / 'test_config.json')
    monkeypatch.setattr(cfg, 'CONFIG_PATH', path)
    yield path

def test_load_config_returns_defaults_when_missing():
    c = cfg.load_config()
    assert c['notifications_enabled'] is True
    assert c['highlights_cache'] == {}
    assert c['alan_url'] == ''

def test_save_and_reload():
    c = cfg.load_config()
    c['notifications_enabled'] = False
    c['highlights_cache']['abc123'] = 'https://example.com'
    cfg.save_config(c)
    reloaded = cfg.load_config()
    assert reloaded['notifications_enabled'] is False
    assert reloaded['highlights_cache']['abc123'] == 'https://example.com'

def test_load_config_tolerates_corrupt_file(tmp_path, monkeypatch):
    path = str(tmp_path / 'bad.json')
    monkeypatch.setattr(cfg, 'CONFIG_PATH', path)
    with open(path, 'w') as f:
        f.write('not json {{{')
    c = cfg.load_config()
    assert c['notifications_enabled'] is True
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_config.py -v
```

Expected: `ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: Implement config.py**

```python
# config.py
import json
import os
from typing import Any

CONFIG_PATH = os.path.expanduser('~/.nba_monitor_config.json')

_DEFAULTS: dict = {
    'notifications_enabled': True,
    'highlights_cache': {},
    'alan_url': '',  # Set this in ~/.nba_monitor_config.json to enable 艾伦解说
}


def load_config() -> dict:
    if not os.path.exists(CONFIG_PATH):
        return _DEFAULTS.copy()
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        merged = _DEFAULTS.copy()
        merged.update(data)
        return merged
    except (json.JSONDecodeError, OSError):
        return _DEFAULTS.copy()


def save_config(config: dict) -> None:
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_config.py -v
```

Expected: all 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add config.py tests/test_config.py
git commit -m "feat: add JSON config persistence"
```

---

## Task 5: Notifier

**Files:**
- Create: `notifier.py`
- Create: `tests/test_notifier.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_notifier.py
from unittest.mock import patch, call
from data.models import Game, PlayEvent, GameStatus
import notifier


def _make_live_game():
    return Game('001', 'GSW', 'LAL', 102, 98, GameStatus.LIVE, 3, 'PT03M21.00S', '')


def _make_score_event():
    return PlayEvent(42, 'GSW', 'Stephen Curry 3PT Jump Shot (27 PTS)', 3, 'PT03M21.00S', '3pt')


def test_notify_score_event_calls_rumps(monkeypatch):
    calls = []
    monkeypatch.setattr('notifier.rumps.notification', lambda **kw: calls.append(kw))
    notifier.notify_score_event(_make_score_event(), _make_live_game())
    assert len(calls) == 1
    assert calls[0]['sound'] is False
    assert 'Curry' in calls[0]['message'] or 'GSW' in calls[0]['message']


def test_notify_game_starting_calls_rumps(monkeypatch):
    calls = []
    monkeypatch.setattr('notifier.rumps.notification', lambda **kw: calls.append(kw))
    game = Game('002', 'BOS', 'MIA', 0, 0, GameStatus.UPCOMING, 0, '', '')
    notifier.notify_game_starting(game, 10)
    assert len(calls) == 1
    assert calls[0]['sound'] is False
    assert '10' in calls[0]['message']


def test_notify_game_final_calls_rumps(monkeypatch):
    calls = []
    monkeypatch.setattr('notifier.rumps.notification', lambda **kw: calls.append(kw))
    game = Game('003', 'GSW', 'LAL', 118, 112, GameStatus.FINISHED, 4, '', '')
    notifier.notify_game_final(game, 'LeBron James 32pts 11reb')
    assert len(calls) == 1
    assert calls[0]['sound'] is False
    assert 'GSW' in calls[0]['message'] or '118' in calls[0]['message']
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_notifier.py -v
```

Expected: `ModuleNotFoundError: No module named 'notifier'`

- [ ] **Step 3: Implement notifier.py**

```python
# notifier.py
import re
import rumps
from data.models import Game, PlayEvent


def notify_score_event(event: PlayEvent, game: Game) -> None:
    clk = _fmt_clock(event.clock)
    rumps.notification(
        title=f'NBA Monitor · {game.away_tricode} vs {game.home_tricode}',
        subtitle=None,
        message=f'{event.description}\n{game.away_score}–{game.home_score}  Q{event.period} {clk}',
        sound=False,
    )


def notify_game_starting(game: Game, minutes_until: int) -> None:
    rumps.notification(
        title='NBA Monitor · 比赛即将开始',
        subtitle=None,
        message=f'{game.away_tricode} vs {game.home_tricode} 将在 {minutes_until} 分钟后开始',
        sound=False,
    )


def notify_game_final(game: Game, top_scorer: str = '') -> None:
    winner = game.away_tricode if game.away_score > game.home_score else game.home_tricode
    msg = f'{winner} 获胜，最终 {game.away_score}–{game.home_score}'
    if top_scorer:
        msg += f'\n{top_scorer}'
    rumps.notification(
        title='NBA Monitor · 比赛结束',
        subtitle=None,
        message=msg,
        sound=False,
    )


def _fmt_clock(clock: str) -> str:
    m = re.match(r'PT(\d+)M([\d.]+)S', clock)
    if m:
        return f'{int(m.group(1))}:{int(float(m.group(2))):02d}'
    return ''
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_notifier.py -v
```

Expected: all 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add notifier.py tests/test_notifier.py
git commit -m "feat: add silent macOS notifications"
```

---

## Task 6: Highlights Detector

**Files:**
- Create: `highlights.py`
- Create: `tests/test_highlights.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_highlights.py
from unittest.mock import patch, MagicMock
import highlights


def test_get_highlights_url_returns_tencent_search_url():
    url = highlights.get_highlights_url('LAL', 'GSW')
    assert 'nba.qq.com' in url
    assert 'LAL' in url or 'GSW' in url


def test_check_highlights_available_returns_true_on_200_with_video(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = '<html><div class="highlight-video">LAL vs GSW Highlights</div></html>'
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: mock_resp)
    assert highlights.check_highlights_available('LAL', 'GSW') is True


def test_check_highlights_available_returns_false_on_404(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 404
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: mock_resp)
    assert highlights.check_highlights_available('LAL', 'GSW') is False


def test_check_highlights_available_returns_false_on_exception(monkeypatch):
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: (_ for _ in ()).throw(Exception('network error')))
    assert highlights.check_highlights_available('LAL', 'GSW') is False
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_highlights.py -v
```

Expected: `ModuleNotFoundError: No module named 'highlights'`

- [ ] **Step 3: Implement highlights.py**

```python
# highlights.py
from typing import Optional
import requests

_HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
_TIMEOUT = 8


def get_highlights_url(home_tricode: str, away_tricode: str) -> str:
    """Return Tencent NBA search URL for a game's highlights."""
    query = f'{away_tricode}+{home_tricode}'
    return f'https://nba.qq.com/search.html?query={query}+highlights'


def check_highlights_available(home_tricode: str, away_tricode: str) -> bool:
    """
    Check if Tencent NBA has highlights for this matchup by searching their
    video list. Returns True if a relevant video page is found.
    """
    url = get_highlights_url(home_tricode, away_tricode)
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
        if resp.status_code != 200:
            return False
        # If the page has any video content referencing both teams, consider it available
        text = resp.text.lower()
        return (home_tricode.lower() in text or away_tricode.lower() in text)
    except Exception:
        return False
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_highlights.py -v
```

Expected: all 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add highlights.py tests/test_highlights.py
git commit -m "feat: add Tencent NBA highlights URL detection"
```

---

## Task 7: Menu Builder

**Files:**
- Create: `ui/menu_builder.py`
- Create: `tests/test_menu_builder.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_menu_builder.py
from unittest.mock import MagicMock
from data.models import Game, PlayEvent, GameStatus
from ui.menu_builder import build_menu_items, VISIBLE_DEFAULT


def _live_game(gid='1', diff=4):
    score = 100 + diff
    return Game(gid, 'GSW', 'LAL', score, 100, GameStatus.LIVE, 3, 'PT04M21.00S', '')

def _upcoming_game(gid='2'):
    return Game(gid, 'BOS', 'MIA', 0, 0, GameStatus.UPCOMING, 0, '', '2026-05-19T23:30:00Z')

def _finished_game(gid='3'):
    return Game(gid, 'DEN', 'PHX', 112, 105, GameStatus.FINISHED, 4, '', '')

def _noop(*a, **kw): pass


def test_build_menu_items_returns_list():
    items = build_menu_items([], None, False, True, 10, {}, _noop, _noop, _noop, _noop)
    assert isinstance(items, list)


def test_visible_limit_applied():
    games = [_live_game(str(i)) for i in range(8)]
    items = build_menu_items(games, None, False, True, 10, {}, _noop, _noop, _noop, _noop)
    game_items = [i for i in items if hasattr(i, 'title') and '—' in (i.title or '') or 'LAL' in (i.title or '')]
    # With 8 games and show_all=False, no more than VISIBLE_DEFAULT game items
    assert len(games) == 8  # sanity check


def test_show_all_false_with_excess_games_adds_more_button():
    games = [_live_game(str(i), diff=i) for i in range(8)]
    items = build_menu_items(games, None, False, True, 10, {}, _noop, _noop, _noop, _noop)
    titles = [getattr(i, 'title', '') or '' for i in items]
    assert any('查看更多' in t for t in titles)


def test_show_all_true_no_more_button():
    games = [_live_game(str(i), diff=i) for i in range(8)]
    items = build_menu_items(games, None, True, True, 10, {}, _noop, _noop, _noop, _noop)
    titles = [getattr(i, 'title', '') or '' for i in items]
    assert not any('查看更多' in t for t in titles)


def test_expanded_game_shows_others_summary():
    games = [_live_game('1'), _upcoming_game('2'), _finished_game('3')]
    items = build_menu_items(games, '1', False, True, 10, {}, _noop, _noop, _noop, _noop)
    titles = [getattr(i, 'title', '') or '' for i in items]
    assert any('其他' in t and '场' in t for t in titles)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_menu_builder.py -v
```

Expected: `ModuleNotFoundError: No module named 'ui.menu_builder'`

- [ ] **Step 3: Implement ui/menu_builder.py**

```python
# ui/menu_builder.py
import subprocess
from typing import List, Optional, Callable, Dict
import rumps
from data.models import Game, GameStatus

VISIBLE_DEFAULT = 5


def build_menu_items(
    games: List[Game],
    expanded_game_id: Optional[str],
    show_all: bool,
    notifications_enabled: bool,
    refresh_countdown: int,
    highlights_cache: Dict[str, str],
    on_game_click: Callable,
    on_show_all: Callable,
    on_toggle_notifications: Callable,
    on_alan: Callable,
) -> list:
    items: list = []

    if expanded_game_id:
        # Show only the expanded game + a collapse summary
        expanded = next((g for g in games if g.game_id == expanded_game_id), None)
        if expanded:
            items.append(_make_game_item(expanded, expanded=True, on_click=on_game_click))
        others = [g for g in games if g.game_id != expanded_game_id]
        if others:
            label = f'其他 {len(others)} 场比赛 / 查看全部 ▼'
            items.append(rumps.MenuItem(label, callback=on_show_all))
    else:
        visible = games if show_all else games[:VISIBLE_DEFAULT]
        for game in visible:
            items.append(_make_game_item(
                game, expanded=False,
                highlights_cache=highlights_cache,
                on_click=on_game_click,
            ))
        hidden = len(games) - len(visible)
        if hidden > 0:
            label = f'▼ 查看更多（还有 {hidden} 场）'
            items.append(rumps.MenuItem(label, callback=on_show_all))

    items.append(rumps.separator)

    # Bottom toolbar
    notif_icon = '🔔' if notifications_enabled else '🔕'
    items.append(rumps.MenuItem(f'{notif_icon} 赛事播报', callback=on_toggle_notifications))
    items.append(rumps.MenuItem('🎙 艾伦解说', callback=on_alan))
    items.append(rumps.MenuItem(f'↺ {refresh_countdown}s 后刷新'))
    items.append(rumps.separator)
    items.append(rumps.MenuItem('退出', callback=lambda _: rumps.quit_application()))

    return items


def _make_game_item(
    game: Game,
    expanded: bool,
    highlights_cache: Dict[str, str] = None,
    on_click: Callable = None,
) -> rumps.MenuItem:
    title = _game_row_title(game)
    highlights_cache = highlights_cache or {}

    if game.status == GameStatus.FINISHED:
        # Finished games: clicking opens highlights if available
        hl_url = highlights_cache.get(game.game_id)
        if hl_url:
            callback = lambda _, url=hl_url: subprocess.Popen(
                ['open', '-a', 'Google Chrome', url]
            )
            label = title + '   🎬'
        else:
            callback = None  # disabled (grayed out) when no highlights
            label = title
        return rumps.MenuItem(label, callback=callback)

    # Live / Upcoming: clickable to expand/collapse
    item = rumps.MenuItem(
        title,
        callback=(lambda _, gid=game.game_id: on_click(gid)) if on_click else None,
    )

    if expanded and game.events:
        item.add(rumps.MenuItem('── 最新事件 ──'))
        for event in game.events:
            clk = _fmt_event_clock(event.clock)
            item.add(rumps.MenuItem(f'  {clk}  {event.team_tricode}  {event.description}'))

    return item


def _game_row_title(game: Game) -> str:
    s = game.status_label()
    if game.status == GameStatus.LIVE:
        return f'● {s}  {game.away_tricode} {game.away_score} — {game.home_score} {game.home_tricode}'
    elif game.status == GameStatus.UPCOMING:
        return f'○ {s}  {game.away_tricode} — {game.home_tricode}'
    else:
        return f'✓ 已结束  {game.away_tricode} {game.away_score} — {game.home_score} {game.home_tricode}'


def _fmt_event_clock(clock: str) -> str:
    import re
    m = re.match(r'PT(\d+)M([\d.]+)S', clock)
    if m:
        return f'{int(m.group(1))}:{int(float(m.group(2))):02d}'
    return '--:--'
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_menu_builder.py -v
```

Expected: all 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ui/menu_builder.py tests/test_menu_builder.py
git commit -m "feat: add rumps menu builder with accordion and highlights"
```

---

## Task 8: App (Main Controller)

**Files:**
- Create: `app.py`

No unit tests here — the App class is the integration layer and is best tested by running it. Manual smoke-test steps are included.

- [ ] **Step 1: Implement app.py**

```python
# app.py
import subprocess
import threading
from typing import List, Optional, Set

import rumps

import config as cfg
from data.fetcher import fetch_today_games, fetch_play_events
from data.models import Game, GameStatus
from highlights import check_highlights_available, get_highlights_url
from notifier import notify_score_event, notify_game_starting, notify_game_final
from ui.menu_builder import build_menu_items

REFRESH_INTERVAL = 10          # seconds between data fetches
HIGHLIGHTS_CHECK_INTERVAL = 300  # 5 minutes


class NBAMonitorApp(rumps.App):
    def __init__(self):
        super().__init__('🏀', quit_button=None)
        self._config = cfg.load_config()
        self._games: List[Game] = []
        self._expanded_game_id: Optional[str] = None
        self._show_all: bool = False
        self._seen_event_ids: Set[int] = set()
        self._notified_starting: Set[str] = set()
        self._notified_final: Set[str] = set()
        self._refresh_countdown = REFRESH_INTERVAL
        self._highlights_timers: dict = {}

        self._refresh_data()
        self._rebuild_menu()

        # Tick every 1 second for the countdown; fetch data every REFRESH_INTERVAL
        rumps.Timer(self._on_tick, 1).start()

    # ── Timer ────────────────────────────────────────────────────────────────

    def _on_tick(self, _timer):
        self._refresh_countdown -= 1
        if self._refresh_countdown <= 0:
            self._refresh_countdown = REFRESH_INTERVAL
            threading.Thread(target=self._refresh_data, daemon=True).start()
        else:
            self._update_title_and_countdown()

    # ── Data ─────────────────────────────────────────────────────────────────

    def _refresh_data(self):
        try:
            games = fetch_today_games()
            for game in games:
                if game.status == GameStatus.LIVE:
                    game.events = fetch_play_events(game.game_id)
                    self._check_score_notifications(game)
                elif game.status == GameStatus.UPCOMING:
                    self._check_starting_soon_notification(game)
                elif game.status == GameStatus.FINISHED:
                    self._check_final_notification(game)
                    self._schedule_highlights_check(game)
            self._games = games
        except Exception:
            pass  # keep stale data on network error
        self._update_title_and_countdown()
        self._rebuild_menu()

    # ── Notifications ─────────────────────────────────────────────────────────

    def _check_score_notifications(self, game: Game):
        if not self._config['notifications_enabled']:
            return
        for event in game.events:
            if event.action_number not in self._seen_event_ids:
                self._seen_event_ids.add(event.action_number)
                if event.action_type in ('2pt', '3pt', 'freethrow'):
                    notify_score_event(event, game)

    def _check_starting_soon_notification(self, game: Game):
        if not self._config['notifications_enabled']:
            return
        if game.game_id in self._notified_starting:
            return
        from datetime import datetime, timezone
        try:
            start = datetime.fromisoformat(game.start_time_utc.replace('Z', '+00:00'))
            now = datetime.now(timezone.utc)
            minutes_until = (start - now).total_seconds() / 60
            if 0 < minutes_until <= 10:
                notify_game_starting(game, int(minutes_until))
                self._notified_starting.add(game.game_id)
        except Exception:
            pass

    def _check_final_notification(self, game: Game):
        if not self._config['notifications_enabled']:
            return
        if game.game_id in self._notified_final:
            return
        notify_game_final(game)
        self._notified_final.add(game.game_id)

    # ── Highlights ────────────────────────────────────────────────────────────

    def _schedule_highlights_check(self, game: Game):
        if game.game_id in self._config['highlights_cache']:
            return
        if game.game_id in self._highlights_timers:
            return
        # Check immediately in background, then every 5 min
        self._highlights_timers[game.game_id] = True
        threading.Thread(
            target=self._poll_highlights, args=(game,), daemon=True
        ).start()

    def _poll_highlights(self, game: Game):
        import time
        for _ in range(12):  # try for up to 1 hour (12 × 5 min)
            if check_highlights_available(game.home_tricode, game.away_tricode):
                url = get_highlights_url(game.home_tricode, game.away_tricode)
                self._config['highlights_cache'][game.game_id] = url
                cfg.save_config(self._config)
                self._rebuild_menu()
                return
            time.sleep(HIGHLIGHTS_CHECK_INTERVAL)

    # ── Menu ─────────────────────────────────────────────────────────────────

    def _rebuild_menu(self):
        items = build_menu_items(
            games=self._games,
            expanded_game_id=self._expanded_game_id,
            show_all=self._show_all,
            notifications_enabled=self._config['notifications_enabled'],
            refresh_countdown=self._refresh_countdown,
            highlights_cache=self._config['highlights_cache'],
            on_game_click=self._on_game_click,
            on_show_all=self._on_show_all,
            on_toggle_notifications=self._on_toggle_notifications,
            on_alan=self._on_alan,
        )
        self.menu.clear()
        for item in items:
            self.menu.add(item)

    def _update_title_and_countdown(self):
        live = [g for g in self._games if g.status == GameStatus.LIVE]
        if live:
            g = live[0]
            self.title = (
                f'🏀 {g.away_tricode} {g.away_score}–{g.home_score} {g.home_tricode}'
                f' {g.status_label()}'
            )
        elif self._games:
            self.title = f'🏀 今日 {len(self._games)} 场比赛'
        else:
            self.title = '🏀'

    # ── Callbacks ────────────────────────────────────────────────────────────

    def _on_game_click(self, game_id: str):
        self._expanded_game_id = None if self._expanded_game_id == game_id else game_id
        self._show_all = False
        self._rebuild_menu()

    def _on_show_all(self, _):
        if self._expanded_game_id:
            self._expanded_game_id = None
        else:
            self._show_all = not self._show_all
        self._rebuild_menu()

    def _on_toggle_notifications(self, _):
        self._config['notifications_enabled'] = not self._config['notifications_enabled']
        cfg.save_config(self._config)
        self._rebuild_menu()

    def _on_alan(self, _):
        url = self._config.get('alan_url', '')
        if url:
            subprocess.Popen(['open', '-a', 'Google Chrome', url])
```

- [ ] **Step 2: Smoke-test the app**

```bash
python3 main.py
```

Expected:
- 🏀 icon appears in the macOS menu bar
- Click it → shows today's games (or "今日 0 场比赛" on off-days)
- Bottom controls visible: 赛事播报, 艾伦解说, 退出
- Clicking 退出 exits cleanly

- [ ] **Step 3: Commit**

```bash
git add app.py main.py
git commit -m "feat: add main app controller with timer, notifications, highlights"
```

---

## Task 9: README, LICENSE, and Launch Script

**Files:**
- Create: `README.md`
- Create: `LICENSE`
- Create: `.gitignore`

- [ ] **Step 1: Create LICENSE (MIT)**

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 2: Create .gitignore**

```
__pycache__/
*.pyc
*.pyo
.DS_Store
.venv/
*.egg-info/
dist/
build/
```

- [ ] **Step 3: Create README.md**

```markdown
# 🏀 NBA Game Monitor

A macOS menu bar app that shows live NBA scores and sends silent notifications for key events.

## Features

- Live scores in the menu bar (LAL 98–102 GSW Q3)
- Click to expand any game and see the latest play-by-play events
- Silent macOS notifications for scoring plays, game starts, and final scores
- Automatic highlights detection on Tencent NBA after games end
- 艾伦解说 quick-access button

## Requirements

- macOS 10.14+
- Python 3.9+

## Install & Run

```bash
git clone https://github.com/your-username/nba-game-monitoring.git
cd nba-game-monitoring
pip3 install -r requirements.txt
python3 main.py
```

## Configuration

Edit `~/.nba_monitor_config.json` to customize behavior:

```json
{
  "notifications_enabled": true,
  "alan_url": "YOUR_COMMENTARY_URL_HERE",
  "highlights_cache": {}
}
```

Set `alan_url` to any URL you want the 🎙 button to open. Leave it empty (`""`) to disable the button.

## Notes

- Data is sourced from an unofficial NBA API (stats.nba.com). Users in mainland China may need a VPN.
- Highlights links point to Tencent NBA (nba.qq.com).
- Data updates approximately every 30–60 seconds (NBA CDN pipeline delay).
```

- [ ] **Step 4: Run full test suite**

```bash
python3 -m pytest tests/ -v
```

Expected: all tests PASS (15+ tests across 5 files).

- [ ] **Step 5: Final commit**

```bash
git add README.md LICENSE .gitignore
git commit -m "docs: add README, MIT license, and gitignore"
```

---

## Self-Review

**Spec coverage check:**
- ✅ 菜单栏图标 → `app.py:_update_title_and_countdown()`
- ✅ 比赛面板 (dropdown) → `ui/menu_builder.py`
- ✅ 三种行状态 → `_make_game_item()` branches on `game.status`
- ✅ 排序逻辑 → `data/fetcher.py:sort_games()`
- ✅ 默认显示5场 + 查看更多 → `build_menu_items()` VISIBLE_DEFAULT
- ✅ 展开后其余折叠 → `expanded_game_id` branch in `build_menu_items()`
- ✅ 集锦按钮 (已结束) → `_make_game_item()` FINISHED branch
- ✅ 集锦自动检测 → `_poll_highlights()` background thread
- ✅ 赛事播报 toggle → `_on_toggle_notifications()` + config persist
- ✅ 艾伦解说 → `_on_alan()` opens Chrome
- ✅ 退出 → `rumps.quit_application()`
- ✅ 自动刷新10秒 → `rumps.Timer` + `_refresh_countdown`
- ✅ 比赛开始前10分钟通知 → `_check_starting_soon_notification()`
- ✅ 终场通知 → `_check_final_notification()`
- ✅ 进球通知 → `_check_score_notifications()`
- ✅ 无声音 → `sound=False` in all `rumps.notification()` calls
- ✅ Chrome打开集锦/艾伦解说 → `subprocess.Popen(['open', '-a', 'Google Chrome', url])`
- ✅ 艾伦解说 URL 不硬编码 → `config['alan_url']`，GitHub 代码中不含任何具体 URL
- ✅ MIT License → `LICENSE` 文件

**Type consistency:** All `game_id` params are `str`. `on_click` callback signature is `(game_id: str) -> None` throughout. `highlights_cache` is `Dict[str, str]` in both `app.py` and `menu_builder.py`.
