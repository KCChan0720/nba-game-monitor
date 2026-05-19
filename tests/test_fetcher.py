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
