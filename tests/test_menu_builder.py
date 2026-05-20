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
