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
    # 内容应为中文（库里 / 勇士 / 湖人）
    all_text = ' '.join(str(v) for v in calls[0].values())
    assert '库里' in all_text or '勇士' in all_text or '湖人' in all_text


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
    notifier.notify_game_final(game)
    assert len(calls) == 1
    assert calls[0]['sound'] is False
    # 勇士得分更高，应提示勇士获胜
    assert '勇士' in calls[0]['message'] or '118' in calls[0]['message']
