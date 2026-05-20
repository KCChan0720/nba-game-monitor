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
    assert g.status_label() == '第3节 4:21'


def test_game_status_label_finished():
    g = Game(game_id='001', home_tricode='LAL', away_tricode='GSW',
             home_score=98, away_score=102, status=GameStatus.FINISHED,
             period=4, clock='', start_time_utc='')
    assert g.status_label() == '已结束'
