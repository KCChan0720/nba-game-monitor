from unittest.mock import patch, call
from data.models import Game, PlayEvent, GameStatus
import notifier


def _make_live_game():
    return Game('001', 'LAL', 'GSW', 98, 102, GameStatus.LIVE, 3, 'PT03M21.00S', '')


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
    game = Game('002', 'MIA', 'BOS', 0, 0, GameStatus.UPCOMING, 0, '', '')
    notifier.notify_game_starting(game, 10)
    assert len(calls) == 1
    assert calls[0]['sound'] is False
    assert '10' in calls[0]['message']


def test_notify_game_final_calls_rumps(monkeypatch):
    calls = []
    monkeypatch.setattr('notifier.rumps.notification', lambda **kw: calls.append(kw))
    game = Game('003', 'LAL', 'GSW', 112, 118, GameStatus.FINISHED, 4, '', '')
    notifier.notify_game_final(game, 'LeBron James 32pts 11reb')
    assert len(calls) == 1
    assert calls[0]['sound'] is False
    assert 'GSW' in calls[0]['message'] or '118' in calls[0]['message']
